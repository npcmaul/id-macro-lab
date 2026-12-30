"""Contract, hygiene, parity, and runner-security tests for the S1.2b Colab notebook."""

from __future__ import annotations

import base64
import csv
import hashlib
import importlib.util
import json
import re
import sys
import tempfile
from decimal import Decimal
from pathlib import Path
from types import ModuleType
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
NB_PATH = REPO_ROOT / "notebooks" / "id_macrofinancial_regimes.ipynb"
RUNNER_PATH = REPO_ROOT / "scripts" / "run_s12b_notebook.py"
CANON_PATH = REPO_ROOT / "data" / "processed" / "canonical_summary.json"
S12_PATH = REPO_ROOT / "data" / "processed" / "s12_b11_b08_summary.json"
S13_PATH = REPO_ROOT / "data" / "processed" / "s13_summary.json"
S14_PATH = REPO_ROOT / "data" / "processed" / "s14_summary.json"
B01_CSV_PATH = REPO_ROOT / "data" / "processed" / "b01_policy_validation.csv"
B03_CSV_PATH = REPO_ROOT / "data" / "processed" / "b03_legal_text_verification.csv"
S14_B03_FETCH_PATH = REPO_ROOT / "data" / "raw" / "s14_b03_legal_fetch.json"
S14_META_PATH = REPO_ROOT / "data" / "raw" / "s14_fetch_meta.json"
B06_CSV_PATH = REPO_ROOT / "data" / "processed" / "b06_external_benchmarks.csv"
A29_CSV_PATH = REPO_ROOT / "data" / "processed" / "a29_exante_real_rate.csv"
B08_LEDGER_PATH = REPO_ROOT / "data" / "processed" / "b08_vintage_revision_ledger.csv"
RECOVERY_PATH = REPO_ROOT / "data" / "processed" / "recovery_matrix_b14_b05_b07.csv"
B11_CSV_PATH = REPO_ROOT / "data" / "processed" / "b11_global_variance_share.csv"
REBUILD_RAW_INPUTS = frozenset(
    (
        "IDNCPIALLMINMEI",
        "IMF_CPI_IDN_M",
        "IRSTCB01IDM156N",
        "IR3TIB01IDM156N",
        "CRDQIDAPABIS",
        "IDNGDPRQPSMEI",
        "CCUSMA02IDM618N",
        "CCRETT01IDM661N",
    )
)
ARCHIVE_AGEN = (
    REPO_ROOT
    / "research"
    / "paket-riset-archive"
    / "5-UNTUK-AGENT-AI"
    / "rancangan-riset"
    / "agen"
)

DESIGN_CONSTANTS = frozenset({"0.2", "0.20", "0.25", "0.30", "0.40", "0.90", "0.95", "5.0"})
DECIMAL_RE = re.compile(r"(?<![A-Za-z0-9_])[-+]?\d+\.\d+(?:[eE][-+]?\d+)?(?![A-Za-z0-9_])")
B08_FORBIDDEN_PHRASES = (
    "one year apart",
    "survive fresh vintages",
    "survive data revisions",
    "robust to revisions",
    "robust to vintages",
    "invariant to fresh data",
    "frozen (2025-12)",
)
B08_GUARD_MARKERS = (
    "do not ",
    "not claim",
    "not proof",
    "not a ",
    "not allowed",
    "not answered",
    "not real-time",
    "withdrawn",
    "prohibited",
    "never",
    "misuse",
)

REQUIRED_SUBCHAPTERS = (
    "0.1", "0.2", "0.3",
    "1.1", "1.2", "1.3", "1.4",
    "2.1", "2.2", "2.3", "2.4",
    "3.1", "3.2", "3.3", "3.4", "3.5", "3.6",
    "4.1", "4.2", "4.3", "4.4", "4.5", "4.6",
    "5.1", "5.2", "5.3", "5.4", "5.5",
    "6.1", "6.2", "6.3", "6.4", "6.5", "6.6",
    "7.1", "7.2", "7.3", "7.4", "7.5", "7.6", "7.7",
    "8.1", "8.2", "8.3", "8.4",
    "9.1", "9.2", "9.3", "9.4", "9.5", "9.6",
)

ANALYTICAL_SUBCHAPTERS = (
    "4.1", "4.2", "4.3", "4.4", "4.5", "4.6",
    "5.1", "5.2", "5.3", "5.4", "5.5",
    "6.1", "6.2", "6.3", "6.4", "6.5", "6.6",
    "7.1", "7.2", "7.3", "7.4", "7.5", "7.6", "7.7",
)

CROSSREF_DOIS = (
    "10.1038/s41562-020-0912-z",
    "10.1177/1745691616658637",
    "10.2307/3867379",
    "10.1257/000282803769206278",
    "10.1093/restud/rdaa019",
    "10.1257/aer.102.2.1029",
    "10.1162/rest_a_00706",
    "10.1162/003465302760556422",
    "10.1016/S0304-4076(01)00072-0",
    "10.1016/0304-4076(74)90034-7",
    "10.1016/0304-4076(86)90001-1",
    "10.2307/1913610",
    "10.1214/aos/1176347265",
    "10.18637/jss.v017.i01",
    "10.1371/journal.pcbi.1007007",
)

BANNED_PHRASES = (
    "trade-weighted",
    "statistically significant",
    "predicts the crisis",
    "first cross-domain dataset",
)

GUARD_MARKERS = (
    "never",
    "do not ",
    "not claim",
    "not proof",
    "not a ",
    "not allowed",
    "not answered",
    "not real-time",
    "misuse",
    "withdrawn",
    "prohibited",
    "rejected",
    "failed",
    "no p-value",
    "violates ",
)


def _load_nb() -> dict[str, Any]:
    raw: Any = json.loads(NB_PATH.read_text(encoding="utf-8"))
    assert isinstance(raw, dict)
    return raw


def _cell_text(val: Any) -> str:
    if isinstance(val, list):
        return "".join(str(x) for x in val)
    return str(val) if val is not None else ""


def _all_outputs_text(cell: dict[str, Any]) -> str:
    parts: list[str] = []
    for out in cell.get("outputs", []):
        if out.get("output_type") == "stream":
            parts.append(_cell_text(out.get("text", "")))
        data = out.get("data")
        if isinstance(data, dict):
            for mime in ("text/markdown", "text/plain"):
                if mime in data:
                    parts.append(_cell_text(data[mime]))
    return "\n".join(parts)


def _runtime_md_outputs(cells: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for cell in cells:
        for out in cell.get("outputs", []):
            data = out.get("data")
            if isinstance(data, dict) and "text/markdown" in data:
                parts.append(_cell_text(data["text/markdown"]))
    return "\n".join(parts)


def _load_runner() -> ModuleType:
    spec = importlib.util.spec_from_file_location("run_s12b_notebook", RUNNER_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["run_s12b_notebook"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_notebook_format_execution_and_alternation() -> None:
    """Verify nbformat 4.5, size <3 MB, saved sequential outputs, alternation, and bootstrap."""
    size_bytes = NB_PATH.stat().st_size
    assert size_bytes < 3_000_000, f"Notebook exceeds 3 MB budget: {size_bytes} bytes"
    nb = _load_nb()
    assert nb["nbformat"] == 4 and nb["nbformat_minor"] == 5
    cells: list[dict[str, Any]] = nb["cells"]
    assert len(cells) >= 70
    ids = [str(c.get("id", "")) for c in cells]
    assert all(ids) and len(ids) == len(set(ids)), "Cell IDs must be non-empty and unique"

    prev_type = ""
    expected_exec = 1
    for idx, cell in enumerate(cells):
        ctype = str(cell["cell_type"])
        assert not (ctype == "code" and prev_type == "code"), f"Consecutive code at {idx}"
        prev_type = ctype
        src = _cell_text(cell["source"])
        assert "drive.mount" not in src, f"Forbidden drive.mount in cell {idx}"
        if ctype != "code":
            continue
        assert cell.get("execution_count") == expected_exec, f"Bad execution_count at {idx}"
        expected_exec += 1
        outputs = cell.get("outputs")
        assert isinstance(outputs, list) and outputs, f"Empty outputs in code cell {idx}"
        for out in outputs:
            assert out.get("output_type") != "error", f"Error output in cell {idx}: {out}"

    bootstrap_src = _cell_text(next(c["source"] for c in cells if c["cell_type"] == "code"))
    assert "GH_TOKEN" in bootstrap_src
    assert "extraheader" in bootstrap_src
    assert "print(_token" not in bootstrap_src
    assert "userdata.get" in bootstrap_src


def test_chapters_and_subchapters_ordered() -> None:
    """All 10 chapters (0-9) and all 47 required subchapters must appear in exact order."""
    cells: list[dict[str, Any]] = _load_nb()["cells"]
    md_text = "\n".join(_cell_text(c["source"]) for c in cells if c["cell_type"] == "markdown")

    ch_pos: list[int] = []
    for ch in range(10):
        match = re.search(rf"^# Chapter {ch}:", md_text, re.M)
        assert match is not None, f"Missing Chapter {ch}"
        ch_pos.append(match.start())
    assert ch_pos == sorted(ch_pos), "Chapters are out of order"

    sub_pos: list[int] = []
    for sub in REQUIRED_SUBCHAPTERS:
        match = re.search(rf"^## {re.escape(sub)}\b", md_text, re.M)
        assert match is not None, f"Missing subchapter {sub}"
        sub_pos.append(match.start())
    assert sub_pos == sorted(sub_pos), "Subchapters are out of order"


def test_analytical_subchapters_have_six_parts() -> None:
    """Every analytical subchapter in Ch. 4-7 must follow the exact 6-part contract."""
    cells: list[dict[str, Any]] = _load_nb()["cells"]
    for sub in ANALYTICAL_SUBCHAPTERS:
        idx = next(
            i
            for i, c in enumerate(cells)
            if c["cell_type"] == "markdown"
            and re.search(rf"^## {re.escape(sub)}\b", _cell_text(c["source"]), re.M)
        )
        assert idx + 2 < len(cells), f"Subchapter {sub} truncated"
        pre = _cell_text(cells[idx]["source"])
        code_cell = cells[idx + 1]
        post = _cell_text(cells[idx + 2]["source"])
        assert code_cell["cell_type"] == "code", f"{sub}: Evidence must be a code cell"
        assert cells[idx + 2]["cell_type"] == "markdown", f"{sub}: Limit must be a markdown cell"

        positions = [
            pre.index("#### Question"),
            pre.index("#### Decision point"),
            pre.index("#### Method"),
            pre.index("#### Evidence"),
        ]
        assert positions == sorted(positions), f"{sub}: pre-code headings out of order"
        assert "| Option | Choice | Reason | Cost | Reversal evidence | Lock status |" in pre
        assert "$$" in pre, f"{sub}: missing display LaTeX equation"

        rt_md = _all_outputs_text(code_cell)
        assert "#### Reading" in rt_md, f"{sub}: missing runtime Reading section"
        assert post.lstrip().startswith("#### Limit"), f"{sub}: Limit cell missing heading"


def test_figures_f1_to_f9_and_tables_t1_to_t5() -> None:
    """Require F1-F9 PNG outputs, captions, alt text, no dual axes, and tables T1-T5."""
    cells: list[dict[str, Any]] = _load_nb()["cells"]
    all_src = "\n".join(_cell_text(c["source"]) for c in cells)
    all_md = "\n".join(_cell_text(c["source"]) for c in cells if c["cell_type"] == "markdown")
    rt_md = _runtime_md_outputs(cells)

    assert "twinx" not in all_src and "twiny" not in all_src, "Dual axes forbidden"
    assert "seaborn" not in all_src and "plotly" not in all_src, "Use matplotlib only"

    png_count = sum(
        1
        for cell in cells
        for out in cell.get("outputs", [])
        if isinstance(out.get("data"), dict) and "image/png" in out["data"]
    )
    assert png_count >= 9, f"Expected >= 9 PNG figures, found {png_count}"

    for num in range(1, 10):
        fid = f"F{num}"
        assert f"**Figure {fid}.**" in rt_md, f"Missing caption for {fid}"
        assert f"Alt text ({fid}):" in all_md, f"Missing markdown alt text for {fid}"

    for num in range(1, 6):
        tid = f"T{num}"
        assert (f"**Table {tid}.**" in rt_md) or (f"**Table {tid}.**" in all_md), (
            f"Missing Table {tid}"
        )


def test_runtime_numbers_match_processed_summaries() -> None:
    """Cross-check runtime markdown numbers against canonical and S1.2a summary JSONs."""
    cells: list[dict[str, Any]] = _load_nb()["cells"]
    rt_md = _runtime_md_outputs(cells)
    canon: dict[str, Any] = json.loads(CANON_PATH.read_text(encoding="utf-8"))
    s12: dict[str, Any] = json.loads(S12_PATH.read_text(encoding="utf-8"))

    bunga = s12["b11_headline"]["bunga"]
    b_r2 = float(bunga["r2_full"])
    b_p95 = float(bunga["chance_benchmark_full"]["r2_placebo_p95"])
    b_ar1 = float(bunga["chance_benchmark_full"]["ar1_dep"])
    b_ex = float(bunga["r2_ex_1997_99"])
    ll = s12["b11_headline"]["level__locked"]
    rh = ll["rolling_40q"]
    dc = canon["b05_summary"]["decomp_1997q2_1998q2"]
    b05 = canon["b05_summary"]
    net_w = float(canon["b07_summary"]["net_infl_coef_per_1pp"])

    expected_tokens = (
        f"{b_r2:.4f}",
        f"{b_p95:.4f}",
        f"{b_r2 - b_p95:+.4f}",
        f"{b_ar1:.4f}",
        f"{b_ex:.4f}",
        f"{float(ll['r2_full']):.4f}",
        f"{float(ll['r2_ex_1997_99']):.4f}",
        f"{float(rh['min_r2']):.4f}",
        f"{float(rh['max_r2']):.4f}",
        f"{float(rh['last_r2']):.4f}",
        f"{dc['lmdi_credit_pp']:+.4f}",
        f"{dc['lmdi_gdp_pp']:+.4f}",
        f"{100 * float(b05['basel_pre_shock_gt10_share']):.2f}%",
        f"{100 * float(b05['basel_non_pre_gt10_share']):.2f}%",
        f"{net_w:.6f}",
        f"{float(s12['shapley_max_residual']):.2e}",
        "84/84",
        f"{s12['b11_headline']['level__locked']['r2_by_spec']['us_growth']['r2_full']:.4f}",
        "PALLFNFINDEXQ YoY",
        "US GDPC1 YoY",
        "fixed-weight partner growth composite",
        "US producer prices, all commodities (pre-registered proxy)",
    )
    for tok in expected_tokens:
        assert tok in rt_md, f"Expected runtime token missing from markdown outputs: {tok!r}"

    # Verify Ch. 6.6 labels imf_commodity and us_growth dynamically from spec_factor_sources
    idx_66 = next(
        i
        for i, c in enumerate(cells)
        if c["cell_type"] == "markdown"
        and _cell_text(c["source"]).startswith("## 6.6 ")
    )
    out_66 = _all_outputs_text(cells[idx_66 + 1])
    sfs = s12["spec_factor_sources"]
    assert sfs["imf_commodity"]["global_comm_yoy"] in out_66
    assert sfs["us_growth"]["partner_gdp_yoy"] in out_66
    assert "PPIACO" in out_66


def test_disclosures_references_hygiene_and_banned_phrases() -> None:
    """Enforce S1.2a disclosures, 15 Crossref DOIs, zero leaks/2026 rows, and banned phrases."""
    cells: list[dict[str, Any]] = _load_nb()["cells"]
    all_md = "\n".join(_cell_text(c["source"]) for c in cells if c["cell_type"] == "markdown")
    rt_md = _runtime_md_outputs(cells)
    combined = all_md + "\n" + rt_md
    all_src = "\n".join(_cell_text(c["source"]) for c in cells)
    all_out = "\n".join(_all_outputs_text(c) for c in cells if c["cell_type"] == "code")

    for req in ("A15", "A25", "A28", "A29", "A13", "IMF_CPI_IDN_M", "1997Q2", "2000Q1"):
        assert req in combined, f"Missing required disclosure anchor: {req}"
    assert "XML header/format" in combined
    assert "not** real-time" in combined or "NOT real-time" in combined

    for doi in CROSSREF_DOIS:
        assert doi in all_md, f"Missing Crossref-verified DOI: {doi}"

    forbidden_home = "/" + "home/"
    forbidden_arsip = "kode-inti/" + "arsip"
    secret_re = re.compile(
        r"(" + "gh" + r"p_[A-Za-z0-9]{20,}|"
        + "github_" + r"pat_[A-Za-z0-9_]{20,}|"
        + "AK" + r"IA[0-9A-Z]{16})"
    )
    for blob in (all_src, all_out):
        assert forbidden_home not in blob, "Personal home path leak detected"
        assert forbidden_arsip not in blob, "Sealed archive reference detected"
        assert "\u2014" not in blob and "\u2013" not in blob, "Non-plain em/en dash detected"
        assert secret_re.search(blob) is None, "Raw secret token pattern detected"

    # Zero 2026 quarterly/monthly numeric observation rows in outputs
    scrubbed_out = (
        all_out.replace(">= 2026-01-01", "")
        .replace("`B09` sealed until `2026Q4` GDP", "")
        .replace("2026-12-25", "")
        .replace("2026-12-27", "")
        .replace("2026-12-29", "")
    )
    assert re.search(r"(?<![0-9])2026Q[1-4](?![0-9])", scrubbed_out) is None
    assert re.search(r"(?<![0-9])2026-(?:0[1-9]|1[0-2])-[0-9]{2}", scrubbed_out) is None
    lock_meta_ctx = (
        "pre-reg", "locked", "lock", "amendment a3", "amendment a4", "s1.3", "s1.4", "20261229"
    )
    for line in all_out.splitlines():
        if "2026" in line:
            line_no_b09 = line.replace("`B09` sealed until `2026Q4` GDP", "")
            assert re.search(r"(?<![0-9])2026Q[1-4](?![0-9])", line_no_b09) is None, (
                f"Unexpected 2026 quarter token in cell output: {line}"
            )
            line_no_allowed_dates = (
                line.replace(">= 2026-01-01", "")
                .replace("2026-12-25", "")
                .replace("2026-12-27", "")
                .replace("2026-12-29", "")
            )
            if "cutoff_exclusive" in line:
                line_no_allowed_dates = line_no_allowed_dates.replace("2026-01-01", "")
            date_re = r"(?<![0-9])2026-(?:0[1-9]|1[0-2])-[0-9]{2}"
            assert re.search(date_re, line_no_allowed_dates) is None, (
                f"Unexpected 2026 date token in cell output: {line}"
            )
            if "2026-12-29" in line:
                assert any(ctx in line.lower() for ctx in lock_meta_ctx), (
                    f"2026-12-29 outside lock/pre-reg/A3/A4 metadata context: {line}"
                )
            line_chk = line.replace("pre-2026", "").replace("EXCLUDED_2026", "")
            if "2026" not in line_chk:
                continue
            allowed = any(
                tag in line_chk
                for tag in (
                    "2026122",
                    "zero_2026_rows",
                    "2026 metadata",
                    "2026 numeric",
                    ">= 2026-01-01",
                    "2026Q4",
                    "Has 2026 meta",
                    "policy_episodes_v1.csv",
                    "literature_screening.csv",
                    "2026-12-25",
                    "2026-12-27",
                )
            ) or (
                "cutoff_exclusive" in line_chk and "2026-01-01" in line_chk
            ) or (
                "2026-12-29" in line_chk and any(ctx in line_chk.lower() for ctx in lock_meta_ctx)
            )
            assert allowed, f"Unexpected 2026 token in cell output: {line}"

    # Banned phrases allowed ONLY inside explicit misuse-guard / "do not claim" lines
    for phrase in BANNED_PHRASES:
        for line in combined.splitlines():
            low = line.lower()
            if phrase in low:
                assert any(marker in low for marker in GUARD_MARKERS), (
                    f"Unguarded banned phrase '{phrase}' in line: {line}"
                )


def test_notebook_runner_unpack_security() -> None:
    """Runner unpack_log must validate path, SHA-256, and executed-cell integrity."""
    runner = _load_runner()
    valid_nb = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {},
        "cells": [
            {"cell_type": "markdown", "id": "m1", "metadata": {}, "source": ["# Title\n"]},
            {
                "cell_type": "code",
                "id": "c1",
                "metadata": {},
                "execution_count": 1,
                "source": ["print('ok')\n"],
                "outputs": [{"output_type": "stream", "name": "stdout", "text": ["ok\n"]}],
            },
        ],
    }
    nb_bytes = (json.dumps(valid_nb, indent=1) + "\n").encode("utf-8")
    digest = hashlib.sha256(nb_bytes).hexdigest()
    b64 = base64.b64encode(nb_bytes).decode("ascii")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "repo"
        log_ok = Path(tmp) / "ok.log"
        log_ok.write_text(
            f"===BEGIN_FILE:{runner.NB_REL}===\n{b64}\n===END_FILE:{runner.NB_REL}===\n"
            f"OUT_SHA256_NOTEBOOK={digest}\n",
            encoding="utf-8",
        )
        got_sha = runner.unpack_log(log_ok, root)
        assert got_sha == digest
        assert (root / runner.NB_REL).read_bytes() == nb_bytes

        # Reject path traversal
        log_trav = Path(tmp) / "trav.log"
        log_trav.write_text(
            f"===BEGIN_FILE:../evil.ipynb===\n{b64}\n===END_FILE:../evil.ipynb===\n"
            f"OUT_SHA256_NOTEBOOK={digest}\n",
            encoding="utf-8",
        )
        try:
            runner.unpack_log(log_trav, root)
        except ValueError as exc:
            assert "unexpected path" in str(exc)
        else:
            raise AssertionError("Expected unpack_log to reject path traversal")

        # Reject SHA mismatch
        log_sha = Path(tmp) / "sha.log"
        bad_sha = "0" * 64
        log_sha.write_text(
            f"===BEGIN_FILE:{runner.NB_REL}===\n{b64}\n===END_FILE:{runner.NB_REL}===\n"
            f"OUT_SHA256_NOTEBOOK={bad_sha}\n",
            encoding="utf-8",
        )
        try:
            runner.unpack_log(log_sha, root)
        except ValueError as exc:
            assert "SHA-256 mismatch" in str(exc)
        else:
            raise AssertionError("Expected unpack_log to reject SHA mismatch")

        # Reject error output inside notebook
        bad_nb = json.loads(nb_bytes.decode("utf-8"))
        bad_nb["cells"][1]["outputs"] = [
            {"output_type": "error", "ename": "RuntimeError", "evalue": "boom", "traceback": []}
        ]
        bad_bytes = json.dumps(bad_nb).encode("utf-8")
        bad_b64 = base64.b64encode(bad_bytes).decode("ascii")
        bad_nb_sha = hashlib.sha256(bad_bytes).hexdigest()
        log_err = Path(tmp) / "err.log"
        log_err.write_text(
            f"===BEGIN_FILE:{runner.NB_REL}===\n{bad_b64}\n===END_FILE:{runner.NB_REL}===\n"
            f"OUT_SHA256_NOTEBOOK={bad_nb_sha}\n",
            encoding="utf-8",
        )
        try:
            runner.unpack_log(log_err, root)
        except ValueError as exc:
            assert "Error output" in str(exc)
        else:
            raise AssertionError("Expected unpack_log to reject error cell outputs")


def _subchapter_section(all_md: str, sub: str) -> str:
    match = re.search(rf"^## {re.escape(sub)}\b(.*?)(?=^## |\Z)", all_md, re.M | re.S)
    assert match is not None, f"Missing markdown section {sub}"
    return match.group(0)


def _subchapter_code_output(cells: list[dict[str, Any]], sub: str) -> str:
    idx = next(
        i
        for i, c in enumerate(cells)
        if c["cell_type"] == "markdown"
        and re.search(rf"^## {re.escape(sub)}\b", _cell_text(c["source"]), re.M)
    )
    assert idx + 1 < len(cells) and cells[idx + 1]["cell_type"] == "code", (
        f"Expected code cell right after {sub}"
    )
    return _all_outputs_text(cells[idx + 1])


def _load_archive_registry_decimals() -> dict[str, set[Decimal]]:
    """Parse temuan-audit.csv and klaim.csv line-by-line (handles unquoted comma decimals)."""
    registry: dict[str, set[Decimal]] = {}
    for fname in ("temuan-audit.csv", "klaim.csv"):
        text = (ARCHIVE_AGEN / fname).read_text(encoding="utf-8-sig")
        for raw_line in text.splitlines():
            id_match = re.match(r"^([AK]\d{2}),", raw_line)
            if id_match is None:
                continue
            rid = id_match.group(1)
            cleaned = raw_line.replace("Claude Opus 5.6", "")
            vals = {
                abs(Decimal(tok.replace(",", ".")))
                for tok in re.findall(r"[-+]?\d+[.,]\d+", cleaned)
            }
            registry.setdefault(rid, set()).update(vals)
    return registry


def test_markdown_static_decimals_are_constants_or_archive_cited() -> None:
    """Every decimal in markdown must be a design constant or match a cited A/K archive row."""
    registry = _load_archive_registry_decimals()
    cells: list[dict[str, Any]] = _load_nb()["cells"]
    offenders: list[str] = []

    for idx, cell in enumerate(cells):
        if cell["cell_type"] != "markdown":
            continue
        src = _cell_text(cell["source"])
        for lno, line in enumerate(src.splitlines(), 1):
            cl = re.sub(r"10\.\d{4,9}/\S+", "", line)
            cl = (
                cl.replace("Index 1.0", "")
                .replace("CC-BY 4.0", "")
                .replace("macro-data-fetch/1.0", "")
                .replace("Scorecard (0.3)", "")
            )
            cl = re.sub(r"\bA[12]\.\d+\b", "", cl)
            cl = re.sub(r"\bS\d+\.\d+[a-z]?\b", "", cl)
            cl = re.sub(r"^#+\s+\d+\.\d+\b", "", cl)
            cl = re.sub(
                r"\b(?:Ch\.|Chapter|Section|Sections)\s+`?\d+\.\d+(?:-\d+\.\d+)?`?", "", cl
            )
            if re.match(r"^\| \*\*(?:Thesis examiner|Journal referee|Policy practitioner)\*\*", cl):
                cl = re.sub(r"\b\d+\.\d+\b", "", cl)
            cited = re.findall(r"\b([AK]\d{2})\b", line)
            for tok in DECIMAL_RE.findall(cl):
                if tok.lstrip("+") in DESIGN_CONSTANTS:
                    continue
                val = abs(Decimal(tok))
                if not any(val in registry.get(cid, set()) for cid in cited):
                    offenders.append(f"cell {idx} L{lno}: {tok!r} (cited={cited}) | {line[:120]}")

    assert not offenders, "Uncited static markdown decimals:\n" + "\n".join(offenders)


def test_b08_rq4_amendment_a2_wording() -> None:
    """Enforce Amendment A2 same-release framing, download dates, ledger counts, and open RQ4."""
    cells: list[dict[str, Any]] = _load_nb()["cells"]
    all_md = "\n".join(_cell_text(c["source"]) for c in cells if c["cell_type"] == "markdown")
    rt_md = _runtime_md_outputs(cells)
    combined = all_md + "\n" + rt_md
    low_comb = combined.lower()

    assert "2026-12-25" in combined and "2026-12-27" in combined
    assert "not yet answered" in low_comb
    assert "2 new versions" in low_comb or "`2` new versions" in low_comb
    assert any(
        ("25" in ln and "6 months" in ln and "riset-lanjutan.csv" in ln)
        for ln in combined.splitlines()
    ), "Missing archive ~25% / 6 months credit revision context (riset-lanjutan.csv, B08)"

    out_71 = _subchapter_code_output(cells, "7.1")
    out_72 = _subchapter_code_output(cells, "7.2")
    out_73 = _subchapter_code_output(cells, "7.3")
    out_81 = _subchapter_code_output(cells, "8.1")

    assert "Frozen (downloaded 2026-12-25)" in out_73
    assert "Re-download v1 (2026-12-27)" in out_73
    assert "reproduced" in out_73.lower()
    assert "invariant" not in out_73.lower(), (
        "Ch. 7.3 output must say 'reproduced', not 'invariant'"
    )
    assert "not yet answered" in out_73.lower()
    assert "not yet answered" in out_81.lower()

    with B08_LEDGER_PATH.open(encoding="utf-8-sig", newline="") as handle:
        b08_raw = [r for r in csv.DictReader(handle) if r["kind"] == "raw_vintage"]
    n_id = str(sum(1 for r in b08_raw if r["sha_changed"] == "no"))
    n_chg = str(sum(1 for r in b08_raw if r["sha_changed"] == "yes"))
    n_na = str(sum(1 for r in b08_raw if r["sha_changed"] == "na"))
    expected_counts = (
        f"`{n_id}` byte-identical",
        f"`{n_chg}` changed",
        f"`{n_na}` `na`",
    )
    for label, txt in (("7.1", out_71), ("7.2", out_72), ("7.3", out_73)):
        for tok in expected_counts:
            assert tok in txt, f"Ch. {label} runtime output missing ledger count {tok!r}"

    sec_93 = _subchapter_section(all_md, "9.3")
    sec_94 = _subchapter_section(all_md, "9.4")
    assert "A2" in sec_93 and "post-result" in sec_93.lower()
    assert "A2" in sec_94 and "post-result" in sec_94.lower()
    assert "only a1" not in sec_94.lower()

    for phrase in B08_FORBIDDEN_PHRASES:
        for line in combined.splitlines():
            low = line.lower()
            if phrase in low:
                assert any(marker in low for marker in B08_GUARD_MARKERS), (
                    f"Unsupported B08 phrase '{phrase}' in line: {line}"
                )


def test_no_false_self_description() -> None:
    """Block false 'zero hand-typed numbers' claims and require the accurate contract wording."""
    cells: list[dict[str, Any]] = _load_nb()["cells"]
    all_md = "\n".join(_cell_text(c["source"]) for c in cells if c["cell_type"] == "markdown")
    combined = all_md + "\n" + _runtime_md_outputs(cells)
    low_comb = combined.lower()

    for banned in (
        "zero empirical decimals are hand-typed",
        "zero hand-typed prose numbers",
        "zero hand-typed numbers",
    ):
        assert banned not in low_comb, f"False self-description phrase present: {banned!r}"

    required = (
        "results are rendered from saved artifacts at run time; "
        "numbers quoted from earlier audits are cited by id."
    )
    assert required in all_md.lower(), "Missing accurate dynamic-rendering self-description"


def test_lock_status_and_minor_audit_fixes() -> None:
    """Verify MAJOR-3 lock disclosures plus MINOR-1, MINOR-6, and MINOR-9 fixes."""
    cells: list[dict[str, Any]] = _load_nb()["cells"]
    all_md = "\n".join(_cell_text(c["source"]) for c in cells if c["cell_type"] == "markdown")
    combined = all_md + "\n" + _runtime_md_outputs(cells)
    low_comb = combined.lower()

    assert "four pre-registered research questions" not in low_comb
    assert "pre-registered 9-version" not in low_comb

    sec_01 = _subchapter_section(all_md, "0.1")
    sec_12 = _subchapter_section(all_md, "1.2")
    sec_13 = _subchapter_section(all_md, "1.3")
    sec_41 = _subchapter_section(all_md, "4.1")
    sec_46 = _subchapter_section(all_md, "4.6")
    sec_93 = _subchapter_section(all_md, "9.3")

    for label, txt in (("0.1", sec_01), ("1.2", sec_12)):
        assert "2026-12-26" in txt and "after" in txt.lower(), f"Ch. {label} missing RQ lock date"
        assert "b11" in txt.lower() and "b08" in txt.lower()

    for label, txt in (("1.3", sec_13), ("4.6", sec_46), ("9.3", sec_93)):
        low = txt.lower()
        assert "2026-12-25t22:56:37z" in low, f"Ch. {label} missing B07 lock timestamp"
        assert "sensitivity analysis outside its main verdict" in low, (
            f"Ch. {label} missing B07 sensitivity-outside-verdict note"
        )
        assert "not a blind test" in low, f"Ch. {label} missing non-blind disclosure"

    for label, txt in (("4.1", sec_41), ("9.3", sec_93)):
        low = txt.lower()
        assert "pca" in low and "dropped after results were seen" in low and "a02" in low, (
            f"Ch. {label} missing A02 PCA post-result drop disclosure"
        )

    assert "climbing after 2020" not in low_comb, "MINOR-6 stale F8 wording still present"
    out_65 = _subchapter_code_output(cells, "6.5")
    assert "2017Q3" in out_65 and "2019Q4" in out_65, "Ch. 6.5 missing dynamic trough/rebound Qs"

    out_83 = _subchapter_code_output(cells, "8.3")
    for line in out_83.splitlines():
        if line.startswith("|"):
            for cell_txt in line.strip("|").split("|"):
                assert cell_txt.count('"') % 2 == 0, f"Unbalanced quote in Ch. 8.3 cell: {cell_txt}"


def _subchapter_cells(
    cells: list[dict[str, Any]], sub: str
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    idx = next(
        i
        for i, c in enumerate(cells)
        if c["cell_type"] == "markdown"
        and re.search(rf"^## {re.escape(sub)}\b", _cell_text(c["source"]), re.M)
    )
    assert idx + 2 < len(cells), f"Subchapter {sub} missing code or Limit cell"
    return cells[idx], cells[idx + 1], cells[idx + 2]


def test_b08_raw_file_audit_coverage_regression() -> None:
    """MAJOR-R2-1 & MINOR-R2-4: exact B08 non-overlapping coverage split and dynamic BIS diff."""
    cells: list[dict[str, Any]] = _load_nb()["cells"]
    all_md = "\n".join(_cell_text(c["source"]) for c in cells if c["cell_type"] == "markdown")
    combined = all_md + "\n" + _runtime_md_outputs(cells)
    low_comb = combined.lower()

    assert "17 raw files" not in low_comb, "MAJOR-R2-1 false '17 raw files' still present"
    assert "`17` raw files" not in low_comb, "MAJOR-R2-1 false '`17` raw files' still present"

    pre_71, _, _ = _subchapter_cells(cells, "7.1")
    pre_71_txt = _cell_text(pre_71["source"])
    assert "20 raw snapshots" not in pre_71_txt.lower(), "Cell 71 still says '20 raw snapshots'"
    assert "8 of the 20" in pre_71_txt and "whole-file sha-256 only" in pre_71_txt.lower()

    _, code_72, limit_72 = _subchapter_cells(cells, "7.2")
    code_72_src = _cell_text(code_72["source"])
    out_72 = _all_outputs_text(code_72)
    limit_72_txt = _cell_text(limit_72["source"])

    assert "max_abs_diff = 0.0" not in code_72_src, "BIS max_abs_diff must be computed dynamically"

    with B08_LEDGER_PATH.open(encoding="utf-8-sig", newline="") as handle:
        b08_rows = list(csv.DictReader(handle))
    b08_raw = [r for r in b08_rows if r["kind"] == "raw_vintage"]
    b08_rec = [r for r in b08_rows if r["kind"] == "reconstructed_indicator"]
    no_ov_raw = [r for r in b08_raw if int(r["n_overlap_obs"]) == 0]
    n_no_ov = len(no_ov_raw)
    n_no_ov_rebuild = sum(1 for r in no_ov_raw if r["series_id"] in REBUILD_RAW_INPUTS)
    n_no_ov_sha = sum(1 for r in no_ov_raw if r["series_id"] not in REBUILD_RAW_INPUTS)
    n_rebuild_total = sum(1 for r in b08_raw if r["series_id"] in REBUILD_RAW_INPUTS)

    assert f"`{n_no_ov}` of `{len(b08_raw)}` raw files have `n_overlap_obs = 0`" in out_72
    assert f"`{n_no_ov_rebuild}` feed the `{len(b08_rec)}` rebuilt core indicators" in out_72
    assert f"`{n_rebuild_total}` total inputs to `rebuild()`" in out_72
    assert f"remaining `{n_no_ov_sha}`" in out_72
    assert "whole-file sha-256 only" in out_72.lower()
    assert "whole-file sha-256 only" in limit_72_txt.lower()
    assert "`17`" not in limit_72_txt and "`6`" not in limit_72_txt


def test_kurs_cumulative_censoring_regression() -> None:
    """MAJOR-R2-2: kurs_cumulative censored in 3/4 shocks and recovered in 7Q after 2008Q3."""
    cells: list[dict[str, Any]] = _load_nb()["cells"]
    _, code_52, limit_52 = _subchapter_cells(cells, "5.2")
    out_52 = _all_outputs_text(code_52)
    limit_52_txt = _cell_text(limit_52["source"])

    assert "all four shocks" not in out_52.lower(), "MAJOR-R2-2 'all four shocks' in Cell 40"
    assert "all four shocks" not in limit_52_txt.lower(), "MAJOR-R2-2 'all four shocks' in Cell 41"

    with RECOVERY_PATH.open(encoding="utf-8-sig", newline="") as handle:
        kc_rows = [
            r
            for r in csv.DictReader(handle)
            if r["group"] == "b14_indicator"
            and r["baseline_q"] == "8"
            and r["series"] == "kurs_cumulative"
            and r["direction"] == "up"
        ]
    kc_cens = [r for r in kc_rows if r["status"] == "censored"]
    kc_rec = [r for r in kc_rows if r["status"] == "recovered"]
    assert len(kc_rows) == 4 and len(kc_cens) == 3 and len(kc_rec) == 1

    assert f"{len(kc_cens)}/{len(kc_rows)} shocks" in out_52
    for row in kc_cens:
        bound = int(float(row["min_dur_shock"]))
        assert f"{row['shock']} (>={bound}Q)" in out_52
    rec_row = kc_rec[0]
    rec_dur = int(float(rec_row["dur_from_shock"]))
    assert f"{rec_row['shock']} in {rec_dur}Q" in out_52
    assert "three of the four shocks" in limit_52_txt.lower()
    assert rec_row["shock"] in limit_52_txt


def test_minor_audit_regressions_and_markdown_cleanups() -> None:
    """Direct assertions for MINOR-2..5, MINOR-7, MINOR-8, and MINOR-R2-1/3/4."""
    cells: list[dict[str, Any]] = _load_nb()["cells"]
    all_md = "\n".join(_cell_text(c["source"]) for c in cells if c["cell_type"] == "markdown")

    # MINOR-2: 4.4 Limit ex-1997-99 correlation (not full-sample)
    _, _, limit_44 = _subchapter_cells(cells, "4.4")
    lim_44_low = _cell_text(limit_44["source"]).lower()
    assert "ex-1997-99 correlation" in lim_44_low
    assert "full-sample" not in lim_44_low

    # MINOR-3: 5.4 lists 6 substantive tests (K2, K3a, K3b, K4, K5, K6)
    pre_54, _, _ = _subchapter_cells(cells, "5.4")
    pre_54_txt = _cell_text(pre_54["source"])
    assert "6 substantive tests" in pre_54_txt
    assert "5 substantive tests" not in pre_54_txt
    for k_id in ("`K2`", "`K3a`", "`K3b`", "`K4`", "`K5`", "`K6`"):
        assert k_id in pre_54_txt

    # MINOR-4: 3.4 does not claim windows are nested
    sec_34 = _subchapter_section(all_md, "3.4").lower()
    assert "nested" not in sec_34
    assert "disjoint" in sec_34 and "overlaps" in sec_34

    # MINOR-5: 5.5 splits K4-K6 (recovery/censoring) from post-2003 rankings (K07/C8, B07/A31)
    _, code_55, limit_55 = _subchapter_cells(cells, "5.5")
    out_55 = _all_outputs_text(code_55)
    assert "k4-k6` cover recovery durations and censoring status only" in out_55.lower()
    assert "`K07`/`C8`" in out_55 and "`B07`/`A31`" in out_55

    # MINOR-7: F7 caption distinguishes level__locked vs bunga shares
    with B11_CSV_PATH.open(encoding="utf-8-sig", newline="") as handle:
        b11_prim = [r for r in csv.DictReader(handle) if r["spec"] == "primary"]
    pf = {r["series"]: r for r in b11_prim if r["sample"] == "full"}
    pe = {r["series"]: r for r in b11_prim if r["sample"] == "ex_1997_99"}
    out_63 = _subchapter_code_output(cells, "6.3")
    ll_vix = f"{float(pf['level__locked']['shapley_vix_level']):.3f}"
    ll_us_f = f"{float(pf['level__locked']['shapley_us_10y_rate']):.3f}"
    ll_us_e = f"{float(pe['level__locked']['shapley_us_10y_rate']):.3f}"
    bu_us_f = f"{float(pf['bunga']['shapley_us_10y_rate']):.3f}"
    bu_us_e = f"{float(pe['bunga']['shapley_us_10y_rate']):.3f}"
    assert f"VIX ({ll_vix}) and US 10Y ({ll_us_f})" in out_63
    assert f"US 10Y contributes {bu_us_f} in `bunga`" in out_63
    assert f"`level__locked` {ll_us_e}; `bunga` {bu_us_e}" in out_63

    # MINOR-8: 6.6 drops "modest"/"stays close" and prints exact ex_1997_99 ranges
    s12: dict[str, Any] = json.loads(S12_PATH.read_text(encoding="utf-8"))
    out_66 = _subchapter_code_output(cells, "6.6")
    assert "modest" not in out_66.lower()
    assert "stays close" not in out_66.lower()
    for ser in ("level__locked", "real__locked", "bunga"):
        rs = s12["b11_headline"][ser]["r2_by_spec"]
        vals = [float(rs[sp]["r2_ex_1997_99"]) for sp in ("primary", "imf_commodity", "us_growth")]
        assert f"`{ser}` ranges from `{min(vals):.4f}` to `{max(vals):.4f}`" in out_66

    # MINOR-R2-1, MINOR-R2-3, MINOR-R2-4: static markdown ratios, T4 UTC header, "within S1.2"
    pre_53, _, _ = _subchapter_cells(cells, "5.3")
    assert "5/9" not in _cell_text(pre_53["source"]), "MINOR-R2-1 static '5/9' in Cell 42"
    assert "9/9" not in _cell_text(limit_55["source"]), "MINOR-R2-1 static '9/9' in Cell 50"

    sec_93 = _subchapter_section(all_md, "9.3")
    sec_94 = _subchapter_section(all_md, "9.4")
    sec_95 = _subchapter_section(all_md, "9.5")
    assert "Lock date (UTC)" in sec_93 and "Lock date (UTC / WIB)" not in sec_93, (
        "MINOR-R2-3 T4 header must use 'Lock date (UTC)'"
    )
    assert "5/9" not in sec_93, "MINOR-R2-1 static '5/9' in T4 D4"
    assert "18 of 20" not in sec_94 and "`18` of `20`" not in sec_94, (
        "MINOR-R2-1 static '18 of 20' in 9.4"
    )
    assert "84/84" not in sec_95, "MINOR-R2-1 static '84/84' in 9.5"

    for sub in ("0.1", "1.2", "1.3", "9.3"):
        sec = _subchapter_section(all_md, sub).lower()
        assert "within `s1.2`, only the `b11` and `b08` rules" in sec, (
            f"Ch. {sub} missing 'within S1.2' pre-registration qualifier"
        )


def test_s13b_b06_a29_contract_and_parity() -> None:
    """Enforce S1.3b Ch. 7.4/7.5, F10-F11, T6-T7, s13 parity, K3a headline, A3, and bans."""
    cells: list[dict[str, Any]] = _load_nb()["cells"]
    all_md = "\n".join(_cell_text(c["source"]) for c in cells if c["cell_type"] == "markdown")
    rt_md = _runtime_md_outputs(cells)
    combined = all_md + "\n" + rt_md
    low_comb = combined.lower()

    # Figures F10-F11 and Tables T6-T7
    png_count = sum(
        1
        for cell in cells
        for out in cell.get("outputs", [])
        if isinstance(out.get("data"), dict) and "image/png" in out["data"]
    )
    assert png_count >= 11, f"Expected >= 11 PNG figures (F1-F11), found {png_count}"
    for fid in ("F10", "F11"):
        assert f"**Figure {fid}.**" in rt_md, f"Missing runtime caption for {fid}"
        assert f"Alt text ({fid}):" in all_md, f"Missing markdown alt text for {fid}"
    for tid in ("T6", "T7"):
        assert f"**Table {tid}.**" in rt_md, f"Missing runtime table {tid}"

    # Runtime token parity against data/processed/s13_summary.json & CSVs
    s13: dict[str, Any] = json.loads(S13_PATH.read_text(encoding="utf-8"))
    with B06_CSV_PATH.open(encoding="utf-8-sig", newline="") as handle:
        b06_rows = {r["benchmark"]: r for r in csv.DictReader(handle)}
    with A29_CSV_PATH.open(encoding="utf-8-sig", newline="") as handle:
        a29_rows = list(csv.DictReader(handle))

    fx = b06_rows["fx_rv"]
    out_74 = _subchapter_code_output(cells, "7.4")
    out_75 = _subchapter_code_output(cells, "7.5")
    out_81 = _subchapter_code_output(cells, "8.1")
    out_91 = _subchapter_code_output(cells, "9.1")
    out_92 = _subchapter_code_output(cells, "9.2")

    for tok in (
        s13["b06"]["label_verdict"],
        fx["r_full"],
        fx["r_ex_afc"],
        fx["r_lo_full"],
        fx["r_lo_ex_afc"],
        f"{float(fx['r_full']):.4f}",
        f"{float(fx['r_ex_afc']):.4f}",
        f"{float(fx['r_lo_full']):.4f}",
        f"{float(fx['r_lo_ex_afc']):.4f}",
        f"N={fx['n_full']}",
        f"N={fx['n_ex_afc']}",
        "ex 1997Q3-1999Q4",
        "monthly_fallback_fred",
        "CCUSMA02IDM618N",
        "monthly average",
        "bond_spread",
        "crisis_dummy",
        "BLOCKED",
    ):
        assert tok in out_74, f"Ch. 7.4 missing required B06 runtime token: {tok!r}"
    for b_key in ("bond_spread", "crisis_dummy"):
        assert any(
            f"`{b_key}`" in ln and "BLOCKED" in ln for ln in out_74.splitlines()
        ), f"Ch. 7.4 Table T6 missing BLOCKED row for {b_key}"

    oracle = s13["a29"]["oracle_upper_bound"]
    for tok in (
        s13["a29"]["reading_rule_1_reversal"],
        s13["a29"]["reading_rule_1_count"],
        s13["a29"]["reading_rule_2_k22"],
        s13["a29"]["reading_rule_2_count"],
        "oracle_infl_t_plus_4",
        "oracle upper bound",
        "NOT a result",
        f"{float(oracle['net_infl_coef_per_1pp']):+.6f}",
        "weo_forecast",
        "BLOCKED",
        "1998Q3",
        "1998Q1",
        "beta_t",
        "sd(ar1_rr)",
        "-0.686961",
        "0.556773",
        "-23.96%",
        "94.06%",
        "11.76",
        "+0.014444",
        "+0.018055",
        "3.57",
        "censored",
        "strictly positive across ALL `140` quarterly",
    ):
        assert tok in out_75, f"Ch. 7.5 missing required A29 runtime token: {tok!r}"
    assert "compresses post-2020 rate-component swings so the composite fails" not in low_comb

    for r in a29_rows:
        if r["status"] == "OK":
            assert f"{float(r['net_infl_coef_per_1pp']):+.6f}" in out_75
            if r["rec_2020_status"] == "censored":
                rec_tok = f">={r['rec_2020_min_dur']}Q (censored)"
            else:
                rec_tok = f"{r['rec_2020_8q']}Q"
            v_tag = f"{r['variant']}/{r['credit_mode']}"
            assert rec_tok in out_75, (
                f"Ch. 7.5 missing recovery token {rec_tok!r} for {v_tag}"
            )
            if r["mean_ar1_beta"]:
                assert r["mean_ar1_beta"] in out_75
            assert f"{r['top10_overlap_2005q4_2006q3']}/4" in out_75
            row_lines = [
                ln
                for ln in out_75.splitlines()
                if f"| `{r['variant']}` | `{r['credit_mode']}` |" in ln
            ]
            assert len(row_lines) == 1, f"Missing/duplicate T7 row for {v_tag}"
            rline = row_lines[0]
            k3a_tok = (
                f"**no ({r['peak_1997']})**"
                if r["k3a_peak_1998q3"] != "yes"
                else f"yes ({r['peak_1997']})"
            )
            for cell_tok in (
                f"{float(r['net_infl_coef_per_1pp']):+.6f}",
                rec_tok,
                f"{r['top10_overlap_2005q4_2006q3']}/4",
                f"| {r['k2_mean97_gt_20']} |",
                k3a_tok,
                f"| {r['k3b_peak_2020q2']} |",
            ):
                assert cell_tok in rline, f"T7 row {v_tag} missing {cell_tok!r}: {rline}"

    # K3a safe-core break headline in 0.1, 7.5, and 8.1
    sec_01 = _subchapter_section(all_md, "0.1")
    for label, txt in (("0.1", sec_01), ("7.5", out_75), ("8.1", out_81)):
        assert "K3a" in txt and "1998Q1" in txt and "no_infl_4ind" in txt, (
            f"Ch. {label} missing K3a safe-core break headline"
        )

    # oracle_infl_t_plus_4 must always be labeled as upper bound / NOT a result / separated
    for line in combined.splitlines():
        if "oracle_infl_t_plus_4" in line:
            low = line.lower()
            assert any(
                tag in low
                for tag in ("upper bound", "not a result", "never cite", "excluded", "separated")
            ), f"Unguarded oracle_infl_t_plus_4 mention: {line}"

    # Amendment A3 in 9.3 (T4) and 9.4 (Deviations), lock date 2026-12-29
    sec_93 = _subchapter_section(all_md, "9.3")
    sec_94 = _subchapter_section(all_md, "9.4")
    for label, txt in (("9.3", sec_93), ("9.4", sec_94)):
        assert "A3" in txt and "2026-12-29" in txt, (
            f"Ch. {label} missing Amendment A3 / 2026-12-29"
        )
    assert "D14" in sec_93 and "D15" in sec_93

    # S1.3a hashes in 9.1 and AR(1) lookahead guard in 9.2
    for fn in ("b06_external_benchmarks.csv", "a29_exante_real_rate.csv"):
        assert fn in out_91, f"Ch. 9.1 missing S1.3a output hash row: {fn}"
    assert "check_no_lookahead_ar1" in out_92 and "PASS" in out_92

    # Banned A29 & B06 phrases allowed ONLY inside explicit refusal / guard lines
    a29_banned = ("true real rate", "expectations-anchored", "financial stress index")
    for phrase in a29_banned:
        for line in combined.splitlines():
            low = line.lower()
            if phrase in low:
                assert any(marker in low for marker in GUARD_MARKERS), (
                    f"Unguarded banned phrase '{phrase}' in line: {line}"
                )

    # Zero >= 2026 data dates in S1.3b outputs (lock date 2026-12-29 metadata only)
    assert "2026-12-29" in all_md
    lock_meta_ctx = ("pre-reg", "locked", "lock", "amendment a3", "s1.3", "20261229")
    for line in combined.splitlines():
        if "2026-12-29" in line:
            assert any(ctx in line.lower() for ctx in lock_meta_ctx), (
                f"2026-12-29 outside lock/pre-reg/A3 metadata context: {line}"
            )
    s13_out = out_74 + "\n" + out_75
    assert re.search(r"(?<![0-9])2026Q[1-4](?![0-9])", s13_out) is None
    assert (
        re.search(
            r"(?<![0-9])2026-(?:0[1-9]|1[0-2])-[0-9]{2}",
            s13_out.replace("2026-12-29", ""),
        )
        is None
    )


def test_s14b_b01_b03_contract_and_parity() -> None:
    """Enforce S1.4b Ch. 7.6/7.7, F12-F13, T8-T9, s14 parity, A4, quarantine, and disclosures."""
    cells: list[dict[str, Any]] = _load_nb()["cells"]
    all_md = "\n".join(_cell_text(c["source"]) for c in cells if c["cell_type"] == "markdown")
    rt_md = _runtime_md_outputs(cells)
    combined = all_md + "\n" + rt_md

    # Figures F12-F13 and Tables T8-T9
    png_count = sum(
        1
        for cell in cells
        for out in cell.get("outputs", [])
        if isinstance(out.get("data"), dict) and "image/png" in out["data"]
    )
    assert png_count >= 13, f"Expected >= 13 PNG figures (F1-F13), found {png_count}"
    for fid in ("F12", "F13"):
        assert f"**Figure {fid}.**" in rt_md, f"Missing runtime caption for {fid}"
        assert f"Alt text ({fid}):" in all_md, f"Missing markdown alt text for {fid}"
    for tid in ("T8", "T9"):
        assert f"**Table {tid}.**" in rt_md, f"Missing runtime table {tid}"

    s14: dict[str, Any] = json.loads(S14_PATH.read_text(encoding="utf-8"))
    s14_meta: dict[str, Any] = json.loads(S14_META_PATH.read_text(encoding="utf-8"))
    s14_fetch: dict[str, Any] = json.loads(S14_B03_FETCH_PATH.read_text(encoding="utf-8"))
    with B01_CSV_PATH.open(encoding="utf-8-sig", newline="") as handle:
        b01_rows = list(csv.DictReader(handle))
    with B03_CSV_PATH.open(encoding="utf-8-sig", newline="") as handle:
        b03_rows = list(csv.DictReader(handle))

    out_36 = _subchapter_code_output(cells, "3.6")
    out_76 = _subchapter_code_output(cells, "7.6")
    out_77 = _subchapter_code_output(cells, "7.7")
    out_81 = _subchapter_code_output(cells, "8.1")
    out_82 = _subchapter_code_output(cells, "8.2")
    out_83 = _subchapter_code_output(cells, "8.3")
    out_91 = _subchapter_code_output(cells, "9.1")

    # 3.6 quarantine assertions
    assert "s14_summary.zero_2026_rows = True" in out_36
    assert "p33_http_requests = 0" in out_36
    assert "['P33', 'P34']" in out_36

    # 7.6 dynamic B01 parity + mandatory Tier 2 disclosures (anchored to #### Reading)
    b01_sm = s14["b01"]
    b01_ex = b01_sm["ex_p16"]
    b01_in = b01_sm["inclusive"]
    b01_by_s = b01_sm["by_status_sikap_makro"]
    b01_sep = b01_by_s["sepakat_ex_p16"]
    b01_dip = b01_by_s["diperdebatkan_ex_p16"]
    b01_e20 = b01_sm["diagnostics"]["ex_p16_ex_p20"]
    b01_src = s14_meta["b01_sources"]
    assert "#### Reading" in out_76, "Ch. 7.6 missing #### Reading section"
    reading_76 = out_76.split("#### Reading", 1)[1]
    for tok in (
        b01_sm["policy_codes_verdict"],
        f"{b01_ex['n_agree']}/{b01_ex['n_comp']}",
        f"{float(b01_ex['agreement_pct']):.2f}%",
        f"pass_bar_met = {str(b01_sm['pass_bar_met']).lower()}",
        f"{b01_in['n_agree']}/{b01_in['n_comp']}",
        f"{float(b01_in['agreement_pct']):.1f}%",
        f"sepakat_ex_p16 = {b01_sep['n_agree']}/{b01_sep['n_comp']}",
        f"{float(b01_sep['agreement_pct']):.1f}%",
        f"diperdebatkan_ex_p16 = {b01_dip['n_agree']}/{b01_dip['n_comp']}",
        f"{float(b01_dip['agreement_pct']):.1f}%",
        f"{b01_e20['n_agree']}/{b01_e20['n_comp']}",
        f"{float(b01_e20['agreement_pct']):.1f}%",
        "DOMFIN_PRIV_NUM(1996) = +1.000000",
        "DOMFIN_OVL_NUM(1996) = +0.055556",
        "DOMFIN_PRIV_NUM(-1.000000)",
        "DOMFIN_ENTRY_NUM(+1.000000)",
        "cancel",
        "DOMFIN_SUP_NUM",
        "only in **`1999`**",
        "DOMFIN_CREDIT_NUM[1973] = 0.0",
        "no `1972` base year",
        "match **`2012`**",
        "boundary at **`2015`**",
        "matches **`2006`**",
        "`P19` (`1997`) and `P22` (`1999`) are scored symmetrically as `disagree`",
        "no_direct_parseable_xlsx",
        f"HTTP {b01_src['s37_file']['http_status']}",
        f"HTTP {b01_src['s29_page']['http_status']}",
        f"HTTP {b01_src['s28_page']['http_status']}",
        "['P33', 'P34']",
    ):
        assert tok in reading_76, f"Ch. 7.6 Reading missing required B01 token: {tok!r}"

    # Verify all 10 comparable rows appear in Table T8 with all 11 columns
    comp_rows = [r for r in b01_rows if r["match_outcome"] in ("agree", "disagree")]
    assert len(comp_rows) == int(b01_in["n_comp"])
    for r in comp_rows:
        matches = [ln for ln in out_76.splitlines() if ln.startswith(f"| `{r['policy_id']}` |")]
        assert len(matches) == 1, f"Missing/duplicate T8 row for {r['policy_id']}"
        cols = [c.strip() for c in matches[0].strip().strip("|").split("|")]
        assert len(cols) == 11, f"T8 row {r['policy_id']} expected 11 columns, got {len(cols)}"
        exp_yr = r["ext_year_matched"] or "none"
        exp_delta = r["ext_delta"] or "na"
        expected_cols = (
            f"`{r['policy_id']}`",
            r["effective_year"],
            r["sikap_makro"],
            r["status_sikap_makro"],
            r["leaked_prior_inspection"],
            f"`{r['ext_source']}`",
            f"`{r['ext_indicator_or_regime']}`",
            exp_yr,
            exp_delta,
            r["match_outcome"],
            r["note"],
        )
        for ci, (got_c, exp_c) in enumerate(zip(cols, expected_cols, strict=True)):
            assert exp_c in got_c, (
                f"T8 row {r['policy_id']} col {ci} mismatch: expected {exp_c!r} in {got_c!r}"
            )
    assert "floor-censored" in out_76 and "DOMFIN_SUP_NUM jumps +1.000000 only in 1999" in out_76

    # Verify all 4 SUMMARY rows appear in Table T8
    summary_lines = [ln for ln in out_76.splitlines() if ln.startswith("| **SUMMARY** |")]
    assert len(summary_lines) == 4, f"Expected 4 T8 SUMMARY rows, got {len(summary_lines)}"
    ex_stat = f"{b01_ex['n_agree']}/{b01_ex['n_comp']} ({float(b01_ex['agreement_pct']):.2f}%)"
    in_stat = f"{b01_in['n_agree']}/{b01_in['n_comp']} ({float(b01_in['agreement_pct']):.1f}%)"
    e20_stat = f"{b01_e20['n_agree']}/{b01_e20['n_comp']} ({float(b01_e20['agreement_pct']):.1f}%)"
    n_blk = b01_sm["counts_by_outcome"]["untestable_source_blocked"]
    s28_http = b01_src["s28_page"]["http_status"]
    expected_summaries = (
        ("ex_p16", ex_stat, f"pass_bar_met={str(b01_sm['pass_bar_met']).lower()}"),
        ("inclusive", in_stat, "P16"),
        ("ex_p16_ex_p20", e20_stat, "P20"),
        ("S37 / S29 / S28", f"{n_blk} untestable", f"S28 HTTP {s28_http}"),
    )
    for tag, stat_tok, note_tok in expected_summaries:
        s_match = [ln for ln in summary_lines if f"| {tag} |" in ln]
        assert len(s_match) == 1, f"Missing/duplicate T8 SUMMARY row for {tag!r}"
        assert stat_tok in s_match[0] and note_tok in s_match[0], (
            f"T8 SUMMARY row {tag!r} missing {stat_tok!r} or {note_tok!r}: {s_match[0]}"
        )

    # 7.7 dynamic B03 parity + exact portal counts bound to host on the same line
    b03_sm = s14["b03"]
    assert b03_sm["p33_http_requests"] == 0
    portal_counts: dict[str, int] = {}
    for ep in s14_fetch["episodes"]:
        for ch in ep.get("endpoints_checked", []):
            h = ch["host"]
            portal_counts[h] = portal_counts.get(h, 0) + 1
    assert portal_counts["peraturan.go.id"] == 8
    assert "#### Reading" in out_77, "Ch. 7.7 missing #### Reading section"
    reading_77 = out_77.split("#### Reading", 1)[1]
    for tok in (
        f"{b03_sm['upgraded_to_verified']}/{b03_sm['targets_checked']}",
        f"`{b03_sm['unchanged_blocked_by_portal_waf']}`",
        f"`{b03_sm['unchanged_official_source_not_found_automated']}`",
        "Kategori: Berita",
        "official_press_release",
        "PDF primary legal texts",
    ):
        assert tok.lower() in reading_77.lower(), f"Ch. 7.7 Reading missing B03 token: {tok!r}"

    # Bind each portal count directly to its host name on the same line/bullet
    b03_lines = [ln for ln in out_77.splitlines() if ln.strip()]
    for host in ("peraturan.bpk.go.id", "peraturan.go.id", "www.bi.go.id", "jdih.kemenkeu.go.id"):
        cnt = portal_counts[host]
        bound_tok = f"`{cnt}/{cnt}`"
        assert any(host in ln and bound_tok in ln for ln in b03_lines), (
            f"Ch. 7.7 missing host+count bound on same line: {host} + {bound_tok}"
        )
    assert any(
        "P33" in ln and "EXCLUDED_2026" in ln and ("`0` HTTP requests" in ln or "0 HTTP" in ln)
        for ln in b03_lines
    ), "Ch. 7.7 missing P33 bound to EXCLUDED_2026 and 0 HTTP requests on the same line"

    # Verify all 13 rows appear in Table T9 with all 10 columns
    assert len(b03_rows) == 13
    for r in b03_rows:
        matches = [ln for ln in out_77.splitlines() if ln.startswith(f"| `{r['policy_id']}` |")]
        assert len(matches) == 1, f"Missing/duplicate T9 row for {r['policy_id']}"
        cols = [c.strip() for c in matches[0].strip().strip("|").split("|")]
        assert len(cols) == 10, f"T9 row {r['policy_id']} expected 10 columns, got {len(cols)}"
        expected_t9 = (
            f"`{r['policy_id']}`",
            r["original_status"],
            r["portals_checked"],
            f"`{r['best_http_host']}`" if r["best_http_host"] else "none",
            f"`{r['all_http_statuses']}`" if r["all_http_statuses"] else "none",
            f"`{r['response_kind']}`",
            r["instrument_confirmed"],
            r["date_confirmed"],
            r["new_status"],
            f"`{r['verification_outcome']}`",
        )
        for ci, (got_c, exp_c) in enumerate(zip(cols, expected_t9, strict=True)):
            assert got_c == exp_c, (
                f"T9 row {r['policy_id']} col {ci} mismatch: expected {exp_c!r}, got {got_c!r}"
            )

    # Cross-chapter checks (8.1-8.4, 9.1, 9.3, 9.4, 9.5)
    assert "context_only" in out_81 and "0/12" in out_81
    assert "context_only" in out_82 and "B03" in out_82
    assert "context_only" in out_83 and "0/12" in out_83
    sec_84 = _subchapter_section(all_md, "8.4")
    assert "S1.4" in sec_84 and "closed" in sec_84.lower()
    assert "`B03` manual" in sec_84 and "## 8.4 Next studies (`B01`" not in sec_84
    for fn in (
        "b01_policy_validation.csv",
        "b03_legal_text_verification.csv",
        *sorted(s14["input_hashes"]),
    ):
        assert fn in out_91, f"Ch. 9.1 missing S1.4a hash row: {fn}"

    sec_76 = _subchapter_section(all_md, "7.6")
    sec_77 = _subchapter_section(all_md, "7.7")
    sec_93 = _subchapter_section(all_md, "9.3")
    sec_94 = _subchapter_section(all_md, "9.4")
    sec_95 = _subchapter_section(all_md, "9.5")
    assert "+/- 1 year" in sec_76
    assert "D16" in sec_93 and "D17" in sec_93 and "A4" in sec_93
    assert "A4" in sec_94 and "20261229T103722Z" in sec_94
    assert "20261229T104252Z" in sec_94 and "20261229T112320Z" in sec_94
    assert "F1-F13" in sec_95 and "T1-T9" in sec_95

    # Regression: no static empirical outcome counts in static markdown of 7.7, 9.4, or 9.5
    forbidden_static_outcomes = (
        "Leaves `11` targets blocked",
        "0/12",
        "`0` pre-2026 episodes are upgraded",
        "`8/8`",
    )
    for label, sec_txt in (("7.7", sec_77), ("9.4", sec_94), ("9.5", sec_95)):
        for bad in forbidden_static_outcomes:
            assert bad not in sec_txt, (
                f"Static empirical outcome count {bad!r} must not appear in Ch. {label} markdown"
            )

    # Check MINOR-6 typo fix in 3.6
    assert ", and `s13_summary.zero_2026_rows" not in _cell_text(
        next(c["source"] for c in cells if c.get("id") == "cell-016-code")
    )

    # Strict zero >= 2026 observation-data tokens in S1.4b outputs
    s14_out = out_76 + "\n" + out_77
    assert re.search(r"(?<![0-9])2026Q[1-4](?![0-9])", s14_out) is None
    assert re.search(r"(?<![0-9])2026-(?:0[1-9]|1[0-2])-[0-9]{2}", s14_out) is None

    # Broadened guardrail: never claim policy codes are validated/verified or rank cabinets
    guarded_policy_phrases = (
        "externally validated",
        "is verified",
        "validated ground truth",
        "policy codes are validated",
        "policy codes are verified",
        "cabinet ranking",
        "cabinet rankings",
        "rank cabinets",
    )
    policy_guard_markers = (*GUARD_MARKERS, "cannot ")
    for line in combined.splitlines():
        low = line.lower()
        for phrase in guarded_policy_phrases:
            if phrase in low:
                if phrase in ("externally validated", "is verified") and (
                    "policy_episodes_v1.csv" not in low and "policy" not in low
                ):
                    continue
                assert any(m in low for m in policy_guard_markers), (
                    f"Unguarded policy/ranking claim ({phrase!r}): {line}"
                )
