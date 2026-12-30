"""Deterministic tests enforcing Google Colab execution receipts."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_validator() -> ModuleType:
    module_path = REPO_ROOT / "scripts" / "verify_colab_proof.py"
    spec = importlib.util.spec_from_file_location("verify_colab_proof", module_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


VALIDATOR = _load_validator()


def _write_script(root: Path, rel: str, body: str) -> str:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    digest: str = VALIDATOR.compute_sha256(path)
    return digest


def _write_receipt(root: Path, name: str, payload: dict[str, object]) -> None:
    receipt_dir = root / "data" / "colab_runs"
    receipt_dir.mkdir(parents=True, exist_ok=True)
    (receipt_dir / name).write_text(json.dumps(payload, indent=2), encoding="utf-8")


def test_repo_colab_proofs_are_valid() -> None:
    """Fail pytest if any repo compute script lacks a valid current Colab receipt."""
    errors: list[str] = VALIDATOR.validate_repo_colab_proofs(REPO_ROOT)
    assert errors == [], "Colab proof gate failed:\n" + "\n".join(errors)


def test_validator_accepts_valid_colab_cli_and_mcp_receipts(tmp_path: Path) -> None:
    """Accept valid colab-cli and colab-mcp receipts matching current script SHA-256."""
    sha_cli = _write_script(tmp_path, "scripts/fetch_data.py", "print('ok')\n")
    sha_mcp = _write_script(tmp_path, "scripts/explore.py", "print('mcp')\n")

    _write_receipt(
        tmp_path,
        "20261225T100000Z-fetch_data.json",
        {
            "schema_version": 1,
            "runner": "colab-cli",
            "command": "colab run scripts/fetch_data.py",
            "runtime": "colab-cpu",
            "script_path": "scripts/fetch_data.py",
            "script_sha256": sha_cli,
            "timestamp_utc": "20261225T100000Z",
            "exit_code": 0,
            "active_assignments_after": 0,
        },
    )
    _write_receipt(
        tmp_path,
        "20261225T100500Z-explore.json",
        {
            "schema_version": 1,
            "runner": "colab-mcp",
            "command": "colab-mcp execute_code scripts/explore.py",
            "runtime": "colab-cpu",
            "script_path": "scripts/explore.py",
            "script_sha256": sha_mcp,
            "timestamp_utc": "20261225T100500Z",
            "exit_code": 0,
            "active_assignments_after": 0,
        },
    )
    assert VALIDATOR.validate_repo_colab_proofs(tmp_path) == []


def test_validator_rejects_missing_local_tampered_and_uncleaned_runs(tmp_path: Path) -> None:
    """Fail closed on missing receipts, local runner, SHA mismatch, nonzero exit, or leaks."""
    _write_script(tmp_path, "scripts/untracked_job.py", "x = 1\n")
    missing_errors: list[str] = VALIDATOR.validate_repo_colab_proofs(tmp_path)
    assert any("missing valid Colab execution receipt" in err for err in missing_errors)

    sha_bad = _write_script(tmp_path, "scripts/bad_job.py", "x = 2\n")
    _write_receipt(
        tmp_path,
        "bad.json",
        {
            "schema_version": 1,
            "runner": "local-python",
            "command": "python3 scripts/bad_job.py",
            "runtime": "laptop",
            "script_path": "scripts/bad_job.py",
            "script_sha256": sha_bad,
            "timestamp_utc": "20261225T101000Z",
            "exit_code": 1,
            "active_assignments_after": 0,
        },
    )
    bad_errors: list[str] = VALIDATOR.validate_repo_colab_proofs(tmp_path)
    assert any("invalid runner" in err for err in bad_errors)
    assert any("exit_code" in err for err in bad_errors)

    sha_leaked = _write_script(tmp_path, "scripts/leaked_job.py", "y = 1\n")
    _write_receipt(
        tmp_path,
        "leaked.json",
        {
            "schema_version": 1,
            "runner": "colab-cli",
            "command": "colab run scripts/leaked_job.py",
            "runtime": "colab-cpu",
            "script_path": "scripts/leaked_job.py",
            "script_sha256": sha_leaked,
            "timestamp_utc": "20261225T101200Z",
            "exit_code": 0,
            "active_assignments_after": 1,
        },
    )
    leaked_errors: list[str] = VALIDATOR.validate_repo_colab_proofs(tmp_path)
    assert any("active_assignments_after" in err for err in leaked_errors)

    sha_stale = _write_script(tmp_path, "scripts/stale_job.py", "v = 1\n")
    _write_receipt(
        tmp_path,
        "stale.json",
        {
            "schema_version": 1,
            "runner": "colab-cli",
            "command": "colab run scripts/stale_job.py",
            "runtime": "colab-cpu",
            "script_path": "scripts/stale_job.py",
            "script_sha256": sha_stale,
            "timestamp_utc": "20261225T101500Z",
            "exit_code": 0,
            "active_assignments_after": 0,
        },
    )
    _write_script(tmp_path, "scripts/stale_job.py", "v = 2\n")
    stale_errors: list[str] = VALIDATOR.validate_repo_colab_proofs(tmp_path)
    assert any("SHA-256 mismatch" in err for err in stale_errors)
