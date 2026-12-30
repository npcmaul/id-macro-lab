"""Deterministic validator for Google Colab execution receipts.

Enforces that compute scripts under `scripts/*.py` (excluding this checker)
have at least one valid, passing Colab execution receipt in `data/colab_runs/`
matching the current file SHA-256, with zero lingering active assignments.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ALLOWED_RUNNERS = frozenset({"colab-cli", "colab-mcp"})
EXEMPT_SCRIPTS = frozenset({"scripts/verify_colab_proof.py"})
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def compute_sha256(file_path: Path) -> str:
    """Return lowercase hex SHA-256 digest of a file."""
    return hashlib.sha256(file_path.read_bytes()).hexdigest()


def _validate_receipt_schema(data: Any, label: str) -> list[str]:
    """Validate receipt structure, runner rules, exit code, and cleanup."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return [f"{label}: receipt JSON root must be an object"]

    if data.get("schema_version") != 1:
        errors.append(f"{label}: schema_version must be 1")

    runner = data.get("runner")
    if not isinstance(runner, str) or runner not in ALLOWED_RUNNERS:
        errors.append(
            f"{label}: invalid runner {runner!r}; must be one of {sorted(ALLOWED_RUNNERS)}"
        )

    command = data.get("command")
    if not isinstance(command, str) or not command.strip():
        errors.append(f"{label}: command must be a non-empty string")
    elif runner == "colab-cli" and not command.startswith(("colab run ", "colab exec ")):
        errors.append(f"{label}: colab-cli command must start with 'colab run ' or 'colab exec '")
    elif runner == "colab-mcp" and "colab-mcp" not in command:
        errors.append(f"{label}: colab-mcp command must reference 'colab-mcp'")

    runtime = data.get("runtime")
    if not isinstance(runtime, str) or not runtime.strip():
        errors.append(f"{label}: runtime must be a non-empty string")

    script_path = data.get("script_path")
    if not isinstance(script_path, str) or not script_path.strip():
        errors.append(f"{label}: script_path must be a non-empty string")

    script_sha = data.get("script_sha256")
    if not isinstance(script_sha, str) or not SHA256_RE.match(script_sha):
        errors.append(f"{label}: script_sha256 must be a 64-char lowercase hex SHA-256 digest")

    timestamp_utc = data.get("timestamp_utc")
    if not isinstance(timestamp_utc, str) or not timestamp_utc.strip():
        errors.append(f"{label}: timestamp_utc must be a non-empty string")

    exit_code = data.get("exit_code")
    if isinstance(exit_code, bool) or not isinstance(exit_code, int) or exit_code != 0:
        errors.append(f"{label}: exit_code must be integer 0 (got {exit_code!r})")

    active_after = data.get("active_assignments_after")
    if runner == "colab-cli" and (
        isinstance(active_after, bool) or not isinstance(active_after, int) or active_after != 0
    ):
        errors.append(
            f"{label}: active_assignments_after must be integer 0 for colab-cli "
            f"(got {active_after!r})"
        )

    return errors


def validate_repo_colab_proofs(repo_root: Path) -> list[str]:
    """Validate all receipts and ensure every compute script has a matching receipt."""
    errors: list[str] = []
    receipts_dir = repo_root / "data" / "colab_runs"
    valid_by_script: dict[str, set[str]] = {}

    receipt_files = sorted(receipts_dir.glob("*.json")) if receipts_dir.is_dir() else []
    for receipt_file in receipt_files:
        rel_label = str(receipt_file.relative_to(repo_root))
        try:
            raw: Any = json.loads(receipt_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{rel_label}: unreadable JSON ({exc})")
            continue

        schema_errors = _validate_receipt_schema(raw, rel_label)
        if schema_errors:
            errors.extend(schema_errors)
            continue

        script_rel = str(raw["script_path"])
        recorded_sha = str(raw["script_sha256"])
        script_abs = repo_root / script_rel
        if not script_abs.is_file():
            errors.append(f"{rel_label}: referenced script missing on disk: {script_rel}")
            continue

        actual_sha = compute_sha256(script_abs)
        if recorded_sha != actual_sha:
            errors.append(
                f"{rel_label}: SHA-256 mismatch for {script_rel} "
                f"(receipt={recorded_sha[:12]}, disk={actual_sha[:12]})"
            )
            continue

        valid_by_script.setdefault(script_rel, set()).add(recorded_sha)

    scripts_dir = repo_root / "scripts"
    if scripts_dir.is_dir():
        for script_file in sorted(scripts_dir.rglob("*.py")):
            script_rel = script_file.relative_to(repo_root).as_posix()
            if script_rel in EXEMPT_SCRIPTS:
                continue
            expected_sha = compute_sha256(script_file)
            if expected_sha not in valid_by_script.get(script_rel, set()):
                errors.append(
                    f"{script_rel}: missing valid Colab execution receipt for current SHA-256 "
                    f"({expected_sha[:12]}). Run: bash scripts/run_on_colab.sh {script_rel}"
                )

    return errors


def main() -> int:
    """CLI entry point returning 0 on PASS and 2 on FAIL."""
    repo_root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd().resolve()
    errors = validate_repo_colab_proofs(repo_root)
    if errors:
        print("COLAB PROOF GATE: FAIL", file=sys.stderr)
        for err in errors:
            print(f"- {err}", file=sys.stderr)
        return 2
    print("COLAB PROOF GATE: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
