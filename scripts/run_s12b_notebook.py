"""S1.2b/S1.3b/S1.4b Colab CPU notebook executor, payload packer, and log unpacker.

Executes notebooks/id_macrofinancial_regimes.ipynb top-to-bottom on Google
Colab CPU with flushed per-cell progress prints, validates sequential execution
counts and zero error outputs, and emits the executed .ipynb via base64 blocks.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import importlib
import json
import os
import re
import subprocess
import tempfile
import time
import zlib
from collections.abc import Sequence
from pathlib import Path
from typing import Any

NB_REL = "notebooks/id_macrofinancial_regimes.ipynb"
RAW_NEEDED = (
    "data/raw/data_core_1991_2025.csv",
    "data/raw/index_1_0_parameters.json",
    "data/raw/index_1_0_baseline.csv",
    "data/raw/bis_credit_to_gdp_1976_2025.csv",
    "data/raw/bis_credit_nominal_1976_2025.csv",
    "data/raw/global_factors_1991_2025.csv",
    "data/raw/s13_benchmarks_1991_2025.csv",
    "data/raw/s13_cpi_history_1980_2025.csv",
    "data/raw/s13_inflation_forecasts_1991_2025.csv",
    "data/raw/s13_fetch_meta.json",
    "data/raw/policy_episodes_v1.csv",
    "data/raw/s14_imf_srd_idn.csv",
    "data/raw/s14_cobham_idn.csv",
    "data/raw/s14_b03_legal_fetch.json",
    "data/raw/s14_fetch_meta.json",
)
SCRIPTS_NEEDED = (
    "scripts/run_canonical_core.py",
    "scripts/fetch_s12_inputs.py",
    "scripts/run_s12_b11_b08.py",
    "scripts/fetch_s13_inputs.py",
    "scripts/run_s13_b06_a29.py",
    "scripts/fetch_s14_inputs.py",
    "scripts/run_s14_b01_b03.py",
    "scripts/verify_colab_proof.py",
)
SELF_SCRIPT = "scripts/run_s12b_notebook.py"
SHA256_RE = re.compile(r"OUT_SHA256_NOTEBOOK=([0-9a-f]{64})")


def _b64_encode(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _trim_receipt(raw_bytes: bytes) -> bytes:
    doc: dict[str, Any] = json.loads(raw_bytes.decode("utf-8"))
    cmd = str(doc.get("command", ""))
    if " --payload-hex " in cmd:
        doc["command"] = cmd.split(" --payload-hex ", 1)[0] + " --payload-hex <packed>"
    log_tail = str(doc.get("log_tail", ""))
    if log_tail:
        doc["log_tail"] = "\n".join(log_tail.splitlines()[-5:])
    return (json.dumps(doc, indent=2) + "\n").encode("utf-8")


def _strip_nb_outputs(raw_bytes: bytes) -> bytes:
    nb: dict[str, Any] = json.loads(raw_bytes.decode("utf-8"))
    for cell in nb.get("cells", []):
        if cell.get("cell_type") == "code":
            cell["outputs"] = []
            cell["execution_count"] = None
    return (json.dumps(nb, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def pack_payload_hex(root: Path) -> str:
    """Pack notebook, raw/processed data, helper scripts, and trimmed receipts."""
    rel_paths = [
        NB_REL,
        "data/MANIFEST.json",
        *RAW_NEEDED,
        *SCRIPTS_NEEDED,
        *sorted(
            p.relative_to(root).as_posix()
            for p in (root / "data" / "processed").iterdir()
            if p.is_file()
        ),
    ]
    bundle: dict[str, str] = {
        rel: _b64_encode(
            _strip_nb_outputs((root / rel).read_bytes())
            if rel == NB_REL
            else (root / rel).read_bytes()
        )
        for rel in rel_paths
    }
    receipts_dir = root / "data" / "colab_runs"
    if receipts_dir.is_dir():
        for rpath in sorted(receipts_dir.glob("*.json")):
            raw = rpath.read_bytes()
            doc: dict[str, Any] = json.loads(raw.decode("utf-8"))
            if doc.get("script_path") == SELF_SCRIPT:
                continue
            bundle[rpath.relative_to(root).as_posix()] = _b64_encode(_trim_receipt(raw))
    compressed = zlib.compress(json.dumps(bundle, sort_keys=True).encode("ascii"), level=9)
    return compressed.hex()


def _cell_text(value: Any) -> str:
    if isinstance(value, list):
        return "".join(str(item) for item in value)
    return str(value) if value is not None else ""


def validate_executed_notebook(raw_bytes: bytes) -> tuple[int, int]:
    """Assert nbformat 4.5, sequential execution counts, alternation, and zero errors."""
    nb: Any = json.loads(raw_bytes.decode("utf-8"))
    if not isinstance(nb, dict):
        raise ValueError("Notebook root must be a JSON object")
    if nb.get("nbformat") != 4 or nb.get("nbformat_minor") != 5:
        fmt = f"{nb.get('nbformat')}.{nb.get('nbformat_minor')}"
        raise ValueError(f"Expected nbformat 4.5, got {fmt}")
    cells = nb.get("cells")
    if not isinstance(cells, list) or not cells:
        raise ValueError("Notebook must contain a non-empty cells list")
    expected_count = 1
    prev_type = ""
    for idx, cell in enumerate(cells):
        ctype = str(cell.get("cell_type", ""))
        if ctype == "code" and prev_type == "code":
            raise ValueError(f"Two consecutive code cells detected at cell index {idx}")
        prev_type = ctype
        src_txt = _cell_text(cell.get("source", ""))
        if "\u2014" in src_txt or "\u2013" in src_txt:
            raise ValueError(f"Non-plain em/en dash found in source of cell {idx}")
        if ctype != "code":
            continue
        exec_count = cell.get("execution_count")
        if exec_count != expected_count:
            raise ValueError(
                f"Cell {idx} ({cell.get('id', '')}) expected execution_count "
                f"{expected_count}, got {exec_count!r}"
            )
        expected_count += 1
        outputs = cell.get("outputs")
        if not isinstance(outputs, list) or not outputs:
            raise ValueError(f"Code cell {idx} ({cell.get('id', '')}) has empty outputs")
        for out in outputs:
            otype = str(out.get("output_type", ""))
            if otype == "error":
                raise ValueError(
                    f"Error output in cell {idx} ({cell.get('id', '')}): "
                    f"{out.get('ename', '')}: {out.get('evalue', '')}"
                )
            for field in ("text",):
                txt = _cell_text(out.get(field, ""))
                if "\u2014" in txt or "\u2013" in txt:
                    raise ValueError(f"Non-plain em/en dash found in output of cell {idx}")
            data = out.get("data")
            if isinstance(data, dict):
                for mime in ("text/plain", "text/markdown"):
                    if mime in data:
                        txt = _cell_text(data[mime])
                        if "\u2014" in txt or "\u2013" in txt:
                            raise ValueError(
                                f"Non-plain em/en dash found in {mime} output of cell {idx}"
                            )
    return expected_count - 1, len(raw_bytes)


def _unpack_bundle_to_dir(payload_hex: str, workdir: Path) -> None:
    raw_json = zlib.decompress(bytes.fromhex(payload_hex.strip())).decode("ascii")
    bundle: dict[str, str] = json.loads(raw_json)
    for rel, b64_val in bundle.items():
        if not rel or rel.startswith("/") or ".." in Path(rel).parts:
            raise ValueError(f"Unsafe path in payload bundle: {rel}")
        target = workdir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(base64.b64decode(b64_val.encode("ascii"), validate=True))


def execute_notebook_in_dir(workdir: Path) -> bytes:
    """Execute the notebook top-to-bottom via nbclient (or nbconvert fallback)."""
    os.environ.setdefault("MPLBACKEND", "Agg")
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    nb_path = workdir / NB_REL
    try:
        nbformat_mod: Any = importlib.import_module("nbformat")
        nbclient_mod: Any = importlib.import_module("nbclient")
    except ModuleNotFoundError:
        cmd = [
            "jupyter",
            "nbconvert",
            "--to",
            "notebook",
            "--execute",
            "--inplace",
            "--ExecutePreprocessor.timeout=180",
            str(nb_path),
        ]
        proc = subprocess.Popen(cmd, cwd=str(workdir))
        started = time.monotonic()
        while proc.poll() is None:
            elapsed = int(time.monotonic() - started)
            print(f"NBCONVERT_RUNNING elapsed={elapsed}s", flush=True)
            time.sleep(5)
        if proc.returncode != 0:
            raise RuntimeError(f"nbconvert exited with code {proc.returncode}") from None
    else:
        nb = nbformat_mod.read(str(nb_path), as_version=4)
        client = nbclient_mod.NotebookClient(
            nb,
            timeout=180,
            kernel_name="python3",
            resources={"metadata": {"path": str(workdir)}},
        )
        total = len(nb.cells)
        with client.setup_kernel():
            for idx, cell in enumerate(nb.cells):
                if cell.get("cell_type") == "code":
                    print(f"EXEC CELL {idx + 1}/{total} id={cell.get('id', '')}", flush=True)
                    client.execute_cell(cell, idx)
        nbformat_mod.write(nb, str(nb_path))
    parsed: Any = json.loads(nb_path.read_text(encoding="utf-8"))
    out_bytes = (json.dumps(parsed, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
    n_code, n_bytes = validate_executed_notebook(out_bytes)
    print(f"VALIDATED code_cells={n_code} bytes={n_bytes}", flush=True)
    return out_bytes


def emit_notebook_b64(nb_bytes: bytes) -> None:
    """Stream executed notebook bytes as chunked base64 with SHA-256 checksum."""
    digest = hashlib.sha256(nb_bytes).hexdigest()
    b64 = _b64_encode(nb_bytes)
    print(f"===BEGIN_FILE:{NB_REL}===", flush=True)
    for pos in range(0, len(b64), 100):
        flush_now = ((pos // 100) + 1) % 160 == 0
        print(b64[pos : pos + 100], flush=flush_now)
    print(f"===END_FILE:{NB_REL}===", flush=True)
    print(f"OUT_SHA256_NOTEBOOK={digest}", flush=True)
    print(f"NOTEBOOK_BYTES={len(nb_bytes)}", flush=True)
    print("ZERO_CELL_ERRORS=true", flush=True)


def unpack_log(log_path: Path, root: Path) -> str:
    """Extract, SHA-verify, validate, and save the executed notebook from a Colab log."""
    text = log_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    pairs: list[tuple[str, str]] = re.findall(
        r"===BEGIN_FILE:(\S+)===\n(.*?)===END_FILE:\1===",
        text,
        re.S,
    )
    if len(pairs) != 1:
        raise ValueError(f"Expected exactly 1 BEGIN_FILE block, found {len(pairs)}")
    rel_path, body = pairs[0]
    if rel_path != NB_REL or rel_path.startswith("/") or ".." in Path(rel_path).parts:
        raise ValueError(f"Refusing to unpack unexpected path: {rel_path}")
    match = SHA256_RE.search(text)
    if match is None:
        raise ValueError("Missing OUT_SHA256_NOTEBOOK line in log")
    expected_sha = match.group(1)
    cleaned = "".join(body.split())
    nb_bytes = base64.b64decode(cleaned.encode("ascii"), validate=True)
    actual_sha = hashlib.sha256(nb_bytes).hexdigest()
    if actual_sha != expected_sha:
        raise ValueError(f"Notebook SHA-256 mismatch: expected={expected_sha} actual={actual_sha}")
    validate_executed_notebook(nb_bytes)
    target = root / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(nb_bytes)
    print(f"UNPACKED {rel_path} bytes={len(nb_bytes)} sha256={actual_sha}", flush=True)
    return actual_sha


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for packing, Colab execution, and local log unpacking."""
    parser = argparse.ArgumentParser(description="S1.2b Colab notebook runner")
    parser.add_argument("--pack-payload-hex", action="store_true")
    parser.add_argument("--payload-hex", action="append", default=[])
    parser.add_argument("--unpack-log", type=Path, default=None)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    if args.pack_payload_hex:
        print(pack_payload_hex(args.root), flush=True)
        return 0
    if args.unpack_log is not None:
        unpack_log(args.unpack_log, args.root)
        return 0
    if args.payload_hex:
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp) / "repo"
            _unpack_bundle_to_dir("".join(args.payload_hex), workdir)
            nb_bytes = execute_notebook_in_dir(workdir)
        emit_notebook_b64(nb_bytes)
        return 0
    parser.error("choose --pack-payload-hex, --payload-hex, or --unpack-log")


if __name__ == "__main__":
    raise SystemExit(main())
