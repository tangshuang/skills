#!/usr/bin/env node
/**
 * Oxwai Media CLI — single-file, zero-dependency (Node >= 18, built-in fetch).
 *
 * Wraps the Oxwai open API:
 *   GET  /api/v1/models?type=media   media model catalog (with API key; falls
 *                                    back to the public /api/store/models when
 *                                    no key is configured)
 *   POST /api/v1/file/apply      transit-upload a local file, get a short-lived URL
 *   POST /api/v1/generations     synchronous generation (image / TTS / music / sound / tools)
 *   POST /api/v1/tasks           async task (video / digital human)
 *   GET  /api/v1/tasks/:id       poll task to terminal state
 *
 * Auth: Authorization: Bearer <OXWAI_MEDIA_API_KEY>  (key looks like ak_...)
 * Base: OXWAI_MEDIA_API_BASE env override (see DEFAULT_API_BASE below).
 *
 * Outputs are zero-storage pass-through: upstream short-lived URLs or inline
 * base64 data URLs. This CLI downloads them to local files immediately —
 * do not retry the same URL later, it will expire.
 */

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const DEFAULT_API_BASE = 'https://www.oxwai.com';
const API_BASE = (process.env.OXWAI_MEDIA_API_BASE || DEFAULT_API_BASE).replace(/\/+$/, '');
const USER_AGENT = 'oxwai-media-skill/1.0';
// Outputs land in the per-user dir (~/.oxwai-media/ also holds preferences.json),
// not the CWD — a stable location across sessions and working directories.
const DEFAULT_OUT_DIR = path.join(os.homedir(), '.oxwai-media', 'outputs');
const DEFAULT_POLL_INTERVAL = 5; // seconds
const DEFAULT_TASK_TIMEOUT = 1800; // seconds (video can take a long time)
const GEN_TIMEOUT = 600_000; // ms — sync generation can take tens of seconds to minutes

const USAGE = `Usage:
  node oxwai.mjs models [--type <media|video|image|tts|...>] [--json]
      List available models from the media catalog — served as the agent
      projection (client=agent: pricing tables and UI copy stripped, desc
      monolingual, no series grouping). Default prints one model id per line
      (with type=, an "eco" marker for -eco models, and the cost range);
      --json prints the compact projection JSON (params contract / modes /
      limits / cost per model). --type filters by the model type (video /
      image / tts / music / sound / audio / asr / tool / digital_human) or
      a tool-surface value (image_tool / video_tool / audio_tool — image,
      video, audio processing tools), and accepts several comma-separated
      types (e.g. image,image_tool); omit it (or media) for the whole media
      catalog. Pricing is not in the projection — quote with 'estimate'.

  node oxwai.mjs estimate -m <model>[,<model>...] [-p key=value]... [--params-json <json>]
                          [--max-credits <n>] [--json]
      Estimate the credits cost of the planned submission — the same caliber
      the server pre-holds on submit (eco channel chain, task usage uplift,
      source-video duration probing). Free read: no billable call, nothing
      charged. Multiple models in one call via commas — the output array is
      aligned with the -m order (a failed model comes back as {model, error},
      the rest still succeed). With the API key set this hits the server
      estimate API; without a key it falls back to a local approximation from
      catalog pricing and says so. --max-credits pre-checks the eco cost
      ceiling (channels above it are excluded, same as submission).

  node oxwai.mjs gen -m <model> [-p key=value]... [--params-json <json>] [-o <dir>]
      Synchronous generation (image / TTS / music / sound / tools).
      Downloads all outputs to <dir> (default ${DEFAULT_OUT_DIR}) and prints
      local file paths + cost.
      --dry-run validates against the catalog and prints the request without
      calling the billable generation endpoint.
      --max-prompt-chars optionally applies an explicit, model-agnostic limit.

  node oxwai.mjs task -m <model> [-p key=value]... [--params-json <json>]
                      [-o <dir>] [--no-wait] [--interval <sec>] [--timeout <sec>]
                      [--max-credits <n>]
      Async generation (video / digital human). Submits the task, then polls
      every --interval seconds until terminal state, then downloads outputs.
      --no-wait: submit only, print the task id and a resume command.
      --max-credits <n>: eco cost ceiling in credits (positive integer) —
      channels priced above it are excluded from execution and fallback, and
      the pre-hold stays within the ceiling. Non-eco models ignore it.

  node oxwai.mjs poll --task-id <id> [-o <dir>] [--interval <sec>] [--timeout <sec>]
      Resume polling an existing task and download outputs on success.
      task/poll tolerate transient poll failures (network errors, 400/408/429/5xx):
      up to 4 consecutive failures are retried with backoff — polling is
      read-only and idempotent, so retrying never double-charges. A 400 on the
      poll endpoint is the server's unmapped-error fallback, not a request
      rejection. 404 (task gone/expired) and auth errors remain fatal.

  node oxwai.mjs apply <file> [--json]
      Upload a local file to the service's temporary storage and print a
      short-lived public URL (fixed 15 minutes — not adjustable, the service
      enforces it). The URL is a direct substitute for a reference-image /
      audio / video slot value in gen/task params — handier and larger-capable
      than the base64 data-URL inline form (that one bloats the request body
      and caps out on videos). Nothing is stored in the user's library: the
      file is transit-uploaded, and the same content re-uploads to the same
      key (idempotent). Upload right before submitting the generation — the
      URL expires; if a long-queued task ever rejects the input, re-apply
      and resubmit.

  node oxwai.mjs --help

Options:
  -p key=value       One engine param, repeatable. Values are parsed as JSON
                     when possible (numbers, booleans, arrays, objects), raw
                     strings otherwise. Reference images / audio must be public
                     URLs or base64 data URLs.
  --params-json <json>  Merge a full JSON object into params (after -p flags).
  -o, --out <dir>    Output directory (default ${DEFAULT_OUT_DIR}, created if missing).
  -f, --file <path>  apply: the local file to upload (positional works too).
  --json             models: print full catalog JSON. apply: print the full
                     upload response JSON.
  --dry-run          gen/task: validate and print the request; do not submit.
  --max-credits <n>  estimate: pre-check the eco cost ceiling. task: submit
                     with the ceiling (eco models only, positive integer).
  --max-prompt-chars <n>  gen/task: reject prompts above this client-enforced
                     limit. Use only when service guidance or a verified issue
                     provides a value the catalog does not expose.

Env:
  OXWAI_MEDIA_API_KEY      Required for apply/gen/task/poll. Create one in the Oxwai console
                     (starts with ak_).
  OXWAI_MEDIA_API_BASE     Service base URL (default ${DEFAULT_API_BASE}).
`;

/** @returns {string} */
function nowStamp() {
    return new Date().toISOString().slice(11, 19); // HH:MM:SS
}

function log(msg) {
    process.stdout.write(`${msg}\n`);
}

function die(code, msg) {
    process.stderr.write(`${msg}\n`);
    process.exit(code);
}

/** Parse a `-p key=value` value: JSON when possible, raw string otherwise. */
function parseParamValue(raw) {
    try {
        return JSON.parse(raw);
    } catch {
        return raw;
    }
}

/**
 * Minimal argv parser: first positional is the command, the rest are flags.
 * @returns {{ command: string, flags: Map<string, string[]>, positional: string[] }}
 */
function parseArgv(argv) {
    const [command = '', ...rest] = argv;
    const flags = new Map();
    const positional = [];
    /** @type {[string, boolean][]} value-taken: -p, -m, -o, --params-json, --task-id, --interval, --timeout */
    const VALUE_FLAGS = new Map([
        ['p', true], ['m', true], ['o', true], ['out', true],
        ['params-json', true], ['task-id', true], ['interval', true], ['timeout', true],
        ['max-prompt-chars', true], ['max-credits', true], ['type', true],
        ['f', true], ['file', true],
    ]);
    for (let i = 0; i < rest.length; i += 1) {
        const token = rest[i];
        if (token === '--help' || token === '-h') {
            flags.set('help', ['true']);
            continue;
        }
        let name = null;
        let inlineValue = null;
        if (token.startsWith('--')) {
            const eq = token.indexOf('=');
            if (eq > -1) {
                name = token.slice(2, eq);
                inlineValue = token.slice(eq + 1);
            } else {
                name = token.slice(2);
            }
        } else if (token.startsWith('-') && token.length > 1) {
            name = token.slice(1);
        } else {
            positional.push(token);
            continue;
        }
        const takesValue = VALUE_FLAGS.has(name);
        let value = inlineValue;
        if (takesValue && value === null) {
            i += 1;
            value = rest[i];
            if (value === undefined) die(2, `Missing value for --${name}`);
        } else if (!takesValue && value === null) {
            value = 'true';
        }
        const list = flags.get(name) || [];
        list.push(value);
        flags.set(name, list);
    }
    return { command, flags, positional };
}

const IS_WINDOWS = process.platform === 'win32';

/** Platform-aware instructions for setting up the API key. */
function apiKeySetupHint() {
    if (IS_WINDOWS) {
        return [
            'Get one from the Oxwai console (it starts with ak_), then persist it (visible to NEW processes only):',
            '  setx OXWAI_MEDIA_API_KEY ak_xxx',
            'and restart the terminal / Claude Code so spawned processes inherit it.',
            'Current session only:',
            "  PowerShell:  $env:OXWAI_MEDIA_API_KEY = 'ak_xxx'",
            '  cmd:         set OXWAI_MEDIA_API_KEY=ak_xxx',
            '  Git Bash:    export OXWAI_MEDIA_API_KEY=ak_xxx',
        ].join('\n');
    }
    return "Get one from the Oxwai console (it starts with ak_), then:\n  echo 'export OXWAI_MEDIA_API_KEY=ak_xxx' >> ~/.zshenv && source ~/.zshenv";
}

function requireApiKey() {
    const key = (process.env.OXWAI_MEDIA_API_KEY || '').trim();
    if (!key) {
        die(2, `[config] OXWAI_MEDIA_API_KEY is not set.\n${apiKeySetupHint()}`);
    }
    return key;
}

/**
 * HTTP request helper. Throws a formatted Error on non-2xx.
 * @param {{ path: string, method?: string, body?: object|null, auth?: string|null, timeoutMs?: number }} args
 */
async function request({ path, method = 'GET', body = null, auth = null, timeoutMs = null }) {
    const headers = {
        'User-Agent': USER_AGENT,
        Accept: 'application/json',
    };
    if (auth) headers.Authorization = `Bearer ${auth}`;
    if (body !== null) headers['Content-Type'] = 'application/json';
    const options = { method, headers, body: body === null ? undefined : JSON.stringify(body) };
    if (timeoutMs) {
        const controller = new AbortController();
        options.signal = controller.signal;
        setTimeout(() => controller.abort(), timeoutMs).unref?.();
    }
    let res;
    try {
        res = await fetch(`${API_BASE}${path}`, options);
    } catch (err) {
        throw new Error(`[network] Cannot reach ${API_BASE}${path}: ${String(err)}`);
    }
    const text = await res.text();
    let json = null;
    try {
        json = text ? JSON.parse(text) : null;
    } catch {
        json = null;
    }
    if (!res.ok) {
        const errCode = json?.code ?? res.status;
        const errMsg = json?.err || json?.error?.message || json?.message || text.slice(0, 300) || '(empty response body)';
        const diagnostics = ['server', 'cf-ray', 'cf-cache-status', 'x-request-id']
            .map((name) => [name, res.headers.get(name)])
            .filter(([, value]) => value)
            .map(([name, value]) => `${name}=${value}`)
            .join(' ');
        const error = new Error(`[HTTP ${res.status}] ${errCode}: ${errMsg}${diagnostics ? ` (${diagnostics})` : ''}`);
        // @ts-ignore — attach status for hint mapping
        error.httpStatus = res.status;
        throw error;
    }
    return json;
}

/** Map HTTP status to an actionable hint for the agent. */
function hintForStatus(status) {
    if (status === 400) {
        return 'Hint: 400 is an application/parameter rejection, not proof of a Cloudflare problem. Run a --dry-run, shorten the prompt or remove undocumented params, then try once.';
    }
    if (status === 401) return 'Hint: OXWAI_MEDIA_API_KEY missing or invalid (must start with ak_).';
    if (status === 402) return 'Hint: insufficient credits — top up the account, then retry.';
    if (status === 403) return 'Hint: access denied — the account level cannot use this model/api, or the key lacks permission.';
    if (status === 404) return 'Hint: not found — check the model id (run `models`) or the task id.';
    if (status === 406) return 'Hint: unknown model — run `models` and use an exact id from the catalog.';
    if (status === 429) return 'Hint: rate limited — wait a moment and retry.';
    if (status >= 500) return 'Hint: server-side error — safe to retry after a short wait.';
    return '';
}

const MIME_EXT = {
    'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp', 'image/gif': 'gif',
    'video/mp4': 'mp4', 'video/webm': 'webm', 'video/quicktime': 'mov',
    'audio/mpeg': 'mp3', 'audio/mp3': 'mp3', 'audio/wav': 'wav', 'audio/x-wav': 'wav',
    'audio/mp4': 'm4a', 'audio/aac': 'aac', 'audio/ogg': 'ogg', 'audio/flac': 'flac',
    'audio/x-m4a': 'm4a', 'application/json': 'json', 'text/plain': 'txt',
};

function extFromMime(mime) {
    if (!mime) return null;
    return MIME_EXT[String(mime).split(';')[0].trim().toLowerCase()] || null;
}

function extFromUrl(url) {
    try {
        const p = new URL(url).pathname;
        const m = /\.([a-zA-Z0-9]{1,5})$/.exec(p);
        return m ? m[1].toLowerCase() : null;
    } catch {
        return null;
    }
}

function safeModelTag(model) {
    return String(model || 'output').replace(/[^a-zA-Z0-9._-]+/g, '-').slice(0, 60);
}

/**
 * Save one output to a local file. Handles http(s) URLs and data URLs.
 * @returns {Promise<string>} absolute file path written
 */
async function saveOutput(output, index, outDir, modelTag) {
    const source = String(output?.source || output?.url || '');
    if (!source) throw new Error(`[output] output #${index + 1} has no source field`);
    const stamp = Date.now().toString(36);
    if (source.startsWith('data:')) {
        const m = /^data:([^;,]*)?(;base64)?,(.*)$/s.exec(source);
        if (!m) throw new Error(`[output] cannot parse data URL of output #${index + 1}`);
        const mime = m[1] || output?.mimetype || null;
        const isBase64 = Boolean(m[2]);
        const data = isBase64 ? Buffer.from(m[3], 'base64') : Buffer.from(decodeURIComponent(m[3]));
        const ext = extFromMime(mime) || 'bin';
        const file = path.resolve(outDir, `${safeModelTag(modelTag)}-${stamp}-${index + 1}.${ext}`);
        fs.writeFileSync(file, data);
        return file;
    }
    let res;
    try {
        res = await fetch(source, { headers: { 'User-Agent': USER_AGENT } });
    } catch (err) {
        throw new Error(`[output] failed to download output #${index + 1}: ${String(err)}`);
    }
    if (!res.ok) throw new Error(`[output] download HTTP ${res.status} for output #${index + 1}`);
    const ext = extFromMime(res.headers.get('content-type')) || extFromUrl(source) || 'bin';
    const file = path.resolve(outDir, `${safeModelTag(modelTag)}-${stamp}-${index + 1}.${ext}`);
    const buf = Buffer.from(await res.arrayBuffer());
    fs.writeFileSync(file, buf);
    return file;
}

/** Download every output, print local paths. @returns {string[]} paths */
async function saveAllOutputs(outputs, outDir, model) {
    const list = Array.isArray(outputs) ? outputs.filter(Boolean) : [];
    if (!list.length) {
        log('warning: generation succeeded but returned no outputs');
        return [];
    }
    fs.mkdirSync(path.resolve(outDir), { recursive: true });
    const paths = [];
    for (let i = 0; i < list.length; i += 1) {
        try {
            const p = await saveOutput(list[i], i, outDir, model);
            paths.push(p);
            const duration = list[i]?.duration ? ` (${list[i].duration}s)` : '';
            log(`  saved: ${p}${duration}`);
        } catch (err) {
            // The generation is already billed here. Preserve the signed source
            // locally so a transient download failure does not lose the result.
            const source = String(list[i]?.source || list[i]?.url || '');
            const refFile = path.resolve(outDir, `${safeModelTag(model)}-${Date.now().toString(36)}-${i + 1}.failed-source.txt`);
            if (source) fs.writeFileSync(refFile, `${source}\n`);
            throw new Error(`${String(err?.message || err)}${source ? `\nOutput source saved for immediate retry: ${refFile}` : ''}`);
        }
    }
    return paths;
}

function buildParams(flags) {
    const params = {};
    for (const kv of flags.get('p') || []) {
        const eq = kv.indexOf('=');
        if (eq < 1) die(2, `Bad -p "${kv}" — expected key=value`);
        const key = kv.slice(0, eq);
        params[key] = parseParamValue(kv.slice(eq + 1));
    }
    const rawJson = flags.get('params-json')?.[0];
    if (rawJson) {
        let parsed;
        try {
            parsed = JSON.parse(rawJson);
        } catch (err) {
            die(2, `--params-json is not valid JSON: ${String(err)}`);
        }
        if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
            die(2, '--params-json must be a JSON object');
        }
        Object.assign(params, parsed);
    }
    return params;
}

function fail(err) {
    const status = err?.httpStatus;
    const hint = status ? hintForStatus(status) : '';
    die(1, `${String(err?.message || err)}${hint ? `\n${hint}` : ''}`);
}

/** merge one ?type= response into `merged` (models/types/vendors deduped by id / value) */
function mergeCatalogInto(merged, seen, json) {
    if (!json || typeof json !== 'object') return;
    for (const key of ['models', 'types', 'vendors']) {
        for (const item of Array.isArray(json[key]) ? json[key] : []) {
            const marker = item && typeof item === 'object'
                ? `models:${item.id}` : `${key}:${item}`;
            if (seen.has(marker)) continue;
            seen.add(marker);
            merged[key].push(item);
        }
    }
}

async function fetchCatalog(auth = null, type = 'media') {
    if (auth) {
        // client=agent: compact projection (LLM context-sensitive) — pricing tables
        // (ecoChain / costDetail) stripped, UI copy keys dropped, desc monolingual,
        // no top-level series. Pricing goes through `estimate` instead.
        // A comma-separated --type becomes one request per type, merged and deduped
        // here — never relying on the server's own comma multi-value syntax (not
        // every deployment supports it; media overlaps single types, so dedupe
        // is mandatory). Unknown types degrade to an empty list server-side,
        // so image_tool on a deployment without surface values adds nothing.
        const types = type.split(',').map((t) => t.trim()).filter(Boolean);
        if (!types.length) types.push('media');
        const merged = { models: [], types: [], vendors: [] };
        const seen = new Set();
        for (const t of types) {
            const json = await request({ path: `/api/v1/models?type=${encodeURIComponent(t)}&client=agent`, auth });
            if (json?.object === 'list' && Array.isArray(json?.data)) {
                process.stderr.write('note: this server does not support ?type= yet (returned the OpenAI chat list); using the public catalog\n');
                return request({ path: '/api/store/models' });
            }
            mergeCatalogInto(merged, seen, json);
        }
        return merged;
    }
    return request({ path: '/api/store/models' });
}

function catalogItems(json) {
    return ['models', 'media', 'llm', 'chat']
        .map((key) => json?.[key])
        .find(Array.isArray) || (Array.isArray(json) ? json : null);
}

/* ---------------- agent projection (client=agent twin) ---------------- */

/** tagged multilingual string → first language segment (plain strings pass through). */
function firstTaggedSegment(text) {
    const raw = String(text || '');
    const m = /^<(?:zh-CN|zh-HK|en-US)>([\s\S]*?)<\/(?:zh-CN|zh-HK|en-US)>/.exec(raw);
    return m ? m[1].trim() : raw;
}

const AGENT_MODEL_KEYS = ['id', 'type', 'name', 'description', 'vendor', 'taskBased', 'cancellable', 'userLevel', 'releasedAt', 'capability', 'limits', 'cost', 'recommend', 'referencePromptFormat', 'audio', 'voiceClone'];
const AGENT_PARAM_KEYS = ['type', 'required', 'default', 'enum', 'available', 'min', 'max', 'values', 'durationByResolution', 'desc'];
const AGENT_INPUT_FILE_KEYS = ['type', 'multiple', 'max', 'min', 'required', 'accept'];
const AGENT_MODE_KEYS = ['key', 'fileFields', 'required', 'disabledFields', 'counts', 'durationFollows'];

/**
 * Local twin of the server's client=agent projection, applied to the key-less
 * public catalog (which is not compacted): same key whitelists (pricing tables
 * and UI copy keys dropped, desc monolingual) so both paths yield the same shape.
 */
function compactModelForAgent(model) {
    if (!model || typeof model !== 'object') return model;
    const pick = (spec, keys) => {
        const kept = {};
        for (const key of keys) {
            if (key === 'desc' || key === 'description') {
                const text = spec?.[key];
                if (typeof text === 'string' && text) kept[key] = firstTaggedSegment(text);
            } else if (spec?.[key] !== undefined) {
                kept[key] = spec[key];
            }
        }
        return kept;
    };
    const out = pick(model, AGENT_MODEL_KEYS);
    out.params = Object.fromEntries(Object.entries(model.params || {}).map(([key, spec]) => [key, pick(spec, AGENT_PARAM_KEYS)]));
    out.inputFiles = Object.fromEntries(Object.entries(model.inputFiles || {}).map(([key, spec]) => [key, pick(spec, AGENT_INPUT_FILE_KEYS)]));
    out.modes = (Array.isArray(model.modes) ? model.modes : []).map((mode) => pick(mode, AGENT_MODE_KEYS));
    return out;
}

function unwrapCatalog(json) {
    if (json && typeof json === 'object' && !Array.isArray(json) && 'data' in json && 'code' in json) {
        json = json.data ?? {};
    }
    return json;
}

async function getModelEntry(model, auth = null) {
    const items = catalogItems(unwrapCatalog(await fetchCatalog(auth)));
    const entry = items?.find((item) => item?.id === model);
    if (!entry) {
        const error = new Error(`[preflight] model "${model}" is not in the catalog. Run \`models --json\`, then use the exact id.`);
        error.httpStatus = 406;
        throw error;
    }
    return entry;
}

function validateCatalogParams(entry, params) {
    const issues = [];
    const contracts = entry?.params || {};
    const fileSlots = entry?.inputFiles || {};
    for (const [key, value] of Object.entries(params)) {
        const contract = contracts[key];
        const fileSlot = fileSlots[key];
        if (!contract && !fileSlot) {
            issues.push(`unknown param "${key}"`);
            continue;
        }
        if (fileSlot) {
            // Input-file slot (e.g. first_frame_url, reference_image_urls): values are
            // public http(s) URLs or base64 data URLs. Multiple-file slots take an array
            // (a single bare URL is normalized to a one-element array for submission).
            const isMultiple = fileSlot.multiple === true;
            let values;
            if (Array.isArray(value)) {
                values = value;
            } else if (typeof value === 'string') {
                values = [value];
                if (isMultiple) params[key] = values;
            } else {
                issues.push(`"${key}" must be a URL string${isMultiple ? ' or an array of URL strings' : ''}`);
                continue;
            }
            if (!isMultiple && values.length > 1) {
                issues.push(`"${key}" accepts a single file, got ${values.length}`);
            }
            if (fileSlot.max !== undefined && values.length > fileSlot.max) {
                issues.push(`"${key}" accepts at most ${fileSlot.max} file(s), got ${values.length}`);
            }
            for (const item of values) {
                if (typeof item !== 'string' || !/^(https?:\/\/|data:)/i.test(item)) {
                    issues.push(`"${key}" entries must be public http(s) URLs or data: URLs`);
                    break;
                }
            }
            continue;
        }
        if (contract.type === 'string' && typeof value !== 'string') issues.push(`"${key}" must be a string`);
        if (contract.type === 'number' && typeof value !== 'number') issues.push(`"${key}" must be a number`);
        if (contract.type === 'boolean' && typeof value !== 'boolean') issues.push(`"${key}" must be a boolean`);
        if (Array.isArray(contract.enum) && !contract.enum.some((choice) => choice === value)) {
            issues.push(`"${key}" must be one of ${JSON.stringify(contract.enum)}`);
        }
        if (contract.type === 'number' && typeof value === 'number') {
            if (contract.min !== undefined && value < contract.min) issues.push(`"${key}" must be >= ${contract.min}`);
            if (contract.max !== undefined && value > contract.max) issues.push(`"${key}" must be <= ${contract.max}`);
        }
    }
    for (const [key, contract] of Object.entries(contracts)) {
        if (contract?.required && params[key] === undefined) issues.push(`missing required param "${key}"`);
    }
    return issues;
}

function validatePromptLimit(entry, params, maxPromptChars) {
    const prompt = params?.prompt;
    if (typeof prompt !== 'string') return [];
    const limits = [];
    const catalogLimit = Number(entry?.limits?.promptChars);
    if (Number.isFinite(catalogLimit) && catalogLimit > 0) {
        limits.push({ source: 'catalog promptChars', value: catalogLimit });
    }
    if (maxPromptChars !== undefined) {
        limits.push({ source: '--max-prompt-chars', value: maxPromptChars });
    }
    return limits
        .filter((limit) => prompt.length > limit.value)
        .map((limit) => `prompt has ${prompt.length} characters, above ${limit.source} limit ${limit.value}`);
}

async function preflight(command, model, params, auth, { maxPromptChars } = {}) {
    const entry = await getModelEntry(model, auth);
    if (command === 'gen' && entry?.taskBased === true) {
        throw new Error(`[preflight] ${model} is taskBased=true; use \`task\`, not \`gen\`.`);
    }
    if (command === 'task' && entry?.taskBased === false) {
        throw new Error(`[preflight] ${model} is taskBased=false; use \`gen\`, not \`task\`.`);
    }
    const issues = [
        ...validateCatalogParams(entry, params),
        ...validatePromptLimit(entry, params, maxPromptChars),
    ];
    if (issues.length) {
        throw new Error(`[preflight] refusing the billable call:\n- ${issues.join('\n- ')}`);
    }
    return entry;
}

function printDryRun(command, entry, params, maxCredits) {
    const safeParams = Object.fromEntries(Object.entries(params).map(([key, value]) => [
        key,
        typeof value === 'string' && value.startsWith('data:') && value.length > 120
            ? `${value.slice(0, 80)}...[${value.length} chars]`
            : value,
    ]));
    const merged = paramsWithDefaults(entry, params);
    const duration = Number(merged.duration);
    const est = estimateCost(entry, merged, Number.isFinite(duration) ? duration : null);
    log(`[dry-run] no billable API call was made; model=${entry.id} taskBased=${entry.taskBased}`);
    if (est.min === null || est.min === undefined) {
        log(`[dry-run] cost: unknown from the compact catalog — run \`estimate -m ${entry.id} ...\` for the server-side pre-hold figure`);
    } else {
        log(`[dry-run] estimated cost: ${formatEstimate(est)} (catalog range; run \`estimate -m ${entry.id} ...\` for the exact pre-hold figure)`);
    }
    if (maxCredits !== undefined) {
        log(`[dry-run] max_credits=${maxCredits} (eco cost ceiling — channels above it are excluded)`);
    }
    log(JSON.stringify({
        command,
        model: entry.id,
        params: safeParams,
        ...(maxCredits !== undefined ? { max_credits: maxCredits } : {}),
    }, null, 2));
}

function promptLimitOption(flags) {
    const raw = flags.get('max-prompt-chars')?.[0];
    if (raw === undefined) return undefined;
    const value = Number(raw);
    if (!Number.isInteger(value) || value <= 0) {
        die(2, `--max-prompt-chars must be a positive integer (got "${raw}")`);
    }
    return value;
}

/* ---------------- commands ---------------- */

/** Compact one-line cost summary for a catalog entry's cost field. */
function summarizeCostItem(cost) {
    if (cost === null || cost === undefined || cost === '') return '';
    if (typeof cost === 'number') return `${cost} credits`;
    if (typeof cost === 'object') {
        const min = Number(cost.min);
        const max = Number(cost.max);
        if (Number.isFinite(min)) {
            const range = Number.isFinite(max) && max !== min ? `-${max}` : '';
            const unit = cost.unit ? ` credits/${cost.unit}` : ' credits';
            return `${min}${range}${unit}`;
        }
        if (cost.charge !== undefined) return `${cost.charge} credits`;
        return JSON.stringify(cost);
    }
    return String(cost);
}

/* ---------------- cost estimation ---------------- */

/**
 * Specificity of a tier `when` clause against the params, or -1 when it does
 * not match. Unconditional tiers (no `when`) match with specificity 0.
 */
function tierMatchScore(when, params) {
    if (!when || typeof when !== 'object') return 0;
    let score = 0;
    for (const [key, cond] of Object.entries(when)) {
        const value = params?.[key];
        if (cond && typeof cond === 'object' && !Array.isArray(cond)) {
            const count = Array.isArray(value) ? value.length
                : typeof value === 'string' && value ? 1
                    : typeof value === 'number' ? value : 0;
            if (!(count > (cond.gt ?? -Infinity))) return -1;
        } else {
            const a = typeof value === 'string' && typeof cond === 'string' ? value.toLowerCase() : value;
            const b = typeof cond === 'string' ? String(cond).toLowerCase() : cond;
            if (a !== b) return -1;
        }
        score += 1;
    }
    return score;
}

/** Best-matching tier rate, or the min–max spread across tiers when nothing matches. */
function tierRateRange(tiers, params) {
    let best = null;
    let bestScore = -1;
    for (const tier of Array.isArray(tiers) ? tiers : []) {
        const score = tierMatchScore(tier?.when, params);
        if (score >= 0 && score > bestScore) {
            best = tier;
            bestScore = score;
        }
    }
    const credits = Number(best?.credits);
    if (Number.isFinite(credits)) return { min: credits, max: credits };
    const values = (tiers || []).map((t) => Number(t?.credits)).filter(Number.isFinite);
    if (!values.length) return null;
    return { min: Math.min(...values), max: Math.max(...values) };
}

function inputCount(params, field) {
    if (!field) return 0;
    for (const key of [field, `${field}_urls`, `${field}_url`, `${field}s`]) {
        const value = params?.[key];
        if (Array.isArray(value)) return value.length;
        if (typeof value === 'string' && value) return 1;
        if (typeof value === 'number') return value;
    }
    return 0;
}

function estimateAdditives(costDetail, params, duration) {
    let extraMin = 0;
    let extraMax = 0;
    for (const additive of Array.isArray(costDetail?.additives) ? costDetail.additives : []) {
        const count = inputCount(params, additive?.field);
        if (!count) continue;
        if (Number.isFinite(Number(additive?.perUnit))) {
            extraMin += additive.perUnit * count;
            extraMax += additive.perUnit * count;
        } else if (additive?.perInputSecond) {
            const rate = tierRateRange(additive.perInputSecond.tiers, params);
            if (rate) {
                const table = additive.perInputSecond.minTotalSeconds || {};
                const minSeconds = Number(table[String(duration)] ?? table[duration]);
                const seconds = Number.isFinite(minSeconds) ? minSeconds : (duration || 0);
                extraMin += rate.min * seconds;
                extraMax += rate.max * seconds;
            }
        }
    }
    return { extraMin, extraMax };
}

/** Fill omitted params with the model's declared defaults. */
function paramsWithDefaults(entry, params) {
    const merged = { ...params };
    for (const [key, contract] of Object.entries(entry?.params || {})) {
        if (merged[key] === undefined && contract && contract.default !== undefined) {
            merged[key] = contract.default;
        }
    }
    return merged;
}

/**
 * Params-aware cost estimate from catalog pricing.
 * @returns {{pricing: string, min: number|null, max: number|null, perSecond?: {min:number,max:number}|null, channels?: number, note?: string}}
 */
function estimateCost(entry, params, duration) {
    const ecoChain = (Array.isArray(entry?.ecoChain) ? entry.ecoChain : []).filter(Boolean);
    if (ecoChain.length) {
        let rateMin = Infinity;
        let rateMax = Infinity;
        for (const channel of ecoChain) {
            const range = tierRateRange(channel?.costDetail?.tiers, params)
                || (Number.isFinite(Number(channel?.cost?.min))
                    ? { min: Number(channel.cost.min), max: Number(channel.cost.max) }
                    : null);
            if (!range) continue;
            rateMin = Math.min(rateMin, range.min);
            rateMax = Math.min(rateMax, range.max);
        }
        if (!Number.isFinite(rateMin)) return { pricing: 'eco-chain', min: null, max: null };
        return {
            pricing: 'eco-chain',
            perSecond: { min: rateMin, max: rateMax },
            min: duration ? rateMin * duration : null,
            max: duration ? rateMax * duration : null,
            channels: ecoChain.length,
            note: 'dynamic pricing across the eco channel chain; the cheapest channel is picked at runtime',
        };
    }
    const detail = entry?.costDetail;
    if (detail && (Array.isArray(detail.tiers) && detail.tiers.length || detail.credits !== undefined)) {
        // A best-matching tier is more specific than the flat credits number.
        const base = tierRateRange(detail.tiers, params)
            || (detail.credits !== undefined
                ? { min: Number(detail.credits), max: Number(detail.credits) }
                : null);
        if (base) {
            const perSecond = detail.baseUnit === 'perOutputSecond';
            const extra = estimateAdditives(detail, params, duration);
            const factor = perSecond && duration ? duration : 1;
            return {
                pricing: perSecond ? 'per-second' : 'per-output',
                perSecond: perSecond ? base : null,
                min: base.min * factor + extra.extraMin,
                max: base.max * factor + extra.extraMax,
                note: perSecond && !duration ? 'per-second rate; pass -p duration=<s> for a total' : undefined,
            };
        }
    }
    const cost = entry?.cost;
    if (cost && Number.isFinite(Number(cost.min))) {
        return { pricing: 'range', min: Number(cost.min), max: Number(cost.max) };
    }
    return { pricing: 'unknown', min: null, max: null };
}

function fmtCredits(value) {
    if (value === null || value === undefined || !Number.isFinite(value)) return 'unknown';
    if (Number.isInteger(value)) return String(value);
    const digits = Math.abs(value) < 1 ? 1000 : 100;
    return String(Math.round(value * digits) / digits);
}

function formatEstimate(est) {
    if (est.min === null || est.min === undefined) {
        if (est.perSecond) {
            const rate = est.perSecond.min === est.perSecond.max
                ? `${fmtCredits(est.perSecond.min)} credits/second`
                : `${fmtCredits(est.perSecond.min)}-${fmtCredits(est.perSecond.max)} credits/second`;
            return `${rate} (${est.note || 'rate only'})`;
        }
        return 'unknown';
    }
    if (est.max !== null && est.max !== undefined && est.max !== est.min) {
        return `${fmtCredits(est.min)}-${fmtCredits(est.max)} credits${est.note ? ` (${est.note})` : ''}`;
    }
    return `${fmtCredits(est.min)} credits${est.note ? ` (${est.note})` : ''}`;
}

/** Params that drive price, with whether each came from the model default. */
function priceRelevantParams(entry, given) {
    const merged = paramsWithDefaults(entry, given);
    const rows = [];
    for (const key of ['resolution', 'duration']) {
        if (merged[key] !== undefined) {
            rows.push(`${key}=${JSON.stringify(merged[key])}${given[key] === undefined ? ' (default)' : ''}`);
        }
    }
    for (const key of Object.keys(entry?.inputFiles || {})) {
        if (merged[key] !== undefined) {
            const value = merged[key];
            const shown = Array.isArray(value) ? `${value.length} file(s)` : 'provided';
            rows.push(`${key}=${shown}`);
        }
    }
    return { merged, rows };
}

/** Parse --max-credits into a positive integer (or undefined when absent). */
function maxCreditsOption(flags) {
    const raw = flags.get('max-credits')?.[0];
    if (raw === undefined) return undefined;
    const value = Number(raw);
    if (!Number.isInteger(value) || value <= 0) {
        die(2, `--max-credits must be a positive integer (got "${raw}")`);
    }
    return value;
}

/** Render one estimate entry (server shape, or the local fallback's same shape). */
function printEstimateEntry(item) {
    if (!item || typeof item !== 'object') return;
    if (item.error) {
        log(`[estimate] model=${item.model} → ERROR: ${item.error}`);
        return;
    }
    const taskBased = item.task_based === true ? ' taskBased=true' : '';
    let cost = `${fmtCredits(item.estimated_cost)} credits`;
    if (Array.isArray(item.chain) && item.chain.length) {
        cost += ` — max ${fmtCredits(item.max_cost)} across ${item.chain.length} channels (cheapest picked at runtime, billed by the channel actually executed)`;
    } else if (Number.isFinite(Number(item.max_cost)) && Number(item.max_cost) !== Number(item.estimated_cost)) {
        cost += ` — max ${fmtCredits(item.max_cost)}`;
    }
    log(`[estimate] model=${item.model}${taskBased} est=${cost}`);
    const follows = item.duration_follows;
    if (follows && (Number(follows.outputDuration) > 0 || Number(follows.inputDuration) > 0)) {
        log(`  duration follows source: ~${follows.inputDuration}s input → ~${follows.outputDuration}s output (probed)`);
    }
    if (item.note) log(`  note: ${item.note}`);
}

/** Local approximation entry (same shape as the server estimate entry) for key-less use. */
function localEstimateEntry(entry, params) {
    const { merged } = priceRelevantParams(entry, params);
    const duration = Number(merged.duration);
    const est = estimateCost(entry, merged, Number.isFinite(duration) ? duration : null);
    return {
        model: entry.id,
        task_based: entry.taskBased === true,
        estimated_cost: est.min,
        max_cost: est.max,
        pricing: est.pricing,
        note: 'local approximation from catalog pricing (no API key configured); set OXWAI_MEDIA_API_KEY for the server-side estimate (pre-hold caliber)',
        disclaimer: 'estimate only — final billing settles when the generation completes',
    };
}

/** Key-less fallback: one catalog fetch, one local entry per model (errors as {model, error}). */
async function localEstimateEntries(models, params) {
    const items = catalogItems(unwrapCatalog(await fetchCatalog(null)));
    const entries = [];
    for (const model of models) {
        const entry = items?.find((item) => item?.id === model);
        if (!entry) {
            entries.push({ model, error: `unknown model "${model}" — run \`models\` and use an exact id` });
            continue;
        }
        entries.push(localEstimateEntry(entry, params));
    }
    return entries;
}

async function cmdEstimate(flags) {
    const apiKey = (process.env.OXWAI_MEDIA_API_KEY || '').trim() || null;
    const models = String(flags.get('m')?.[0] || '').split(',').map((s) => s.trim()).filter(Boolean);
    if (!models.length) die(2, 'estimate requires -m <model> (comma-separated for multiple; run `models` to list ids)');
    const params = buildParams(flags);
    const maxCredits = maxCreditsOption(flags);
    /** @type {any[]} one entry per requested model, aligned with the -m order */
    let entries;
    if (apiKey) {
        // Server-side estimate (POST /api/v1/models?action=estimate): pre-hold caliber —
        // eco channel chain, task usage uplift, source-video duration probing. Free read,
        // nothing charged. One failed model comes back as {model, error}, the rest succeed.
        const body = { params };
        if (maxCredits !== undefined) body.max_credits = maxCredits;
        const result = await request({
            path: `/api/v1/models?type=media&action=estimate&model=${models.join(',')}`,
            method: 'POST',
            body,
            auth: apiKey,
            timeoutMs: 120_000,
        });
        entries = Array.isArray(result) ? result : [result];
    } else {
        process.stderr.write('note: no API key configured — local approximation from catalog pricing;\n');
        process.stderr.write('      set OXWAI_MEDIA_API_KEY for the server-side estimate (pre-hold caliber)\n');
        entries = await localEstimateEntries(models, params);
    }
    if (flags.has('json')) {
        log(JSON.stringify(entries, null, 2));
        return;
    }
    for (const item of entries) printEstimateEntry(item);
    log('');
    if (apiKey) {
        log('(all figures are server estimates in the pre-hold caliber — nothing charged by estimate; task-based models pre-hold estimated_cost on submit and settle at terminal state)');
    } else {
        log('(local approximation — set the API key for the server-side estimate)');
    }
}

async function cmdModels(flags) {
    // With a key, use the authenticated v1 media catalog (already client=agent compacted
    // and type-filtered server-side); without one, the public catalog — apply the same
    // compaction and type filter locally so both paths yield the same shape.
    const apiKey = (process.env.OXWAI_MEDIA_API_KEY || '').trim();
    const typeFilter = String(flags.get('type')?.[0] || '').trim();
    const json = unwrapCatalog(await fetchCatalog(apiKey, typeFilter || 'media'));
    if (!apiKey && json && typeof json === 'object') {
        if (Array.isArray(json.models)) {
            // Surface values (image_tool / video_tool / audio_tool) are not model types —
            // they match the entry's `surfaces` list instead (public catalog carries it;
            // tool models are type='tool' + their canvas entry in surfaces).
            const typeSet = new Set(typeFilter.split(',').map((t) => t.trim()).filter(Boolean));
            const matchesType = (item) => {
                if (!item || typeof item !== 'object') return !typeSet.size;
                if (!typeSet.size) return true;
                for (const t of typeSet) {
                    if (item.type === t || (Array.isArray(item.surfaces) && item.surfaces.includes(t))) return true;
                }
                return false;
            };
            json.models = json.models
                .filter(matchesType)
                .map(compactModelForAgent);
        }
        delete json.series;
    }
    if (flags.has('json')) {
        // compact single-line JSON — LLM-consumable, far fewer tokens than pretty-print
        log(JSON.stringify(json));
        return;
    }
    const list = ['models', 'media', 'llm', 'chat']
        .map((key) => json?.[key])
        .find(Array.isArray);
    const items = list || (Array.isArray(json) ? json : null);
    if (!items) {
        log('(catalog shape not recognized — printing full JSON)');
        log(JSON.stringify(json, null, 2));
        return;
    }
    log(`# ${items.length} models${typeFilter ? ` (type=${typeFilter})` : ''}`);
    for (const item of items) {
        if (item && typeof item === 'object' && item.id) {
            const parts = [String(item.id)];
            if (item.type) parts.push(`type=${item.type}`);
            if (item.seriesId) parts.push(`series=${item.seriesId}`);
            const isEco = String(item.id).endsWith('-eco')
                || (Array.isArray(item.ecoChain) && item.ecoChain.length > 0);
            if (isEco) parts.push('eco');
            const cost = summarizeCostItem(item.cost);
            if (cost) parts.push(cost);
            log(parts.join('  '));
        } else {
            log(String(item));
        }
    }
    log('\n(eco = dynamically-priced economical variant; run `estimate -m <id>[,<id>...]` to compare');
    log(' costs across models in one call — server-side, pre-hold caliber; or --json for the full catalog:');
    log(' per-model params contract, modes, limits, cost)');
}

async function submitTask(model, params, auth, maxCredits) {
    const result = await request({
        path: '/api/v1/tasks',
        method: 'POST',
        body: {
            model,
            params,
            ...(maxCredits !== undefined ? { max_credits: maxCredits } : {}),
        },
        auth,
    });
    const taskId = result?.task_id;
    if (!taskId) throw new Error(`[api] task submit returned no task_id: ${JSON.stringify(result).slice(0, 300)}`);
    // request_id: consumption record id (billing/log attribution key); task_id: polling handle only
    return { taskId, requestId: result?.request_id || null };
}

async function cmdGen(flags) {
    // Dry-run only needs the public catalog, so it remains usable before the key is configured.
    const auth = flags.has('dry-run') ? (process.env.OXWAI_MEDIA_API_KEY || '').trim() || null : requireApiKey();
    const model = flags.get('m')?.[0];
    if (!model) die(2, 'gen requires -m <model> (run `models` to list ids)');
    const params = buildParams(flags);
    const outDir = flags.get('o')?.[0] || flags.get('out')?.[0] || DEFAULT_OUT_DIR;
    const entry = await preflight('gen', model, params, auth, {
        maxPromptChars: promptLimitOption(flags),
    });
    if (flags.has('dry-run')) {
        printDryRun('gen', entry, params);
        return;
    }
    log(`> generating (sync) model=${model} ...`);
    const result = await request({
        path: '/api/v1/generations',
        method: 'POST',
        body: { model, params },
        auth,
        timeoutMs: GEN_TIMEOUT,
    });
    const cost = result?.cost;
    const requestId = result?.request_id;
    if (requestId) log(`request_id: ${requestId} (consumption record id — matches the billing/consumption page)`);
    try {
        await saveAllOutputs(result?.outputs, outDir, model);
    } catch (err) {
        if (cost !== undefined) log(`cost: ${cost} credits (generation succeeded, download failed)`);
        throw err;
    }
    if (cost !== undefined) log(`cost: ${cost} credits`);
}

/**
 * Transient poll-stage failures worth retrying. Polling GET /tasks/:id is
 * read-only and idempotent (server caches terminal results), so retrying is
 * safe and never double-charges. Note a 400 on THIS endpoint is the server's
 * unmapped-error fallback ("Bad Request"), not a request rejection; a 404
 * (task gone) and auth/billing codes stay fatal.
 */
function isTransientPollError(err) {
    const status = err?.httpStatus;
    if (status === undefined || status === null) return true; // network-layer failure
    return status === 400 || status === 408 || status === 425 || status === 429 || status >= 500;
}

/** Consecutive transient poll failures tolerated before giving up. */
const MAX_POLL_ERRORS = 4;

async function pollUntilTerminal(taskId, auth, flags, outDir, model) {
    const interval = Math.max(2, Number(flags.get('interval')?.[0]) || DEFAULT_POLL_INTERVAL);
    const timeout = Math.max(30, Number(flags.get('timeout')?.[0]) || DEFAULT_TASK_TIMEOUT);
    const startedAt = Date.now();
    let pollErrors = 0;
    // eslint-disable-next-line no-constant-condition
    while (true) {
        let result;
        try {
            result = await request({ path: `/api/v1/tasks/${encodeURIComponent(taskId)}`, auth });
        } catch (err) {
            if (err?.httpStatus === 404) {
                fail(new Error(`[task] ${taskId} not found (expired or wrong id). Tasks may be cleaned up after their retention window.`));
            }
            pollErrors += 1;
            if (!isTransientPollError(err) || pollErrors >= MAX_POLL_ERRORS) throw err;
            const wait = Math.min(interval * pollErrors, 30);
            log(`  [${nowStamp()}] poll failed ${pollErrors}/${MAX_POLL_ERRORS}: ${err.message}`);
            log(`  [${nowStamp()}] transient — retrying in ${wait}s (the task keeps running server-side; polling is idempotent)`);
            await new Promise((r) => setTimeout(r, wait * 1000));
            continue;
        }
        pollErrors = 0;
        const status = result?.status;
        if (status === 'succeeded') {
            const cost = result?.cost;
            try {
                await saveAllOutputs(result?.outputs, outDir, model || taskId);
            } catch (err) {
                if (cost !== undefined) log(`cost: ${cost} credits (task succeeded, download failed)`);
                throw err;
            }
            if (cost !== undefined) log(`cost: ${cost} credits`);
            return;
        }
        if (status === 'failed') {
            fail(new Error(`[task] ${taskId} failed: ${result?.error || 'unknown error'}`));
        }
        const elapsed = Math.round((Date.now() - startedAt) / 1000);
        log(`  [${nowStamp()}] status=${status || 'running'} elapsed=${elapsed}s`);
        if (elapsed >= timeout) {
            die(2, `[task] timed out after ${timeout}s (task is still running server-side).\nResume later with:\n  node oxwai.mjs poll --task-id ${taskId} -o ${outDir}`);
        }
        await new Promise((r) => setTimeout(r, interval * 1000));
    }
}

async function cmdTask(flags) {
    const auth = flags.has('dry-run') ? (process.env.OXWAI_MEDIA_API_KEY || '').trim() || null : requireApiKey();
    const model = flags.get('m')?.[0];
    if (!model) die(2, 'task requires -m <model> (run `models` to list ids)');
    const params = buildParams(flags);
    const outDir = flags.get('o')?.[0] || flags.get('out')?.[0] || DEFAULT_OUT_DIR;
    const noWait = (flags.get('no-wait')?.[0] || '') === 'true';
    const maxCredits = maxCreditsOption(flags);
    const entry = await preflight('task', model, params, auth, {
        maxPromptChars: promptLimitOption(flags),
    });
    if (flags.has('dry-run')) {
        printDryRun('task', entry, params, maxCredits);
        return;
    }
    log(`> submitting task model=${model}${maxCredits !== undefined ? ` max_credits=${maxCredits}` : ''} ...`);
    const { taskId, requestId } = await submitTask(model, params, auth, maxCredits);
    if (requestId) log(`request_id: ${requestId} (consumption record id — matches the billing/consumption page)`);
    if (noWait) {
        log(`task_id: ${taskId}`);
        log(`resume with:\n  node oxwai.mjs poll --task-id ${taskId} -o ${outDir}`);
        return;
    }
    log(`task_id: ${taskId} (polling every few seconds, video can take minutes)`);
    await pollUntilTerminal(taskId, auth, flags, outDir, model);
}

async function cmdPoll(flags) {
    const auth = requireApiKey();
    const taskId = flags.get('task-id')?.[0] || null;
    if (!taskId) die(2, 'poll requires --task-id <id>');
    const outDir = flags.get('o')?.[0] || flags.get('out')?.[0] || DEFAULT_OUT_DIR;
    await pollUntilTerminal(taskId, auth, flags, outDir, taskId);
}

/** Local extension → mime for the apply upload (server also sniffs magic bytes). */
const EXT_MIME = {
    png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', webp: 'image/webp',
    gif: 'image/gif', bmp: 'image/bmp',
    mp4: 'video/mp4', mov: 'video/quicktime', webm: 'video/webm', mkv: 'video/x-matroska',
    mp3: 'audio/mpeg', wav: 'audio/wav', m4a: 'audio/mp4', aac: 'audio/aac',
    ogg: 'audio/ogg', flac: 'audio/flac',
};

/** Content sniffing for an extension-less upload: magic bytes → mime + extension.
 *  The sniffed extension is appended to the multipart filename only — the local
 *  file is never renamed or converted. */
function sniffMimeExt(head) {
    const ascii = (start, end) => head.subarray(start, end).toString('latin1');
    if (head.length >= 8 && head[0] === 0x89 && ascii(1, 4) === 'PNG') return { mime: 'image/png', ext: 'png' };
    if (head.length >= 3 && head[0] === 0xFF && head[1] === 0xD8 && head[2] === 0xFF) return { mime: 'image/jpeg', ext: 'jpg' };
    if (head.length >= 6 && ascii(0, 3) === 'GIF') return { mime: 'image/gif', ext: 'gif' };
    if (head.length >= 12 && ascii(0, 4) === 'RIFF' && ascii(8, 12) === 'WEBP') return { mime: 'image/webp', ext: 'webp' };
    if (head.length >= 2 && ascii(0, 2) === 'BM') return { mime: 'image/bmp', ext: 'bmp' };
    if (head.length >= 12 && ascii(4, 8) === 'ftyp') {
        const brand = ascii(8, 12);
        if (brand.startsWith('qt')) return { mime: 'video/quicktime', ext: 'mov' };
        if (brand.startsWith('M4A') || brand.startsWith('M4B')) return { mime: 'audio/mp4', ext: 'm4a' };
        return { mime: 'video/mp4', ext: 'mp4' };
    }
    if (head.length >= 4 && head[0] === 0x1A && head[1] === 0x45 && head[2] === 0xDF && head[3] === 0xA3) return { mime: 'video/webm', ext: 'webm' };
    if (head.length >= 4 && ascii(0, 4) === 'OggS') return { mime: 'audio/ogg', ext: 'ogg' };
    if (head.length >= 4 && ascii(0, 4) === 'fLaC') return { mime: 'audio/flac', ext: 'flac' };
    if (head.length >= 12 && ascii(0, 4) === 'RIFF' && ascii(8, 12) === 'WAVE') return { mime: 'audio/wav', ext: 'wav' };
    if (head.length >= 3 && ascii(0, 3) === 'ID3') return { mime: 'audio/mpeg', ext: 'mp3' };
    if (head.length >= 2 && head[0] === 0xFF && (head[1] & 0xE0) === 0xE0) return { mime: 'audio/mpeg', ext: 'mp3' };
    return null;
}

async function cmdApply(flags, positional) {
    const auth = requireApiKey();
    const fileArg = flags.get('f')?.[0] || flags.get('file')?.[0] || positional[0];
    if (!fileArg) die(2, 'apply requires a local file path: apply <file> (or -f <file>)');
    const filePath = path.resolve(fileArg);
    let stat;
    try {
        stat = fs.statSync(filePath);
    } catch {
        die(2, `[config] no such file: ${filePath}`);
    }
    if (!stat.isFile()) die(2, `[config] not a file: ${filePath}`);
    const ext = (/\.([a-zA-Z0-9]{1,5})$/.exec(path.basename(filePath))?.[1] || '').toLowerCase();
    let mime = EXT_MIME[ext] || null;
    let uploadName = path.basename(filePath);
    if (!mime && !ext) {
        // Extension-less upload: sniff the content and append the sniffed
        // extension to the multipart filename (the local file is untouched).
        const fd = fs.openSync(filePath, 'r');
        try {
            const head = Buffer.alloc(16);
            const read = fs.readSync(fd, head, 0, 16, 0);
            const sniffed = sniffMimeExt(head.subarray(0, read));
            if (sniffed) {
                mime = sniffed.mime;
                uploadName = `${uploadName}.${sniffed.ext}`;
            }
        } finally {
            fs.closeSync(fd);
        }
    }
    if (!mime) {
        die(2, `[config] cannot determine the media type of ${path.basename(filePath)} — image / video / audio files only. ${ext ? 'The extension .' + ext + ' is not in the accepted set (png jpg jpeg webp gif bmp mp4 mov webm mkv mp3 wav m4a aac ogg flac).' : 'The file name has no extension and its content was not recognized as a media file.'}`);
    }
    // Native FormData → undici sends a real multipart/form-data body; the server
    // expects the single file field named "file". Transit upload: the same content
    // lands on the same md5-addressed key (server-side dedupe), so retries are idempotent.
    // The URL lifetime is fixed server-side (15 minutes) — no client knob.
    const form = new FormData();
    form.append('file', new Blob([fs.readFileSync(filePath)], { type: mime }), uploadName);
    let res;
    try {
        res = await fetch(`${API_BASE}/api/v1/file/apply`, {
            method: 'POST',
            headers: { Authorization: `Bearer ${auth}`, 'User-Agent': USER_AGENT, Accept: 'application/json' },
            body: form,
        });
    } catch (err) {
        throw new Error(`[network] Cannot reach ${API_BASE}/api/v1/file/apply: ${String(err)}`);
    }
    const text = await res.text();
    let json = null;
    try {
        json = text ? JSON.parse(text) : null;
    } catch {
        json = null;
    }
    if (!res.ok) {
        const errMsg = json?.err || json?.error?.message || json?.message || text.slice(0, 300) || '(empty response body)';
        const error = new Error(`[HTTP ${res.status}] ${json?.code ?? res.status}: ${errMsg}`);
        // @ts-ignore — attach status for hint mapping
        error.httpStatus = res.status;
        throw error;
    }
    if (!json?.file_url) {
        throw new Error(`[api] file/apply returned no file_url: ${JSON.stringify(json).slice(0, 300)}`);
    }
    if (flags.has('json')) {
        log(JSON.stringify(json, null, 2));
        return;
    }
    log(`url: ${json.file_url}`);
    const minutes = Math.round(Number(json.expires_in) / 60);
    log(`expires_in: ${json.expires_in}s (${minutes >= 60 ? `${Math.round(minutes / 60)}h` : `${minutes} min`}) — submit the generation within this window; re-apply if it lapses`);
    log(`size: ${json.file_size} bytes · mime: ${json.file_mime}`);
}



/* ---------------- main ---------------- */

async function main() {
    const { command, flags, positional } = parseArgv(process.argv.slice(2));
    if (!command || command === '--help' || command === '-h' || flags.has('help')) {
        log(USAGE);
        return;
    }
    try {
        if (command === 'models') await cmdModels(flags);
        else if (command === 'estimate') await cmdEstimate(flags);
        else if (command === 'apply') await cmdApply(flags, positional);
        else if (command === 'gen') await cmdGen(flags);
        else if (command === 'task') await cmdTask(flags);
        else if (command === 'poll') await cmdPoll(flags);
        else die(2, `Unknown command "${command}".\n\n${USAGE}`);
    } catch (err) {
        fail(err);
    }
}

main();
