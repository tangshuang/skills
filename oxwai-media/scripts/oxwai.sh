#!/bin/sh
# Oxwai Media CLI — POSIX sh + curl fallback runner (zero dependencies beyond curl).
#
# Same commands/flags as oxwai.mjs / oxwai.py, degraded where pure sh cannot do better:
#   - no -p flag; pass the full params object via --params-json '<json>'
#   - JSON fields extracted with grep (fine for well-formed responses, fragile on exotic values)
#   - models prints an id list by default; --json prints the raw catalog body
#
# Env:
#   OXWAI_MEDIA_API_KEY     required for gen/task/poll (ak_...)
#   OXWAI_MEDIA_API_BASE    defaults to https://www.oxwai.com

set -u

API_BASE="${OXWAI_MEDIA_API_BASE:-https://www.oxwai.com}"
API_BASE="${API_BASE%/}"
KEY="${OXWAI_MEDIA_API_KEY:-}"
UA='oxwai-media-skill/1.0'
# Per-user outputs dir (~/.oxwai-media/ also holds preferences.json), not the CWD
OUT_DIR="${HOME:-$PWD}/.oxwai-media/outputs"
INTERVAL=5
TIMEOUT=1800
MODEL=''
PARAMS_JSON=''
TASK_ID=''
NO_WAIT=0
JSON_FLAG=0
CMD=''

NL='
'

usage() {
    cat <<'EOF'
Usage:
  sh scripts/oxwai.sh models [--json]
  sh scripts/oxwai.sh apply -f <file>
  sh scripts/oxwai.sh gen -m <model> --params-json '<json>' [-o <dir>]
  sh scripts/oxwai.sh task -m <model> --params-json '<json>' [-o <dir>] [--no-wait] [--interval <sec>] [--timeout <sec>]
  sh scripts/oxwai.sh poll --task-id <id> [-o <dir>] [--interval <sec>] [--timeout <sec>]

Notes (sh fallback runner):
  - params are passed as one JSON object via --params-json (no -p flag here)
  - requires curl; base64 is needed only for data-URL outputs
  - apply transit-uploads a local file (image / video / audio) and prints a
    short-lived public URL (fixed 15 minutes — server-enforced) — use it as a
    reference-material param value in gen/task

Env:
  OXWAI_MEDIA_API_KEY      API key (ak_...) — required for apply/gen/task/poll
  OXWAI_MEDIA_API_BASE     defaults to https://www.oxwai.com
EOF
    exit 0
}

die() { printf '%s\n' "$1" >&2; exit "${2:-1}"; }

require_key() {
    [ -n "$KEY" ] || die "[config] OXWAI_MEDIA_API_KEY is not set.
Get one from the Oxwai console (it starts with ak_), then:
  echo 'export OXWAI_MEDIA_API_KEY=ak_xxx' >> ~/.zshenv && source ~/.zshenv
(Windows: this sh runner needs Git Bash or WSL. Persist the key machine-wide with
  setx OXWAI_MEDIA_API_KEY ak_xxx
 from cmd/PowerShell and restart the terminal, or export it in your ~/.bashrc.)" 2
}

hint_for() { # hint_for <http_code>
    case "$1" in
        401) echo 'Hint: OXWAI_MEDIA_API_KEY missing or invalid (must start with ak_).' ;;
        402) echo 'Hint: insufficient credits — top up the account, then retry.' ;;
        403) echo 'Hint: access denied — the account level cannot use this model/api, or the key lacks permission.' ;;
        404) echo 'Hint: not found — check the model id (run `models`) or the task id.' ;;
        406) echo 'Hint: unknown model — run `models` and use an exact id from the catalog.' ;;
        429) echo 'Hint: rate limited — wait a moment and retry.' ;;
        5*) echo 'Hint: server-side error — safe to retry after a short wait.' ;;
        *) echo '' ;;
    esac
}

# api <method> <path> [json_body] — sets BODY and HTTP_CODE; dies on network error.
# SOFT_API=1 (poll loop): transient failures (network error, 400/408/425/429/5xx)
# return nonzero without dying so the caller can retry — polling is idempotent;
# 404 and other codes still die.
api() {
    _method="$1"; _path="$2"; _body="${3:-}"
    if [ -n "$_body" ]; then
        if ! _resp=$(curl -sS -w "$NL%{http_code}" -X "$_method" \
            -A "$UA" -H 'Accept: application/json' -H 'Content-Type: application/json' \
            -H "Authorization: Bearer $KEY" -d "$_body" "$API_BASE$_path"); then
            [ "${SOFT_API:-0}" = 1 ] && { HTTP_CODE=0; BODY=''; return 2; }
            die "[network] request failed"
        fi
    else
        if ! _resp=$(curl -sS -w "$NL%{http_code}" -X "$_method" \
            -A "$UA" -H 'Accept: application/json' \
            -H "Authorization: Bearer $KEY" "$API_BASE$_path"); then
            [ "${SOFT_API:-0}" = 1 ] && { HTTP_CODE=0; BODY=''; return 2; }
            die "[network] request failed"
        fi
    fi
    HTTP_CODE="${_resp##*"$NL"}"
    BODY="${_resp%"$NL"*}"
    case "$HTTP_CODE" in
        2*) return 0 ;;
        400|408|425|429|5*)
            [ "${SOFT_API:-0}" = 1 ] && return 1
            ;;
    esac
    _err=$(printf '%s' "$BODY" | grep -o '"err":"[^"]*"' | head -1 | cut -d'"' -f4)
    _hint=$(hint_for "$HTTP_CODE")
    die "[HTTP $HTTP_CODE] ${_err:-$(printf '%s' "$BODY" | head -c 300)}${_hint:+
$_hint}" 1
}

json_str() { printf '%s' "$1" | grep -o "\"$2\":\"[^\"]*\"" | head -1 | cut -d'"' -f4; }
json_num() { printf '%s' "$1" | grep -o "\"$2\":[0-9.]*" | head -1 | cut -d':' -f2; }

ext_for_dataurl() { # ext_for_dataurl <src>
    case "$1" in
        data:image/png*) echo png ;;
        data:image/jpeg*) echo jpg ;;
        data:image/webp*) echo webp ;;
        data:image/gif*) echo gif ;;
        data:video/mp4*) echo mp4 ;;
        data:video/webm*) echo webm ;;
        data:audio/mpeg*|data:audio/mp3*) echo mp3 ;;
        data:audio/wav*|data:audio/x-wav*) echo wav ;;
        data:audio/mp4*|data:audio/x-m4a*) echo m4a ;;
        data:audio/flac*) echo flac ;;
        *) echo bin ;;
    esac
}

ext_for_url() { # ext_for_url <src>
    _p="${1%%\?*}"
    _e="${_p##*.}"
    case "$_e" in
        png|jpg|jpeg|webp|gif|mp4|webm|mov|mp3|wav|m4a|flac|aac|ogg) echo "$_e" ;;
        *) echo bin ;;
    esac
}

# base64 decode flavor: GNU/BSD differ (-d vs -D)
if printf 'aGk=' | base64 -d >/dev/null 2>&1; then B64D='base64 -d'; else B64D='base64 -D'; fi

save_outputs() { # save_outputs <terminal_body> — download every "source"
    _tag=$(printf '%s' "$MODEL" | sed 's/[^a-zA-Z0-9._-]/-/g')
    [ -n "$_tag" ] || _tag='output'
    mkdir -p "$OUT_DIR"
    _stamp=$(date +%s)
    _i=0
    _found=0
    for _src in $(printf '%s' "$1" | grep -o '"source":"[^"]*"' | cut -d'"' -f4); do
        _found=$((_found + 1))
        _i=$((_i + 1))
        case "$_src" in
            data:*';'base64,*)
                _b64="${_src#*;base64,}"
                _ext=$(ext_for_dataurl "$_src")
                _file="$OUT_DIR/${_tag}-${_stamp}-${_i}.${_ext}"
                printf '%s' "$_b64" | $B64D > "$_file" || die "[output] cannot decode data URL output #${_i}"
                printf '  saved: %s\n' "$(cd "$OUT_DIR" && pwd)/$(basename "$_file")"
                ;;
            data:*)
                die "[output] non-base64 data URL output #${_i} is not supported by the sh runner — use the node/python runner" 1
                ;;
            *)
                _ext=$(ext_for_url "$_src")
                _file="$OUT_DIR/${_tag}-${_stamp}-${_i}.${_ext}"
                curl -fsSL -A "$UA" -o "$_file" "$_src" || die "[output] failed to download output #${_i}"
                printf '  saved: %s\n' "$(cd "$OUT_DIR" && pwd)/$(basename "$_file")"
                ;;
        esac
    done
    [ "$_found" -gt 0 ] || printf 'warning: generation succeeded but returned no outputs\n'
}

cmd_apply() {
    require_key
    _file="${FILE:-}"
    [ -n "$_file" ] || die "apply requires -f <file> (local image / video / audio file)" 2
    [ -f "$_file" ] || die "[config] no such file: $_file" 2
    # 无后缀：按内容嗅探（file 命令）补后缀——只补在 multipart 的 filename 上，
    # 本地文件不改名、不转换；有后缀按扩展名表取 mime；都不是媒体则报错。
    _base="${_file##*/}"
    _ext="${_base##*.}"
    [ "$_ext" = "$_base" ] && _ext=''
    _mime=''
    _upload_name="$_base"
    if [ -z "$_ext" ]; then
        _sniff=''
        if command -v file >/dev/null 2>&1; then
            _sniff=$(file -b --mime-type "$_file" 2>/dev/null) || _sniff=''
        fi
        case "$_sniff" in
            image/png) _mime='image/png'; _ext='png' ;;
            image/jpeg) _mime='image/jpeg'; _ext='jpg' ;;
            image/webp) _mime='image/webp'; _ext='webp' ;;
            image/gif) _mime='image/gif'; _ext='gif' ;;
            image/bmp) _mime='image/bmp'; _ext='bmp' ;;
            video/mp4) _mime='video/mp4'; _ext='mp4' ;;
            video/quicktime) _mime='video/quicktime'; _ext='mov' ;;
            video/webm) _mime='video/webm'; _ext='webm' ;;
            audio/mpeg) _mime='audio/mpeg'; _ext='mp3' ;;
            audio/wav|audio/x-wav) _mime='audio/wav'; _ext='wav' ;;
            audio/mp4|audio/x-m4a) _mime='audio/mp4'; _ext='m4a' ;;
            audio/aac) _mime='audio/aac'; _ext='aac' ;;
            audio/ogg) _mime='audio/ogg'; _ext='ogg' ;;
            audio/flac) _mime='audio/flac'; _ext='flac' ;;
        esac
        [ -n "$_mime" ] && _upload_name="${_base}.${_ext}"
    fi
    if [ -z "$_mime" ]; then
    case "$_ext" in
        png) _mime='image/png' ;;
        jpg|jpeg) _mime='image/jpeg' ;;
        webp) _mime='image/webp' ;;
        gif) _mime='image/gif' ;;
        bmp) _mime='image/bmp' ;;
        mp4) _mime='video/mp4' ;;
        mov) _mime='video/quicktime' ;;
        webm) _mime='video/webm' ;;
        mkv) _mime='video/x-matroska' ;;
        mp3) _mime='audio/mpeg' ;;
        wav) _mime='audio/wav' ;;
        m4a) _mime='audio/mp4' ;;
        aac) _mime='audio/aac' ;;
        ogg) _mime='audio/ogg' ;;
        flac) _mime='audio/flac' ;;
        *) _mime='' ;;
    esac
    fi
    [ -n "$_mime" ] || die "[config] cannot determine the media type of ${_base} — image / video / audio files only" 2
    _path='/api/v1/file/apply'
    # curl -F sends a real multipart/form-data body; the server expects one
    # field named "file". Transit upload: same content → same md5 key (idempotent).
    # The URL lifetime is fixed server-side (15 minutes) — no client knob.
    if ! _resp=$(curl -sS -w "$NL%{http_code}" -A "$UA" \
        -H 'Accept: application/json' -H "Authorization: Bearer $KEY" \
        -F "file=@$_file;type=$_mime;filename=$_upload_name" "$API_BASE$_path"); then
        die "[network] request failed" 1
    fi
    HTTP_CODE="${_resp##*"$NL"}"
    BODY="${_resp%"$NL"*}"
    case "$HTTP_CODE" in
        2*) ;;
        *) _err=$(printf '%s' "$BODY" | grep -o '"err":"[^"]*"' | head -1 | cut -d'"' -f4)
           _hint=$(hint_for "$HTTP_CODE")
           die "[HTTP $HTTP_CODE] ${_err:-$(printf '%s' "$BODY" | head -c 300)}${_hint:+
$_hint}" 1 ;;
    esac
    _url=$(json_str "$BODY" file_url)
    _expires=$(json_num "$BODY" expires_in)
    [ -n "$_url" ] || die "[api] file/apply returned no file_url: $(printf '%s' "$BODY" | head -c 300)" 1
    printf 'url: %s\n' "$_url"
    printf 'expires_in: %ss — submit the generation within this window; re-apply if it lapses\n' "${_expires:-?}"
    printf 'raw: %s\n' "$BODY"
}

cmd_models() {
    _body=''
    if [ -n "$KEY" ]; then
        api GET '/api/v1/models?type=media'
        # OpenAI-list shape = the server predates ?type=media — fall back to the public catalog
        if printf '%s' "$BODY" | grep -q '"object":"list"'; then
            printf 'note: this server does not support ?type=media yet (returned the OpenAI chat list); using the public catalog\n' >&2
        else
            _body="$BODY"
        fi
    fi
    if [ -z "$_body" ]; then
        _body=$(curl -sS -A "$UA" "$API_BASE/api/store/models") || die "[network] request failed"
    fi
    if [ "$JSON_FLAG" -eq 1 ]; then
        printf '%s\n' "$_body"
        return 0
    fi
    # id list summary (grep-level; envelope presence is irrelevant to the pattern)
    printf '%s\n' "$_body" | grep -o '"id":"[^"]*"' | cut -d'"' -f4
    printf '\n(run with --json for the full catalog: per-model params contract, modes, limits, cost)\n'
}

cmd_gen() {
    [ -n "$MODEL" ] || die 'gen requires -m <model> (run `models` to list ids)' 2
    require_key
    printf '> generating (sync) model=%s ...\n' "$MODEL"
    api POST /api/v1/generations "{\"model\":\"$MODEL\",\"params\":${PARAMS_JSON:-{}}}"
    _rid=$(json_str "$BODY" request_id)
    [ -n "$_rid" ] && printf 'request_id: %s (consumption record id — matches the billing/consumption page)\n' "$_rid"
    save_outputs "$BODY"
    _cost=$(json_num "$BODY" cost)
    [ -n "$_cost" ] && printf 'cost: %s credits\n' "$_cost"
    return 0
}

cmd_task() {
    [ -n "$MODEL" ] || die 'task requires -m <model> (run `models` to list ids)' 2
    require_key
    printf '> submitting task model=%s ...\n' "$MODEL"
    api POST /api/v1/tasks "{\"model\":\"$MODEL\",\"params\":${PARAMS_JSON:-{}}}"
    TASK_ID=$(json_str "$BODY" task_id)
    [ -n "$TASK_ID" ] || die "[api] task submit returned no task_id: $(printf '%s' "$BODY" | head -c 300)"
    _rid=$(json_str "$BODY" request_id)
    [ -n "$_rid" ] && printf 'request_id: %s (consumption record id — matches the billing/consumption page)\n' "$_rid"
    if [ "$NO_WAIT" -eq 1 ]; then
        printf 'task_id: %s\nresume with:\n  sh scripts/oxwai.sh poll --task-id %s -o %s\n' "$TASK_ID" "$TASK_ID" "$OUT_DIR"
        return 0
    fi
    printf 'task_id: %s (polling every %ss, video can take minutes)\n' "$TASK_ID" "$INTERVAL"
    poll_loop
}

cmd_poll() {
    [ -n "$TASK_ID" ] || die 'poll requires --task-id <id>' 2
    require_key
    poll_loop
}

POLL_MAX_ERRORS=4 # consecutive transient poll failures tolerated

poll_loop() {
    _start=$(date +%s)
    _fails=0
    while :; do
        SOFT_API=1
        api GET "/api/v1/tasks/$TASK_ID"
        _rc=$?
        SOFT_API=0
        if [ "$_rc" -ne 0 ]; then
            _fails=$((_fails + 1))
            if [ "$_fails" -ge "$POLL_MAX_ERRORS" ]; then
                if [ "$HTTP_CODE" = 0 ]; then
                    die "[network] poll failed $_fails times in a row for task $TASK_ID" 1
                fi
                _err=$(printf '%s' "$BODY" | grep -o '"err":"[^"]*"' | head -1 | cut -d'"' -f4)
                _hint=$(hint_for "$HTTP_CODE")
                die "[HTTP $HTTP_CODE] poll failed $_fails times in a row: ${_err:-$(printf '%s' "$BODY" | head -c 300)}${_hint:+
$_hint}" 1
            fi
            _wait=$((INTERVAL * _fails))
            [ "$_wait" -gt 30 ] && _wait=30
            printf '  poll failed %s/%s (HTTP %s) — transient, retrying in %ss (polling is idempotent)\n' \
                "$_fails" "$POLL_MAX_ERRORS" "${HTTP_CODE:-network}" "$_wait"
            sleep "$_wait"
            continue
        fi
        _fails=0
        _status=$(json_str "$BODY" status)
        if [ "$_status" = 'succeeded' ]; then
            save_outputs "$BODY"
            _cost=$(json_num "$BODY" cost)
            [ -n "$_cost" ] && printf 'cost: %s credits\n' "$_cost"
            return 0
        fi
        if [ "$_status" = 'failed' ]; then
            die "[task] $TASK_ID failed: $(json_str "$BODY" error)"
        fi
        _now=$(date +%s)
        _elapsed=$((_now - _start))
        printf '  status=%s elapsed=%ss\n' "${_status:-running}" "$_elapsed"
        if [ "$_elapsed" -ge "$TIMEOUT" ]; then
            die "[task] timed out after ${TIMEOUT}s (task is still running server-side).
Resume later with:
  sh scripts/oxwai.sh poll --task-id $TASK_ID -o $OUT_DIR" 2
        fi
        sleep "$INTERVAL"
    done
}

# ---- parse ----

[ $# -eq 0 ] && usage
CMD="$1"
shift
while [ $# -gt 0 ]; do
    case "$1" in
        -m|--model) MODEL="${2-}"; shift 2 ;;
        -f|--file) FILE="${2-}"; shift 2 ;;
        --params-json) PARAMS_JSON="${2-}"; shift 2 ;;
        -o|--out) OUT_DIR="${2-}"; shift 2 ;;
        --task-id) TASK_ID="${2-}"; shift 2 ;;
        --interval) INTERVAL="${2-5}"; shift 2 ;;
        --timeout) TIMEOUT="${2-1800}"; shift 2 ;;
        --no-wait) NO_WAIT=1; shift ;;
        --json) JSON_FLAG=1; shift ;;
        -h|--help) usage ;;
        *) die "Unknown flag: $1 (the sh runner has no -p flag — use --params-json)" 2 ;;
    esac
done

command -v curl >/dev/null 2>&1 || die '[config] curl is required for the sh runner' 2

case "$CMD" in
    models) cmd_models ;;
    apply) cmd_apply ;;
    gen) cmd_gen ;;
    task) cmd_task ;;
    poll) cmd_poll ;;
    *) die "Unknown command \"$CMD\"" 2 ;;
esac
