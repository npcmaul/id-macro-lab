#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: bash scripts/run_on_colab.sh [OPTIONS] <script.py> [script-args...]

Runs a Python script on Google Colab via `colab run`, enforces the ToS circuit
breaker (no blind retries on HTTP 503 / outcome: 5), verifies active assignment
cleanup via `colab usage`, and writes a SHA-256 execution receipt under
data/colab_runs/ for deterministic pytest verification.

Options:
  --gpu <type>   Pass GPU type to `colab run` (for example T4 or L4). Default: CPU.
  --runtime <s>  Explicit runtime label recorded in the receipt.
  -h, --help     Show this help message and exit.
EOF
}

GPU_TYPE=""
RUNTIME_LABEL=""
SCRIPT_ARG=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help)
      usage
      exit 0
      ;;
    --gpu)
      if [[ $# -lt 2 ]]; then
        echo "Error: --gpu requires a value (for example T4 or L4)." >&2
        exit 1
      fi
      GPU_TYPE="$2"
      shift 2
      ;;
    --runtime)
      if [[ $# -lt 2 ]]; then
        echo "Error: --runtime requires a value." >&2
        exit 1
      fi
      RUNTIME_LABEL="$2"
      shift 2
      ;;
    --)
      shift
      break
      ;;
    -*)
      echo "Error: unknown option '$1'. Run with --help for usage." >&2
      exit 1
      ;;
    *)
      SCRIPT_ARG="$1"
      shift
      break
      ;;
  esac
done

if [[ -z "$SCRIPT_ARG" ]]; then
  echo "Error: missing <script.py>. Usage: bash scripts/run_on_colab.sh <script.py> [args...]" >&2
  exit 1
fi

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ "$SCRIPT_ARG" = /* ]]; then
  SCRIPT_ABS="$SCRIPT_ARG"
else
  SCRIPT_ABS="$REPO_ROOT/$SCRIPT_ARG"
fi

if [[ ! -f "$SCRIPT_ABS" ]]; then
  echo "Error: script not found: $SCRIPT_ARG" >&2
  exit 1
fi

if ! command -v colab >/dev/null 2>&1; then
  echo "Error: 'colab' CLI not found on PATH. Install google-colab-cli first." >&2
  exit 1
fi

SCRIPT_REL="$(python3 -c 'import os,sys; print(os.path.relpath(sys.argv[1], sys.argv[2]))' "$SCRIPT_ABS" "$REPO_ROOT")"
SCRIPT_SHA="$(sha256sum "$SCRIPT_ABS" | awk '{print $1}')"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SAFE_STEM="$(basename "$SCRIPT_ABS" .py | tr -c 'A-Za-z0-9_-' '_')"
RECEIPT_DIR="$REPO_ROOT/data/colab_runs"
mkdir -p "$RECEIPT_DIR"
RECEIPT_PATH="$RECEIPT_DIR/${STAMP}-${SAFE_STEM}.json"

TMP_LOG="$(mktemp)"
trap 'rm -f "$TMP_LOG"' EXIT

COLAB_CMD=(colab run)
if [[ -n "$GPU_TYPE" ]]; then
  COLAB_CMD+=(--gpu "$GPU_TYPE")
  RUNTIME_LABEL="${RUNTIME_LABEL:-colab-gpu-${GPU_TYPE}}"
else
  RUNTIME_LABEL="${RUNTIME_LABEL:-colab-cpu}"
fi
COLAB_CMD+=("$SCRIPT_REL" "$@")

DISPLAY_CMD=()
REDACT_NEXT=0
for arg in "${COLAB_CMD[@]}"; do
  if [[ "$REDACT_NEXT" -eq 1 ]]; then
    DISPLAY_CMD+=("<redacted-hex:${#arg}-chars>")
    REDACT_NEXT=0
  elif [[ "$arg" == "--payload-hex" ]]; then
    DISPLAY_CMD+=("$arg")
    REDACT_NEXT=1
  elif [[ "$arg" == --payload-hex=* ]]; then
    _val="${arg#--payload-hex=}"
    DISPLAY_CMD+=("--payload-hex=<redacted-hex:${#_val}-chars>")
  else
    DISPLAY_CMD+=("$arg")
  fi
done

echo "[colab-proof] Executing: ${DISPLAY_CMD[*]}"
set +e
(cd "$REPO_ROOT" && "${COLAB_CMD[@]}") > >(tee "$TMP_LOG") 2> >(tee -a "$TMP_LOG" >&2)
RUN_EXIT=$?
set -e

if grep -qE 'HTTP 503|outcome["'"'"']?[[:space:]]*:[[:space:]]*5\b|capacity limit' "$TMP_LOG"; then
  echo "[colab-proof] CIRCUIT BREAKER: allocation error detected (HTTP 503 / outcome: 5). Stopping immediately with zero retries." >&2
fi

USAGE_OUT="$(colab usage 2>&1 || true)"
ACTIVE_COUNT="$(python3 - "$USAGE_OUT" <<'PY'
import re, sys
m = re.search(r"Active assignments:\s*(\d+)", sys.argv[1])
print(m.group(1) if m else "-1")
PY
)"

python3 - "$RECEIPT_PATH" "$SCRIPT_REL" "$SCRIPT_SHA" "$RUNTIME_LABEL" "$STAMP" "$RUN_EXIT" "$ACTIVE_COUNT" "$TMP_LOG" "${DISPLAY_CMD[*]}" <<'PY'
import json
import pathlib
import sys

receipt_path = pathlib.Path(sys.argv[1])
script_rel = sys.argv[2]
script_sha = sys.argv[3]
runtime_label = sys.argv[4]
timestamp_utc = sys.argv[5]
exit_code = int(sys.argv[6])
active_assignments = int(sys.argv[7])
log_path = pathlib.Path(sys.argv[8])
cmd_str = sys.argv[9]

lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
tail = "\n".join(lines[-20:])

payload = {
    "schema_version": 1,
    "runner": "colab-cli",
    "command": cmd_str,
    "runtime": runtime_label,
    "script_path": script_rel,
    "script_sha256": script_sha,
    "timestamp_utc": timestamp_utc,
    "exit_code": exit_code,
    "active_assignments_after": active_assignments,
    "log_tail": tail,
}
receipt_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
print(f"[colab-proof] Wrote receipt: {receipt_path.name}")
PY

if [[ "$RUN_EXIT" -ne 0 ]]; then
  echo "[colab-proof] FAIL: Colab execution exited with code $RUN_EXIT." >&2
  exit "$RUN_EXIT"
fi

if [[ "$ACTIVE_COUNT" != "0" ]]; then
  echo "[colab-proof] FAIL: Active assignments after run = $ACTIVE_COUNT (expected 0). Run 'colab stop --all' and check 'colab usage'." >&2
  exit 2
fi

echo "[colab-proof] PASS: $SCRIPT_REL executed on $RUNTIME_LABEL with 0 active assignments remaining."
