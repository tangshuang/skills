#!/usr/bin/env python3
"""Oxwai Media CLI — zero-dependency (Python >= 3.8, stdlib only).

Feature-equivalent sibling of oxwai.mjs — same commands, flags, output
format and exit codes. Use whichever runtime the machine has.

  models [--type <t>] [--json]        list media models (filtered by type; comma-
                                      separated types allowed, e.g. image,image_tool)
  estimate -m <model>[,<model>...]    estimate the credits cost of the planned
                                      submission (server-side, pre-hold caliber;
                                      local approximation without an API key)
  gen -m <model> [-p k=v]...          synchronous generation, auto-download
  task -m <model> [-p k=v]...         async task: submit + poll + download
  poll --task-id <id>                 resume polling an existing task

Use --dry-run with gen/task to validate against the catalog without submitting.

Env: OXWAI_MEDIA_API_KEY (required for gen/task/poll), OXWAI_MEDIA_API_BASE (optional).
"""

import argparse
import base64
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

API_BASE = os.environ.get('OXWAI_MEDIA_API_BASE', 'https://www.oxwai.com').rstrip('/')
USER_AGENT = 'oxwai-media-skill/1.0'
# Outputs land in the per-user dir (~/.oxwai-media/ also holds preferences.json),
# not the CWD — a stable location across sessions and working directories.
DEFAULT_OUT_DIR = os.path.expanduser('~/.oxwai-media/outputs')
DEFAULT_POLL_INTERVAL = 5  # seconds
DEFAULT_TASK_TIMEOUT = 1800  # seconds
GEN_TIMEOUT = 600  # seconds — sync generation can take tens of seconds to minutes

MIME_EXT = {
    'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp', 'image/gif': 'gif',
    'video/mp4': 'mp4', 'video/webm': 'webm', 'video/quicktime': 'mov',
    'audio/mpeg': 'mp3', 'audio/mp3': 'mp3', 'audio/wav': 'wav', 'audio/x-wav': 'wav',
    'audio/mp4': 'm4a', 'audio/aac': 'aac', 'audio/ogg': 'ogg', 'audio/flac': 'flac',
    'audio/x-m4a': 'm4a', 'application/json': 'json', 'text/plain': 'txt',
}


class CliError(Exception):
    def __init__(self, message, exit_code=1, http_status=None):
        super().__init__(message)
        self.exit_code = exit_code
        self.http_status = http_status


def log(msg):
    print(msg, flush=True)


def die(err):
    hint = hint_for_status(err.http_status) if isinstance(err, CliError) else ''
    sys.stderr.write(f'{err}\n' + (f'{hint}\n' if hint else ''))
    sys.exit(err.exit_code if isinstance(err, CliError) else 1)


def now_stamp():
    return datetime.now(timezone.utc).strftime('%H:%M:%S')


def hint_for_status(status):
    if status is None:
        return ''
    if status == 400:
        return ('Hint: 400 is an application/parameter rejection, not proof of a Cloudflare problem. '
                'Run a --dry-run, shorten the prompt or remove undocumented params, then try once.')
    if status == 401:
        return 'Hint: OXWAI_MEDIA_API_KEY missing or invalid (must start with ak_).'
    if status == 402:
        return 'Hint: insufficient credits — top up the account, then retry.'
    if status == 403:
        return 'Hint: access denied — the account level cannot use this model/api, or the key lacks permission.'
    if status == 404:
        return 'Hint: not found — check the model id (run `models`) or the task id.'
    if status == 406:
        return 'Hint: unknown model — run `models` and use an exact id from the catalog.'
    if status == 429:
        return 'Hint: rate limited — wait a moment and retry.'
    if status >= 500:
        return 'Hint: server-side error — safe to retry after a short wait.'
    return ''


IS_WINDOWS = os.name == 'nt'


def api_key_setup_hint():
    """Platform-aware instructions for setting up the API key."""
    if IS_WINDOWS:
        return (
            'Get one from the Oxwai console (it starts with ak_), then persist it (visible to NEW processes only):\n'
            '  setx OXWAI_MEDIA_API_KEY ak_xxx\n'
            'and restart the terminal / Claude Code so spawned processes inherit it.\n'
            'Current session only:\n'
            "  PowerShell:  $env:OXWAI_MEDIA_API_KEY = 'ak_xxx'\n"
            '  cmd:         set OXWAI_MEDIA_API_KEY=ak_xxx\n'
            '  Git Bash:    export OXWAI_MEDIA_API_KEY=ak_xxx')
    return ('Get one from the Oxwai console (it starts with ak_), then:\n'
            "  echo 'export OXWAI_MEDIA_API_KEY=ak_xxx' >> ~/.zshenv && source ~/.zshenv")


def require_api_key():
    key = os.environ.get('OXWAI_MEDIA_API_KEY', '').strip()
    if not key:
        raise CliError(
            '[config] OXWAI_MEDIA_API_KEY is not set.\n'
            f'{api_key_setup_hint()}', exit_code=2)
    return key


def _urlopen(req, timeout):
    """urlopen with a one-time certifi fallback — macOS system pythons ship no root certs."""
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.URLError as err:
        if isinstance(getattr(err, 'reason', None), ssl.SSLCertVerificationError):
            try:
                import certifi  # optional dependency: used only when the default trust store fails
            except ImportError:
                raise CliError(
                    '[network] SSL certificate verify failed — this Python has no root certificates.\n'
                    'Fix: pip install certifi (macOS: also run "Install Certificates.command"),\n'
                    'or use the node / sh runner instead.') from err
            context = ssl.create_default_context(cafile=certifi.where())
            opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=context))
            return opener.open(req, timeout=timeout)
        raise


def request(path, method='GET', body=None, auth=None, timeout=30):
    """HTTP request; raises CliError with http_status on non-2xx."""
    url = f'{API_BASE}{path}'
    headers = {'User-Agent': USER_AGENT, 'Accept': 'application/json'}
    data = None
    if auth:
        headers['Authorization'] = f'Bearer {auth}'
    if body is not None:
        headers['Content-Type'] = 'application/json'
        data = json.dumps(body).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with _urlopen(req, timeout) as res:
            text = res.read().decode('utf-8', 'replace')
            return json.loads(text) if text else None
    except urllib.error.HTTPError as err:
        try:
            payload = json.loads(err.read().decode('utf-8', 'replace'))
        except Exception:  # noqa: BLE001 - body may not be JSON
            payload = None
        code = payload.get('code') if isinstance(payload, dict) else None
        detail = ''
        if isinstance(payload, dict):
            detail = payload.get('err') or (payload.get('error') or {}).get('message') or payload.get('message') or ''
        if not detail:
            detail = '(empty response body)'
        diagnostics = []
        for name in ('server', 'cf-ray', 'cf-cache-status', 'x-request-id'):
            value = err.headers.get(name) if hasattr(err, 'headers') else None
            if value:
                diagnostics.append(f'{name}={value}')
        suffix = f' ({", ".join(diagnostics)})' if diagnostics else ''
        message = f'[HTTP {err.code}] {code if code is not None else err.code}: {str(detail)[:300]}{suffix}'
        raise CliError(message, exit_code=1, http_status=err.code) from err
    except urllib.error.URLError as err:
        raise CliError(f'[network] Cannot reach {url}: {err.reason}', exit_code=1) from err


def parse_param_value(raw):
    """-p values are parsed as JSON when possible, raw strings otherwise."""
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return raw


def build_params(pairs, params_json):
    params = {}
    for kv in pairs or []:
        if '=' not in kv:
            raise CliError(f'Bad -p "{kv}" — expected key=value', exit_code=2)
        key, _, value = kv.partition('=')
        params[key] = parse_param_value(value)
    if params_json:
        try:
            parsed = json.loads(params_json)
        except ValueError as err:
            raise CliError(f'--params-json is not valid JSON: {err}', exit_code=2) from err
        if not isinstance(parsed, dict):
            raise CliError('--params-json must be a JSON object', exit_code=2)
        params.update(parsed)
    return params


def ext_from_mime(mime):
    if not mime:
        return None
    return MIME_EXT.get(str(mime).split(';')[0].strip().lower())


def ext_from_url(url):
    match = re.search(r'\.([a-zA-Z0-9]{1,5})$', url.split('?')[0].split('#')[0])
    return match.group(1).lower() if match else None


def safe_model_tag(model):
    return re.sub(r'[^a-zA-Z0-9._-]+', '-', str(model or 'output'))[:60]


def save_output(output, index, out_dir, model_tag):
    source = str(output.get('source') or output.get('url') or '')
    if not source:
        raise CliError(f'[output] output #{index + 1} has no source field')
    stamp = format(time.time_ns() // 1_000_000, 'x')
    if source.startswith('data:'):
        match = re.match(r'^data:([^;,]*)?(;base64)?,(.*)$', source, re.DOTALL)
        if not match:
            raise CliError(f'[output] cannot parse data URL of output #{index + 1}')
        mime = match.group(1) or output.get('mimetype')
        if match.group(2):  # base64
            data = base64.b64decode(match.group(3))
        else:
            data = urllib.request.unquote(match.group(3)).encode('utf-8')
        ext = ext_from_mime(mime) or 'bin'
        file_path = os.path.join(out_dir, f'{safe_model_tag(model_tag)}-{stamp}-{index + 1}.{ext}')
        with open(file_path, 'wb') as fh:
            fh.write(data)
        return os.path.abspath(file_path)
    req = urllib.request.Request(source, headers={'User-Agent': USER_AGENT})
    try:
        with _urlopen(req, timeout=300) as res:
            content_type = res.headers.get('Content-Type')
            buf = res.read()
    except (urllib.error.URLError, urllib.error.HTTPError) as err:
        raise CliError(f'[output] failed to download output #{index + 1}: {err}', exit_code=1) from err
    ext = ext_from_mime(content_type) or ext_from_url(source) or 'bin'
    file_path = os.path.join(out_dir, f'{safe_model_tag(model_tag)}-{stamp}-{index + 1}.{ext}')
    with open(file_path, 'wb') as fh:
        fh.write(buf)
    return os.path.abspath(file_path)


def save_all_outputs(outputs, out_dir, model):
    items = [o for o in (outputs or []) if o]
    if not items:
        log('warning: generation succeeded but returned no outputs')
        return []
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for i, item in enumerate(items):
        try:
            file_path = save_output(item, i, out_dir, model)
            paths.append(file_path)
            duration = f' ({item.get("duration")}s)' if item.get('duration') else ''
            log(f'  saved: {file_path}{duration}')
        except Exception as err:
            # Generation is already billed at this point; retain the signed URL.
            source = str(item.get('source') or item.get('url') or '')
            stamp = format(time.time_ns() // 1_000_000, 'x')
            ref_path = os.path.abspath(os.path.join(
                out_dir, f'{safe_model_tag(model)}-{stamp}-{i + 1}.failed-source.txt'))
            if source:
                with open(ref_path, 'w', encoding='utf-8') as fh:
                    fh.write(source + '\n')
            detail = f'{err}\nOutput source saved for immediate retry: {ref_path}' if source else str(err)
            raise CliError(f'[output] {detail}') from err
    return paths


def summarize_cost_item(cost):
    if cost is None or cost == '':
        return ''
    if isinstance(cost, (int, float)):
        return f'{cost} credits'
    if isinstance(cost, dict):
        if isinstance(cost.get('min'), (int, float)):
            maximum = cost.get('max')
            rng = f'-{maximum}' if isinstance(maximum, (int, float)) and maximum != cost['min'] else ''
            unit = f' credits/{cost["unit"]}' if cost.get('unit') else ' credits'
            return f'{cost["min"]}{rng}{unit}'
        if cost.get('charge') is not None:
            return f'{cost["charge"]} credits'
        return json.dumps(cost, ensure_ascii=False)
    return str(cost)


# ---------------- cost estimation ----------------

def tier_match_score(when, params):
    """Specificity of a tier `when` clause against params, or -1 when it does not match."""
    if not isinstance(when, dict) or not when:
        return 0
    score = 0
    for key, cond in when.items():
        value = (params or {}).get(key)
        if isinstance(cond, dict):
            if isinstance(value, list):
                count = len(value)
            elif isinstance(value, str) and value:
                count = 1
            elif isinstance(value, (int, float)):
                count = value
            else:
                count = 0
            if not count > cond.get('gt', float('-inf')):
                return -1
        else:
            a = value.lower() if isinstance(value, str) and isinstance(cond, str) else value
            b = str(cond).lower() if isinstance(cond, str) else cond
            if a != b:
                return -1
        score += 1
    return score


def tier_rate_range(tiers, params):
    """Best-matching tier rate, or the min-max spread across tiers when nothing matches."""
    best, best_score = None, -1
    for tier in tiers or []:
        score = tier_match_score(tier.get('when'), params)
        if score >= 0 and score > best_score:
            best, best_score = tier, score
    if isinstance(best, dict) and isinstance(best.get('credits'), (int, float)):
        return {'min': best['credits'], 'max': best['credits']}
    values = [t.get('credits') for t in (tiers or []) if isinstance(t, dict)
              and isinstance(t.get('credits'), (int, float))]
    if not values:
        return None
    return {'min': min(values), 'max': max(values)}


def input_count(params, field):
    if not field:
        return 0
    for key in (field, f'{field}_urls', f'{field}_url', f'{field}s'):
        value = (params or {}).get(key)
        if isinstance(value, list):
            return len(value)
        if isinstance(value, str) and value:
            return 1
        if isinstance(value, (int, float)):
            return value
    return 0


def estimate_additives(cost_detail, params, duration):
    extra_min = extra_max = 0.0
    for additive in (cost_detail or {}).get('additives') or []:
        count = input_count(params, additive.get('field'))
        if not count:
            continue
        per_unit = additive.get('perUnit')
        if isinstance(per_unit, (int, float)):
            extra_min += per_unit * count
            extra_max += per_unit * count
        elif isinstance(additive.get('perInputSecond'), dict):
            rate = tier_rate_range(additive['perInputSecond'].get('tiers'), params)
            if rate:
                table = additive['perInputSecond'].get('minTotalSeconds') or {}
                raw = table.get(str(duration), table.get(duration))
                seconds = raw if isinstance(raw, (int, float)) else (duration or 0)
                extra_min += rate['min'] * seconds
                extra_max += rate['max'] * seconds
    return extra_min, extra_max


def params_with_defaults(entry, params):
    merged = dict(params or {})
    for key, contract in (entry.get('params') or {}).items():
        if merged.get(key) is None and isinstance(contract, dict) and contract.get('default') is not None:
            merged[key] = contract['default']
    return merged


def estimate_cost(entry, params, duration):
    """Params-aware cost estimate from catalog pricing."""
    eco_chain = [c for c in (entry.get('ecoChain') or []) if isinstance(c, dict)]
    if eco_chain:
        rate_min = rate_max = None
        for channel in eco_chain:
            cost = channel.get('cost') or {}
            rate = tier_rate_range((channel.get('costDetail') or {}).get('tiers'), params)
            if rate is None and isinstance(cost.get('min'), (int, float)):
                rate = {'min': cost['min'], 'max': cost.get('max', cost['min'])}
            if rate is None:
                continue
            rate_min = rate['min'] if rate_min is None else min(rate_min, rate['min'])
            rate_max = rate['max'] if rate_max is None else min(rate_max, rate['max'])
        if rate_min is None:
            return {'pricing': 'eco-chain', 'min': None, 'max': None, 'per_second': None, 'channels': len(eco_chain)}
        return {
            'pricing': 'eco-chain',
            'per_second': {'min': rate_min, 'max': rate_max},
            'min': rate_min * duration if duration else None,
            'max': rate_max * duration if duration else None,
            'channels': len(eco_chain),
            'note': 'dynamic pricing across the eco channel chain; the cheapest channel is picked at runtime',
        }
    detail = entry.get('costDetail') or {}
    tiers = detail.get('tiers')
    if (isinstance(tiers, list) and tiers) or detail.get('credits') is not None:
        # A best-matching tier is more specific than the flat credits number.
        base = tier_rate_range(tiers, params)
        if base is None:
            base = {'min': detail['credits'], 'max': detail['credits']}
        per_second = detail.get('baseUnit') == 'perOutputSecond'
        extra_min, extra_max = estimate_additives(detail, params, duration)
        factor = duration if per_second and duration else 1
        return {
            'pricing': 'per-second' if per_second else 'per-output',
            'per_second': {'min': base['min'], 'max': base['max']} if per_second else None,
            'min': base['min'] * factor + extra_min,
            'max': base['max'] * factor + extra_max,
            'note': None if (per_second and duration) or not per_second
                    else 'per-second rate; pass -p duration=<s> for a total',
        }
    cost = entry.get('cost') or {}
    if isinstance(cost.get('min'), (int, float)):
        return {'pricing': 'range', 'min': cost['min'], 'max': cost.get('max', cost['min']),
                'per_second': None}
    return {'pricing': 'unknown', 'min': None, 'max': None, 'per_second': None}


def fmt_credits(value):
    if not isinstance(value, (int, float)):
        return 'unknown'
    if float(value).is_integer():
        return str(int(value))
    return str(round(value, 3 if abs(value) < 1 else 2))


def format_estimate(est):
    if est['min'] is None:
        per_second = est.get('per_second')
        if per_second:
            rate = (f'{fmt_credits(per_second["min"])} credits/second'
                    if per_second['min'] == per_second['max']
                    else f'{fmt_credits(per_second["min"])}-{fmt_credits(per_second["max"])} credits/second')
            return f'{rate} ({est.get("note") or "rate only"})'
        return 'unknown'
    if est['max'] is not None and est['max'] != est['min']:
        base = f'{fmt_credits(est["min"])}-{fmt_credits(est["max"])} credits'
    else:
        base = f'{fmt_credits(est["min"])} credits'
    return f'{base} ({est["note"]})' if est.get('note') else base


def price_relevant_params(entry, given):
    merged = params_with_defaults(entry, given)
    rows = []
    for key in ('resolution', 'duration'):
        if merged.get(key) is not None:
            mark = ' (default)' if given.get(key) is None else ''
            rows.append(f'{key}={json.dumps(merged[key], ensure_ascii=False)}{mark}')
    for key in (entry.get('inputFiles') or {}):
        if merged.get(key) is not None:
            value = merged[key]
            shown = f'{len(value)} file(s)' if isinstance(value, list) else 'provided'
            rows.append(f'{key}={shown}')
    return merged, rows


def unwrap_envelope(payload):
    if isinstance(payload, dict) and 'data' in payload and 'code' in payload:
        return payload.get('data') or {}
    return payload


def _merge_catalog_into(merged, seen, payload):
    """把一次 ?type= 响应并入 merged（models/types/vendors 按 id / 值去重）。"""
    if not isinstance(payload, dict):
        return
    for key in ('models', 'types', 'vendors'):
        for item in payload.get(key) or []:
            marker = (f'models:{item.get("id")}' if isinstance(item, dict)
                      else f'{key}:{item}')
            if marker in seen:
                continue
            seen.add(marker)
            merged[key].append(item)


def fetch_catalog(auth=None, type_='media'):
    if auth:
        # type 值为字母数字（media/video/image/…），无需 URL 编码。
        # client=agent：压缩投影（LLM 上下文敏感）——剔除询价表（ecoChain / costDetail）
        # 与 UI 文案键、desc 单语化、不输出 series；询价走 estimate 命令。
        # 逗号分隔的 --type 拆成每类型一次请求，客户端合并去重——不依赖服务端
        # 是否已支持逗号多值语法（media 与单类型有重叠，故必须去重；未知类型
        # 服务端返回空清单，image_tool 在未部署 surfaces 值的环境下不增不减）。
        types = [t.strip() for t in type_.split(',') if t.strip()] or ['media']
        merged = {'models': [], 'types': [], 'vendors': []}
        seen = set()
        for t in types:
            payload = request(f'/api/v1/models?type={t}&client=agent', auth=auth, timeout=30)
            if isinstance(payload, dict) and payload.get('object') == 'list' \
                    and isinstance(payload.get('data'), list):
                sys.stderr.write('note: this server does not support ?type= yet '
                                 '(returned the OpenAI chat list); using the public catalog\n')
                return request('/api/store/models', timeout=30)
            _merge_catalog_into(merged, seen, payload)
        return merged
    return request('/api/store/models', timeout=30)


# ---------------- agent projection (client=agent twin) ----------------

AGENT_MODEL_KEYS = ('id', 'type', 'name', 'description', 'vendor', 'taskBased', 'cancellable',
                    'userLevel', 'releasedAt', 'capability', 'limits', 'cost', 'recommend',
                    'referencePromptFormat', 'audio', 'voiceClone')
AGENT_PARAM_KEYS = ('type', 'required', 'default', 'enum', 'available', 'min', 'max',
                    'values', 'durationByResolution', 'desc')
AGENT_INPUT_FILE_KEYS = ('type', 'multiple', 'max', 'min', 'required', 'accept')
AGENT_MODE_KEYS = ('key', 'fileFields', 'required', 'disabledFields', 'counts', 'durationFollows')


def first_tagged_segment(text):
    """tagged multilingual string → first language segment (plain strings pass through)."""
    raw = str(text or '')
    match = re.match(r'^<(?:zh-CN|zh-HK|en-US)>([\s\S]*?)</(?:zh-CN|zh-HK|en-US)>', raw)
    return match.group(1).strip() if match else raw


def _agent_pick(spec, keys):
    """Whitelist projection; desc / description are kept monolingual."""
    kept = {}
    if not isinstance(spec, dict):
        return kept
    for key in keys:
        if key in ('desc', 'description'):
            text = spec.get(key)
            if isinstance(text, str) and text:
                kept[key] = first_tagged_segment(text)
        elif spec.get(key) is not None:
            kept[key] = spec[key]
    return kept


def compact_model_for_agent(model):
    """Local twin of the server's client=agent projection (key-less public catalog)."""
    if not isinstance(model, dict):
        return model
    out = _agent_pick(model, AGENT_MODEL_KEYS)
    out['params'] = {key: _agent_pick(spec, AGENT_PARAM_KEYS)
                     for key, spec in (model.get('params') or {}).items()}
    out['inputFiles'] = {key: _agent_pick(spec, AGENT_INPUT_FILE_KEYS)
                         for key, spec in (model.get('inputFiles') or {}).items()}
    out['modes'] = [_agent_pick(mode, AGENT_MODE_KEYS)
                    for mode in (model.get('modes') or []) if isinstance(mode, dict)]
    return out


def get_model_entry(model, auth=None):
    items = unwrap_envelope(fetch_catalog(auth))
    if isinstance(items, list):
        entries = items
    else:
        entries = next((items[key] for key in ('models', 'media', 'llm', 'chat')
                        if isinstance(items, dict) and isinstance(items.get(key), list)), [])
    entry = next((item for item in entries if isinstance(item, dict) and item.get('id') == model), None)
    if entry is None:
        raise CliError(f'[preflight] model "{model}" is not in the catalog. '
                       'Run `models --json`, then use the exact id.', exit_code=1, http_status=406)
    return entry


def validate_catalog_params(entry, params):
    issues = []
    contracts = entry.get('params') or {}
    file_slots = entry.get('inputFiles') or {}
    url_re = re.compile(r'^(https?://|data:)', re.I)
    for key, value in params.items():
        contract = contracts.get(key)
        file_slot = file_slots.get(key)
        if contract is None and file_slot is None:
            issues.append(f'unknown param "{key}"')
            continue
        if file_slot is not None:
            # Input-file slot (e.g. first_frame_url, reference_image_urls): values are
            # public http(s) URLs or base64 data URLs. Multiple-file slots take an array
            # (a single bare URL is normalized to a one-element list for submission).
            is_multiple = file_slot.get('multiple') is True
            if isinstance(value, list):
                values = value
            elif isinstance(value, str):
                values = [value]
                if is_multiple:
                    params[key] = values
            else:
                issues.append(f'"{key}" must be a URL string'
                              + (' or an array of URL strings' if is_multiple else ''))
                continue
            if not is_multiple and len(values) > 1:
                issues.append(f'"{key}" accepts a single file, got {len(values)}')
            max_files = file_slot.get('max')
            if max_files is not None and len(values) > max_files:
                issues.append(f'"{key}" accepts at most {max_files} file(s), got {len(values)}')
            if any(not isinstance(item, str) or not url_re.match(item) for item in values):
                issues.append(f'"{key}" entries must be public http(s) URLs or data: URLs')
            continue
        if contract.get('type') == 'string' and not isinstance(value, str):
            issues.append(f'"{key}" must be a string')
        if contract.get('type') == 'number' and not isinstance(value, (int, float)):
            issues.append(f'"{key}" must be a number')
        if contract.get('type') == 'boolean' and not isinstance(value, bool):
            issues.append(f'"{key}" must be a boolean')
        if isinstance(contract.get('enum'), list) and value not in contract['enum']:
            issues.append(f'"{key}" must be one of {json.dumps(contract["enum"], ensure_ascii=False)}')
        if contract.get('type') == 'number' and isinstance(value, (int, float)):
            if contract.get('min') is not None and value < contract['min']:
                issues.append(f'"{key}" must be >= {contract["min"]}')
            if contract.get('max') is not None and value > contract['max']:
                issues.append(f'"{key}" must be <= {contract["max"]}')
    for key, contract in contracts.items():
        if contract.get('required') and key not in params:
            issues.append(f'missing required param "{key}"')
    return issues


def validate_prompt_limit(entry, params, max_prompt_chars):
    prompt = params.get('prompt')
    if not isinstance(prompt, str):
        return []
    limits = []
    catalog_limit = (entry.get('limits') or {}).get('promptChars')
    if isinstance(catalog_limit, (int, float)) and catalog_limit > 0:
        limits.append(('catalog promptChars', catalog_limit))
    if max_prompt_chars is not None:
        limits.append(('--max-prompt-chars', max_prompt_chars))
    return [
        f'prompt has {len(prompt)} characters, above {source} limit {limit}'
        for source, limit in limits
        if len(prompt) > limit
    ]


def preflight(command, model, params, auth, max_prompt_chars=None):
    entry = get_model_entry(model, auth)
    if command == 'gen' and entry.get('taskBased') is True:
        raise CliError(f'[preflight] {model} is taskBased=true; use `task`, not `gen`.')
    if command == 'task' and entry.get('taskBased') is False:
        raise CliError(f'[preflight] {model} is taskBased=false; use `gen`, not `task`.')
    issues = validate_catalog_params(entry, params) + validate_prompt_limit(entry, params, max_prompt_chars)
    if issues:
        raise CliError('[preflight] refusing the billable call:\n- ' + '\n- '.join(issues))
    return entry


def redact_params(params):
    redacted = {}
    for key, value in params.items():
        if isinstance(value, str) and value.startswith('data:') and len(value) > 120:
            redacted[key] = value[:80] + f'...[{len(value)} chars]'
        else:
            redacted[key] = value
    return redacted


def print_dry_run(command, entry, params, max_credits=None):
    merged = params_with_defaults(entry, params)
    duration = merged.get('duration') if isinstance(merged.get('duration'), (int, float)) else None
    est = estimate_cost(entry, merged, duration)
    log(f'[dry-run] no billable API call was made; model={entry["id"]} taskBased={entry.get("taskBased")}')
    if est['min'] is None:
        log(f'[dry-run] cost: unknown from the compact catalog — run `estimate -m {entry["id"]} ...` '
            'for the server-side pre-hold figure')
    else:
        log(f'[dry-run] estimated cost: {format_estimate(est)} (catalog range; '
            f'run `estimate -m {entry["id"]} ...` for the exact pre-hold figure)')
    if max_credits is not None:
        log(f'[dry-run] max_credits={max_credits} (eco cost ceiling — channels above it are excluded)')
    payload = {'command': command, 'model': entry['id'], 'params': redact_params(params)}
    if max_credits is not None:
        payload['max_credits'] = max_credits
    log(json.dumps(payload, ensure_ascii=False, indent=2))


def max_credits_value(raw):
    """Parse --max-credits into a positive integer; die on bad values."""
    if raw is None:
        return None
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = 0
    if value <= 0:
        raise CliError(f'--max-credits must be a positive integer (got "{raw}")', exit_code=2)
    return value


def print_estimate_entry(item):
    """Render one estimate entry (server shape, or the local fallback's same shape)."""
    if not isinstance(item, dict):
        return
    if item.get('error'):
        log(f'[estimate] model={item.get("model")} → ERROR: {item["error"]}')
        return
    task_based = ' taskBased=true' if item.get('task_based') is True else ''
    cost = f'{fmt_credits(item.get("estimated_cost"))} credits'
    chain = item.get('chain')
    if isinstance(chain, list) and chain:
        cost += (f' — max {fmt_credits(item.get("max_cost"))} across {len(chain)} channels'
                 ' (cheapest picked at runtime, billed by the channel actually executed)')
    else:
        max_cost = item.get('max_cost')
        if isinstance(max_cost, (int, float)) and max_cost != item.get('estimated_cost'):
            cost += f' — max {fmt_credits(max_cost)}'
    log(f'[estimate] model={item.get("model")}{task_based} est={cost}')
    follows = item.get('duration_follows') or {}
    in_d, out_d = follows.get('inputDuration'), follows.get('outputDuration')
    if (isinstance(out_d, (int, float)) and out_d > 0) or (isinstance(in_d, (int, float)) and in_d > 0):
        log(f'  duration follows source: ~{in_d}s input → ~{out_d}s output (probed)')
    if item.get('note'):
        log(f'  note: {item["note"]}')


def local_estimate_entry(entry, params):
    """Local approximation entry (same shape as the server estimate entry) for key-less use."""
    merged, _rows = price_relevant_params(entry, params)
    duration = merged.get('duration') if isinstance(merged.get('duration'), (int, float)) else None
    est = estimate_cost(entry, merged, duration)
    return {
        'model': entry['id'],
        'task_based': entry.get('taskBased') is True,
        'estimated_cost': est['min'],
        'max_cost': est['max'],
        'pricing': est['pricing'],
        'note': ('local approximation from catalog pricing (no API key configured); '
                 'set OXWAI_MEDIA_API_KEY for the server-side estimate (pre-hold caliber)'),
        'disclaimer': 'estimate only — final billing settles when the generation completes',
    }


def local_estimate_entries(models, params):
    """Key-less fallback: one catalog fetch, one local entry per model (errors as {model, error})."""
    items = unwrap_envelope(fetch_catalog(None))
    if isinstance(items, list):
        entries = items
    else:
        entries = next((items[key] for key in ('models', 'media', 'llm', 'chat')
                        if isinstance(items, dict) and isinstance(items.get(key), list)), [])
    out = []
    for model in models:
        entry = next((item for item in entries
                      if isinstance(item, dict) and item.get('id') == model), None)
        if entry is None:
            out.append({'model': model,
                        'error': f'unknown model "{model}" — run `models` and use an exact id'})
            continue
        out.append(local_estimate_entry(entry, params))
    return out


def cmd_estimate(args):
    key = os.environ.get('OXWAI_MEDIA_API_KEY', '').strip() or None
    models = [s.strip() for s in str(args.model or '').split(',') if s.strip()]
    if not models:
        raise CliError('estimate requires -m <model> (comma-separated for multiple)', exit_code=2)
    params = build_params(args.p, args.params_json)
    max_credits = max_credits_value(args.max_credits)
    if key:
        # Server-side estimate (POST /api/v1/models?action=estimate): pre-hold caliber —
        # eco channel chain, task usage uplift, source-video duration probing. Free read,
        # nothing charged. One failed model comes back as {model, error}, the rest succeed.
        body = {'params': params}
        if max_credits is not None:
            body['max_credits'] = max_credits
        result = request(f'/api/v1/models?type=media&action=estimate&model={",".join(models)}',
                         method='POST', body=body, auth=key, timeout=120)
        entries = result if isinstance(result, list) else [result]
    else:
        sys.stderr.write('note: no API key configured — local approximation from catalog pricing;\n')
        sys.stderr.write('      set OXWAI_MEDIA_API_KEY for the server-side estimate (pre-hold caliber)\n')
        entries = local_estimate_entries(models, params)
    if args.json:
        log(json.dumps(entries, ensure_ascii=False, indent=2))
        return
    for item in entries:
        print_estimate_entry(item)
    log('')
    if key:
        log('(all figures are server estimates in the pre-hold caliber — nothing charged by estimate; '
            'task-based models pre-hold estimated_cost on submit and settle at terminal state)')
    else:
        log('(local approximation — set the API key for the server-side estimate)')


def _matches_type(item, type_set):
    """筛选词命中：模型 type（image/video/…）或 surfaces 值（image_tool 等）。"""
    for t in type_set:
        if item.get('type') == t or t in (item.get('surfaces') or []):
            return True
    return False


def cmd_models(args):
    # With a key, the authenticated v1 catalog (already client=agent compacted and
    # type-filtered server-side); without one, the public catalog — apply the same
    # compaction and type filter locally so both paths yield the same shape.
    key = os.environ.get('OXWAI_MEDIA_API_KEY', '').strip()
    type_filter = str(getattr(args, 'type', '') or '').strip()
    payload = unwrap_envelope(fetch_catalog(key, type_filter or 'media'))
    if not key and isinstance(payload, dict):
        models = payload.get('models')
        if isinstance(models, list):
            # 筛选词可为模型 type（image/video/…）或 surfaces 值（image_tool /
            # video_tool / audio_tool —— 画布工具入口，匹配条目的 surfaces 列表；
            # 工具模型 type 恒 'tool'，公开目录携带 surfaces 字段）。
            type_set = {t.strip() for t in type_filter.split(',') if t.strip()}
            payload = {**payload, 'models': [
                compact_model_for_agent(m)
                for m in models
                if isinstance(m, dict) and (not type_set or _matches_type(m, type_set))
            ]}
        payload.pop('series', None)
    if args.json:
        # compact single-line JSON — LLM-consumable, far fewer tokens than pretty-print
        log(json.dumps(payload, ensure_ascii=False, separators=(',', ':')))
        return
    items = next(
        (payload[key] for key in ('models', 'media', 'llm', 'chat')
         if isinstance(payload, dict) and isinstance(payload.get(key), list)),
        payload if isinstance(payload, list) else None,
    )
    if items is None:
        log('(catalog shape not recognized — printing full JSON)')
        log(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    log(f"# {len(items)} models{f' (type={type_filter})' if type_filter else ''}")
    for item in items:
        if isinstance(item, dict) and item.get('id'):
            parts = [str(item['id'])]
            if item.get('type'):
                parts.append(f'type={item["type"]}')
            if item.get('seriesId'):
                parts.append(f'series={item["seriesId"]}')
            is_eco = str(item['id']).endswith('-eco') or bool(item.get('ecoChain'))
            if is_eco:
                parts.append('eco')
            cost = summarize_cost_item(item.get('cost'))
            if cost:
                parts.append(cost)
            log('  '.join(parts))
        else:
            log(str(item))
    log('')
    log('(eco = dynamically-priced economical variant; run `estimate -m <id>` for a params-aware cost estimate,')
    log(' or --json for the full catalog: per-model params contract, modes, limits, cost)')


def cmd_gen(args):
    # Dry-run only needs the public catalog, so it remains usable before the key is configured.
    auth = (os.environ.get('OXWAI_MEDIA_API_KEY', '').strip() or None) if args.dry_run else require_api_key()
    params = build_params(args.p, args.params_json)
    entry = preflight('gen', args.model, params, auth, args.max_prompt_chars)
    if args.dry_run:
        print_dry_run('gen', entry, params)
        return
    log(f'> generating (sync) model={args.model} ...')
    result = request('/api/v1/generations', method='POST', body={'model': args.model, 'params': params},
                     auth=auth, timeout=GEN_TIMEOUT)
    cost = result.get('cost')
    request_id = result.get('request_id')
    if request_id:
        log(f'request_id: {request_id} (consumption record id — matches the billing/consumption page)')
    try:
        save_all_outputs(result.get('outputs'), args.out, args.model)
    except Exception:
        if cost is not None:
            log(f'cost: {cost} credits (generation succeeded, download failed)')
        raise
    if cost is not None:
        log(f'cost: {cost} credits')


# Transient poll-stage failures worth retrying. Polling GET /tasks/:id is
# read-only and idempotent (server caches terminal results), so retrying is
# safe and never double-charges. A 400 on THIS endpoint is the server's
# unmapped-error fallback ("Bad Request"), not a request rejection; 404
# (task gone) and auth/billing codes stay fatal.
TRANSIENT_POLL_STATUSES = frozenset({400, 408, 425, 429})
MAX_POLL_ERRORS = 4  # consecutive transient poll failures tolerated


def _is_transient_poll_error(err):
    status = getattr(err, 'http_status', None)
    if status is None:
        return True  # network-layer failure
    return status in TRANSIENT_POLL_STATUSES or status >= 500


def poll_until_terminal(task_id, auth, args, out_dir, model_tag):
    interval = max(2, args.interval or DEFAULT_POLL_INTERVAL)
    timeout = max(30, args.timeout or DEFAULT_TASK_TIMEOUT)
    started = time.monotonic()
    poll_errors = 0
    while True:
        try:
            result = request(f'/api/v1/tasks/{urllib.request.quote(task_id, safe="")}', auth=auth, timeout=60)
        except CliError as err:
            if err.http_status == 404:
                raise CliError(
                    f'[task] {task_id} not found (expired or wrong id). '
                    'Tasks may be cleaned up after their retention window.') from err
            poll_errors += 1
            if not _is_transient_poll_error(err) or poll_errors >= MAX_POLL_ERRORS:
                raise
            wait = min(interval * poll_errors, 30)
            log(f'  [{now_stamp()}] poll failed {poll_errors}/{MAX_POLL_ERRORS}: {err}')
            log(f'  [{now_stamp()}] transient — retrying in {wait}s '
                '(the task keeps running server-side; polling is idempotent)')
            time.sleep(wait)
            continue
        poll_errors = 0
        status = result.get('status')
        if status == 'succeeded':
            cost = result.get('cost')
            try:
                save_all_outputs(result.get('outputs'), out_dir, model_tag)
            except Exception:
                if cost is not None:
                    log(f'cost: {cost} credits (task succeeded, download failed)')
                raise
            if cost is not None:
                log(f'cost: {cost} credits')
            return
        if status == 'failed':
            raise CliError(f'[task] {task_id} failed: {result.get("error") or "unknown error"}')
        elapsed = round(time.monotonic() - started)
        log(f'  [{now_stamp()}] status={status or "running"} elapsed={elapsed}s')
        if elapsed >= timeout:
            raise CliError(
                f'[task] timed out after {timeout}s (task is still running server-side).\n'
                f'Resume later with:\n  poll --task-id {task_id} -o {out_dir}', exit_code=2)
        time.sleep(interval)


def cmd_task(args):
    auth = (os.environ.get('OXWAI_MEDIA_API_KEY', '').strip() or None) if args.dry_run else require_api_key()
    params = build_params(args.p, args.params_json)
    max_credits = max_credits_value(args.max_credits)
    entry = preflight('task', args.model, params, auth, args.max_prompt_chars)
    if args.dry_run:
        print_dry_run('task', entry, params, max_credits)
        return
    ceiling = f' max_credits={max_credits}' if max_credits is not None else ''
    log(f'> submitting task model={args.model}{ceiling} ...')
    body = {'model': args.model, 'params': params}
    if max_credits is not None:
        body['max_credits'] = max_credits
    result = request('/api/v1/tasks', method='POST', body=body, auth=auth, timeout=120)
    task_id = result.get('task_id')
    if not task_id:
        raise CliError(f'[api] task submit returned no task_id: {json.dumps(result)[:300]}')
    request_id = result.get('request_id')
    if request_id:
        log(f'request_id: {request_id} (consumption record id — matches the billing/consumption page)')
    if args.no_wait:
        log(f'task_id: {task_id}')
        log(f'resume with:\n  poll --task-id {task_id} -o {args.out}')
        return
    log(f'task_id: {task_id} (polling every few seconds, video can take minutes)')
    poll_until_terminal(task_id, auth, args, args.out, args.model)


def cmd_poll(args):
    auth = require_api_key()
    poll_until_terminal(args.task_id, auth, args, args.out, args.task_id)


# Local extension → mime for the apply upload (server also sniffs magic bytes).
EXT_MIME = {
    'png': 'image/png', 'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'webp': 'image/webp',
    'gif': 'image/gif', 'bmp': 'image/bmp',
    'mp4': 'video/mp4', 'mov': 'video/quicktime', 'webm': 'video/webm', 'mkv': 'video/x-matroska',
    'mp3': 'audio/mpeg', 'wav': 'audio/wav', 'm4a': 'audio/mp4', 'aac': 'audio/aac',
    'ogg': 'audio/ogg', 'flac': 'audio/flac',
}


def sniff_mime_ext(head):
    """Content sniffing for an extension-less upload: magic bytes → (mime, ext).
    The sniffed extension is appended to the multipart filename only — the local
    file is never renamed or converted."""
    def ascii_of(start, end):
        return head[start:end].decode('latin-1', 'replace')
    if len(head) >= 8 and head[0] == 0x89 and ascii_of(1, 4) == 'PNG':
        return ('image/png', 'png')
    if len(head) >= 3 and head[0] == 0xFF and head[1] == 0xD8 and head[2] == 0xFF:
        return ('image/jpeg', 'jpg')
    if len(head) >= 6 and ascii_of(0, 3) == 'GIF':
        return ('image/gif', 'gif')
    if len(head) >= 12 and ascii_of(0, 4) == 'RIFF' and ascii_of(8, 12) == 'WEBP':
        return ('image/webp', 'webp')
    if len(head) >= 2 and ascii_of(0, 2) == 'BM':
        return ('image/bmp', 'bmp')
    if len(head) >= 12 and ascii_of(4, 8) == 'ftyp':
        brand = ascii_of(8, 12)
        if brand.startswith('qt'):
            return ('video/quicktime', 'mov')
        if brand.startswith('M4A') or brand.startswith('M4B'):
            return ('audio/mp4', 'm4a')
        return ('video/mp4', 'mp4')
    if len(head) >= 4 and head[0] == 0x1A and head[1] == 0x45 and head[2] == 0xDF and head[3] == 0xA3:
        return ('video/webm', 'webm')
    if len(head) >= 4 and ascii_of(0, 4) == 'OggS':
        return ('audio/ogg', 'ogg')
    if len(head) >= 4 and ascii_of(0, 4) == 'fLaC':
        return ('audio/flac', 'flac')
    if len(head) >= 12 and ascii_of(0, 4) == 'RIFF' and ascii_of(8, 12) == 'WAVE':
        return ('audio/wav', 'wav')
    if len(head) >= 3 and ascii_of(0, 3) == 'ID3':
        return ('audio/mpeg', 'mp3')
    if len(head) >= 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0:
        return ('audio/mpeg', 'mp3')
    return None



def cmd_apply(args):
    auth = require_api_key()
    file_path = os.path.abspath(args.file)
    if not os.path.isfile(file_path):
        raise CliError(f'[config] no such file: {file_path}', exit_code=2)
    ext = os.path.splitext(file_path)[1].lstrip('.').lower()
    mime = EXT_MIME.get(ext)
    upload_name = os.path.basename(file_path)
    if not mime and not ext:
        # Extension-less upload: sniff the content and append the sniffed
        # extension to the multipart filename (the local file is untouched).
        with open(file_path, 'rb') as f:
            sniffed = sniff_mime_ext(f.read(16))
        if sniffed:
            mime, sniffed_ext = sniffed
            upload_name = f'{upload_name}.{sniffed_ext}'
    if not mime:
        raise CliError(
            f'[config] cannot determine the media type of {os.path.basename(file_path)} — image / '
            'video / audio files only. '
            + (f'The extension .{ext} is not in the accepted set (png jpg jpeg webp gif bmp mp4 '
               'mov webm mkv mp3 wav m4a aac ogg flac).' if ext else
               'The file name has no extension and its content was not recognized as a media file.'),
            exit_code=2)
    with open(file_path, 'rb') as f:
        content = f.read()
    # Hand-rolled multipart/form-data (zero-dependency): a single field named
    # "file". Transit upload — same content lands on the same md5 key, so
    # retries are idempotent. The URL lifetime is fixed server-side
    # (15 minutes) — no client knob.
    boundary = f'----oxwai{int(time.time() * 1000)}'
    name = upload_name
    body = b''.join([
        f'--{boundary}\r\n'.encode('utf-8'),
        f'Content-Disposition: form-data; name="file"; filename="{name}"\r\n'.encode('utf-8'),
        f'Content-Type: {mime}\r\n\r\n'.encode('utf-8'),
        content,
        f'\r\n--{boundary}--\r\n'.encode('utf-8'),
    ])
    req = urllib.request.Request(
        f'{API_BASE}/api/v1/file/apply',
        data=body,
        headers={
            'Authorization': f'Bearer {auth}',
            'User-Agent': USER_AGENT,
            'Accept': 'application/json',
            'Content-Type': f'multipart/form-data; boundary={boundary}',
        },
        method='POST')
    try:
        with _urlopen(req, timeout=300) as resp:
            json_body = json.loads(resp.read().decode('utf-8') or 'null')
    except urllib.error.HTTPError as err:
        try:
            payload = json.loads(err.read().decode('utf-8', 'replace'))
        except Exception:  # noqa: BLE001 - body may not be JSON
            payload = None
        detail = ''
        if isinstance(payload, dict):
            detail = payload.get('err') or (payload.get('error') or {}).get('message') or payload.get('message') or ''
        code = payload.get('code') if isinstance(payload, dict) else None
        raise CliError(f'[HTTP {err.code}] {code if code is not None else err.code}: {str(detail)[:300] or "(empty response body)"}',
                       exit_code=1, http_status=err.code) from err
    except urllib.error.URLError as err:
        raise CliError(f'[network] Cannot reach {API_BASE}/api/v1/file/apply: {err.reason}') from err
    if not (json_body and json_body.get('file_url')):
        raise CliError(f"[api] file/apply returned no file_url: {json.dumps(json_body)[:300]}")
    if args.json:
        log(json.dumps(json_body, ensure_ascii=False, indent=2))
        return
    log(f"url: {json_body['file_url']}")
    minutes = round(int(json_body.get('expires_in', 0)) / 60)
    window = f'{round(minutes / 60)}h' if minutes >= 60 else f'{minutes} min'
    log(f"expires_in: {json_body.get('expires_in')}s ({window}) — submit the generation within this window; re-apply if it lapses")
    log(f"size: {json_body.get('file_size')} bytes · mime: {json_body.get('file_mime')}")


def build_parser():
    parser = argparse.ArgumentParser(prog='oxwai.py', add_help=True,
                                     description='Oxwai Media CLI (Python, zero-dependency)')
    sub = parser.add_subparsers(dest='command', required=True)

    p_models = sub.add_parser('models', help='list models from the media catalog '
                                              '(filter by --type when given)')
    p_models.add_argument('--json', action='store_true', help='print the agent projection catalog JSON (compact, single line)')
    p_models.add_argument('--type', default=None,
                       help='filter by model type: video / image / tts / music / sound / audio / '
                            'asr / tool / digital_human, or a tool-surface value image_tool / '
                            'video_tool / audio_tool (image, video, audio processing tools); '
                            'comma-separated to combine (e.g. image,image_tool) '
                            '(omit or "media" for the whole media catalog)')

    p_apply = sub.add_parser('apply', help='transit-upload a local file and print a short-lived '
                                           'public URL for reference-material params')
    p_apply.add_argument('file', help='local file path to upload')
    p_apply.add_argument('--json', action='store_true', help='print the full upload response JSON')

    p_est = sub.add_parser('estimate', help='estimate the credits cost of the planned submission '
                                            '(server-side, pre-hold caliber; local approximation without a key)')
    p_est.add_argument('-m', '--model', required=True,
                       help='model id, comma-separated for multiple (one entry per model in the output)')
    p_est.add_argument('-p', dest='p', action='append', metavar='key=value',
                       help='engine param, repeatable; omitted params use the model default')
    p_est.add_argument('--params-json', default=None)
    p_est.add_argument('--max-credits', default=None, type=int,
                       help='eco cost ceiling pre-check (channels above it are excluded)')
    p_est.add_argument('--json', action='store_true', help='print the estimate entries as JSON')

    p_gen = sub.add_parser('gen', help='synchronous generation')
    p_gen.add_argument('-m', '--model', required=True)
    p_gen.add_argument('-p', dest='p', action='append', metavar='key=value',
                       help='engine param, repeatable (JSON-parsed when possible)')
    p_gen.add_argument('--params-json', default=None, help='merge a full JSON object into params')
    p_gen.add_argument('-o', '--out', default=DEFAULT_OUT_DIR)
    p_gen.add_argument('--dry-run', action='store_true',
                       help='validate against the catalog without a billable call')
    p_gen.add_argument('--max-prompt-chars', type=int,
                       help='client-enforced prompt limit when the catalog lacks a real maximum')

    p_task = sub.add_parser('task', help='async generation: submit + poll + download')
    p_task.add_argument('-m', '--model', required=True)
    p_task.add_argument('-p', dest='p', action='append', metavar='key=value')
    p_task.add_argument('--params-json', default=None)
    p_task.add_argument('-o', '--out', default=DEFAULT_OUT_DIR)
    p_task.add_argument('--no-wait', action='store_true', help='submit only, print task id')
    p_task.add_argument('--dry-run', action='store_true',
                        help='validate against the catalog without submitting')
    p_task.add_argument('--max-prompt-chars', type=int,
                        help='client-enforced prompt limit when the catalog lacks a real maximum')
    p_task.add_argument('--max-credits', type=int,
                        help='eco cost ceiling in credits (positive integer): channels priced above '
                             'it are excluded from execution and fallback; non-eco models ignore it')
    p_task.add_argument('--interval', type=int, default=DEFAULT_POLL_INTERVAL)
    p_task.add_argument('--timeout', type=int, default=DEFAULT_TASK_TIMEOUT)

    p_poll = sub.add_parser('poll', help='resume polling an existing task')
    p_poll.add_argument('--task-id', required=True)
    p_poll.add_argument('-o', '--out', default=DEFAULT_OUT_DIR)
    p_poll.add_argument('--interval', type=int, default=DEFAULT_POLL_INTERVAL)
    p_poll.add_argument('--timeout', type=int, default=DEFAULT_TASK_TIMEOUT)
    return parser


def main():
    args = build_parser().parse_args()
    try:
        if args.command == 'models':
            cmd_models(args)
        elif args.command == 'estimate':
            cmd_estimate(args)
        elif args.command == 'apply':
            cmd_apply(args)
        elif args.command == 'gen':
            cmd_gen(args)
        elif args.command == 'task':
            cmd_task(args)
        elif args.command == 'poll':
            cmd_poll(args)
    except CliError as err:
        die(err)
    except KeyboardInterrupt:
        sys.exit(130)


if __name__ == '__main__':
    main()
