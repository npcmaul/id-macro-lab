"""Self-contained parity, lineage, zero-2026, and leakage tests for S1.1."""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import re
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = REPO_ROOT / "data" / "raw"
PROC_DIR = REPO_ROOT / "data" / "processed"
ARCHIVE_RR = REPO_ROOT / "research" / "paket-riset-archive" / "5-UNTUK-AGENT-AI" / "rancangan-riset"

STATUS_MAP = {
    "pulih": "recovered",
    "tersensor": "censored",
    "tidak_memburuk": "did_not_worsen",
}
VERDICT_MAP = {
    "biasa": "ordinary",
    "tidak_biasa": "unusual",
    "belum_dapat_diputuskan": "undecided",
}
BOOL_MAP = {"ya": "yes", "tidak": "no", "": ""}
RATE_ID_MAP = {"tingkat": "level", "selisih": "gap", "riil": "real"}
CREDIT_ID_MAP = {
    "terkunci": "locked",
    "tanda_kredit_dibalik": "flipped",
    "tanpa_kredit": "no_credit",
}
YNU_MAP = {
    "ya": "yes",
    "tidak": "no",
    "belum_dapat_diputuskan": "undecided",
    "tidak_pasti": "undecided",
}
SERIES_ID_MAP = {"kurs_kumulatif": "kurs_cumulative", "index": "index_1_0_baseline"}
DIR_MAP = {"naik": "up", "turun": "down"}


def _load_core() -> ModuleType:
    mod_path = REPO_ROOT / "scripts" / "run_canonical_core.py"
    spec = importlib.util.spec_from_file_location("run_canonical_core", mod_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["run_canonical_core"] = mod
    spec.loader.exec_module(mod)
    return mod


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _norm_dur(val: str) -> str:
    return "did_not_worsen" if val == "tidak_memburuk" else val


def _norm_triplet(val: str) -> str:
    return "/".join(_norm_dur(part) for part in val.split("/"))


def _assert_close(got: float, expected: float, label: str, tol: float = 1e-6) -> None:
    diff = abs(got - expected)
    assert diff <= tol, f"{label}: got={got} expected={expected} diff={diff}"


def test_manifest_lineage_and_archive_parity() -> None:
    """Every raw file must match MANIFEST.json and its mirrored archive source byte-for-byte."""
    manifest = json.loads((REPO_ROOT / "data" / "MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == 1
    artifacts: list[dict[str, Any]] = manifest["artifacts"]
    assert len(artifacts) == 16
    archive_artifacts, fetched_artifacts = artifacts[:7], artifacts[7:]
    assert len(fetched_artifacts) == 9
    for fetched_entry in fetched_artifacts[1:]:
        f_fp = REPO_ROOT / str(fetched_entry["path"])
        assert f_fp.is_file(), f"Missing fetched artifact: {fetched_entry['path']}"
        assert _sha256(f_fp) == str(fetched_entry["sha256"])
        assert len(f_fp.read_bytes()) == int(fetched_entry["bytes"])
        assert fetched_entry["used_in_s11_numeric_core"] is False
        assert fetched_entry["numeric_series_ends_le_2025"] is True
        assert fetched_entry["contains_2026_metadata"] is False
        if str(fetched_entry["path"]).endswith(".csv"):
            assert len(_read_csv(f_fp)) == int(fetched_entry["rows"])
        else:
            assert int(fetched_entry["rows"]) == 1

    for entry in archive_artifacts:
        rel_path = str(entry["path"])
        src_label = str(entry["source_label"])
        assert "/" + "home/" not in src_label
        assert ("kode-inti/" + "arsip") not in src_label
        assert src_label.startswith("research/paket-riset-archive/")
        assert "no_2026_verified" not in entry

        is_meta = rel_path in {
            "data/raw/policy_episodes_v1.csv",
            "data/raw/literature_screening.csv",
        }
        if is_meta:
            assert entry["used_in_s11_numeric_core"] is False
            assert entry["numeric_series_ends_le_2025"] is None
            assert entry["contains_2026_metadata"] is True
        else:
            assert entry["used_in_s11_numeric_core"] is True
            assert entry["numeric_series_ends_le_2025"] is True
            assert entry["contains_2026_metadata"] is False

        if rel_path == "data/raw/policy_episodes_v1.csv":
            cov = str(entry["period_coverage"])
            assert "P34" in cov and "sepakat" in cov and "S1.4" in cov

        raw_fp = REPO_ROOT / rel_path
        src_fp = REPO_ROOT / src_label
        assert raw_fp.is_file(), f"Missing raw file: {rel_path}"
        assert src_fp.is_file(), f"Missing archive source: {src_label}"

        raw_bytes = raw_fp.read_bytes()
        assert len(raw_bytes) == int(entry["bytes"])
        assert _sha256(raw_fp) == str(entry["sha256"])
        assert _sha256(src_fp) == str(entry["sha256"])

        expected_rows = 1 if rel_path.endswith(".json") else len(_read_csv(raw_fp))
        assert expected_rows == int(entry["rows"]), f"Row mismatch for {rel_path}"

    fetched = fetched_artifacts[0]
    assert fetched["path"] == "data/raw/global_factors_1991_2025.csv"
    assert fetched["used_in_s11_numeric_core"] is False
    assert fetched["numeric_series_ends_le_2025"] is True
    assert fetched["contains_2026_metadata"] is False
    fetched_label = str(fetched["source_label"])
    assert not fetched_label.startswith("research/paket-riset-archive/")
    assert "FRED" in fetched_label and "World Bank" in fetched_label
    assert "Colab CPU" in fetched_label
    fetched_fp = REPO_ROOT / str(fetched["path"])
    assert fetched_fp.is_file(), "Missing fetched global factors artifact"
    fetched_bytes = fetched_fp.read_bytes()
    assert len(fetched_bytes) == int(fetched["bytes"])
    assert _sha256(fetched_fp) == str(fetched["sha256"])
    gf_rows = _read_csv(fetched_fp)
    assert len(gf_rows) == int(fetched["rows"]) == 140
    assert list(gf_rows[0]) == [
        "quarter", "us_10y_rate", "vix_level", "global_comm_yoy",
        "partner_gdp_yoy", "us_gdp_yoy", "imf_comm_yoy",
    ]
    assert gf_rows[0]["quarter"] == "1991Q1" and gf_rows[-1]["quarter"] == "2025Q4"
    assert all(int(r["quarter"][:4]) <= 2025 for r in gf_rows)
    assert all((r["imf_comm_yoy"] == "") == (r["quarter"] < "1993Q1") for r in gf_rows)


def test_zero_2026_rows_in_macro_raw_and_processed() -> None:
    """Macro time-series raw and processed CSVs must strictly end at or before 2025Q4."""
    raw_macro_files = (
        ("data_core_1991_2025.csv", "triwulan"),
        ("index_1_0_baseline.csv", "triwulan"),
        ("bis_credit_to_gdp_1976_2025.csv", "observation_date"),
        ("bis_credit_nominal_1976_2025.csv", "observation_date"),
    )
    for fname, col in raw_macro_files:
        rows = _read_csv(RAW_DIR / fname)
        assert rows
        assert all(int(row[col][:4]) <= 2025 for row in rows), f"2026+ row found in {fname}"

    for fname in ("index_9versions_1991_2025.csv", "credit_to_gdp_gap_1991_2025.csv"):
        rows = _read_csv(PROC_DIR / fname)
        assert len(rows) == 140
        assert rows[0]["quarter"] == "1991Q1"
        assert rows[-1]["quarter"] == "2025Q4"
        assert all(int(row["quarter"][:4]) <= 2025 for row in rows)

    rec_rows = _read_csv(PROC_DIR / "recovery_matrix_b14_b05_b07.csv")
    assert len(rec_rows) == 228
    assert all(int(row["shock"][:4]) <= 2025 for row in rec_rows)
    for row in rec_rows:
        for col in ("first_worse_q", "recovery_q"):
            qval = row[col]
            assert qval == "" or (int(qval[:4]) <= 2025 and qval <= "2025Q4"), (
                f"Out-of-sample quarter in {col}: {row}"
            )

    summary = json.loads((PROC_DIR / "canonical_summary.json").read_text(encoding="utf-8"))
    assert summary["zero_2026_rows"] is True
    assert summary["no_lookahead_guard"] == "PASS"
    assert summary["zscore_standardization_scope"] == "full_sample_1991_2025"


def test_portable_golden_b14_b05_b07_values() -> None:
    """Verify audited B14, B05, and B07 golden conclusions and numbers in canonical_summary.json."""
    summary: dict[str, Any] = json.loads(
        (PROC_DIR / "canonical_summary.json").read_text(encoding="utf-8")
    )

    b14 = summary["b14_summary"]
    assert b14["pool_counts"] == {"literal": 94, "clean": 72, "strict_8": 40}
    assert b14["verdict_counts_8q"] == {"ordinary": 20, "unusual": 1, "undecided": 19}
    assert b14["rows_indicator"] == 120
    assert b14["locked_1997_4_8_12"] == "29/29/28"
    assert b14["locked_2020_4_8_12"] == "18/>=24/18"

    b05 = summary["b05_summary"]
    assert b05["disagree_sign_count"] == 21
    assert b05["disagree_move_count"] == 40
    _assert_close(float(b05["basel_pre_shock_gt2_share"]), 0.5833, "basel pre >2pp", 1e-4)
    _assert_close(float(b05["basel_non_pre_gt2_share"]), 0.3804, "basel non-pre >2pp", 1e-4)
    _assert_close(float(b05["basel_pre_shock_gt10_share"]), 0.2083, "basel pre >10pp", 1e-4)
    _assert_close(float(b05["basel_non_pre_gt10_share"]), 0.2500, "basel non-pre >10pp", 1e-4)
    dc = b05["decomp_1997q2_1998q2"]
    _assert_close(float(dc["ratio_start"]), 83.2, "ratio_start", 1e-4)
    _assert_close(float(dc["ratio_end"]), 164.0, "ratio_end", 1e-4)
    _assert_close(float(dc["delta_pp"]), 80.8, "delta_pp", 1e-4)
    _assert_close(float(dc["lmdi_credit_pp"]), 114.8605, "lmdi_credit_pp", 1e-4)
    _assert_close(float(dc["lmdi_gdp_pp"]), -34.0605, "lmdi_gdp_pp", 1e-4)
    _assert_close(float(dc["log_real_gdp_yoy_pct"]), -13.4689, "log_real_gdp_yoy_pct", 1e-4)
    _assert_close(float(dc["approx_real_gdp_pct"]), -12.6012, "approx_real_gdp_pct", 1e-4)

    cbc = b05["conclusions_by_credit"]
    assert cbc["C1"]["holds_all_3"] == "yes"
    assert cbc["C2"]["holds_all_3"] == "yes"
    assert cbc["C3a"]["holds_all_3"] == "yes"
    assert cbc["C3b"]["holds_all_3"] == "yes"
    assert cbc["C4"]["holds_all_3"] == "no"
    assert cbc["C5"]["holds_all_3"] == "no"
    assert cbc["C6"]["locked"] == "undecided"
    assert cbc["C6"]["flipped"] == "yes"
    assert cbc["C6"]["no_credit"] == "yes"
    assert cbc["C6"]["holds_all_3"] == "no"
    assert cbc["C7"]["holds_all_3"] == "no"
    assert cbc["C8"]["holds_all_3"] == "no"

    b07 = summary["b07_summary"]
    assert b07["verdict"] == "changes"
    assert b07["changed_conclusions"] == ["K5", "K6"]
    _assert_close(float(b07["net_infl_coef_per_1pp"]), -0.032127, "net_infl_coef_per_1pp", 1e-6)

    grid_map = {str(item["name"]): item for item in summary["grid_9versions"]}
    assert len(grid_map) == 9
    expected_grid = {
        "level__locked": ("29/29/28", "18/>=24/18", 10, 1.000000),
        "level__flipped": ("7/7/7", "5/5/5", 3, 0.500833),
        "level__no_credit": ("38/9/9", "5/5/5", 7, 0.868969),
        "gap__locked": ("29/22/22", ">=24/>=24/>=24", 9, 0.757302),
        "gap__flipped": ("7/7/7", "5/5/5", 4, 0.193856),
        "gap__no_credit": ("8/8/8", ">=24/5/5", 7, 0.452480),
        "real__locked": ("27/27/27", "9/9/9", 6, 0.835879),
        "real__flipped": ("7/7/7", "5/5/5", 4, 0.367882),
        "real__no_credit": ("23/23/23", "5/5/7", 6, 0.739253),
    }
    for name, (r97, r20, ov, rho) in expected_grid.items():
        g = grid_map[name]
        assert g["peak_1997"] == "1998Q3"
        assert g["peak_2020"] == "2020Q2"
        assert g["rec_1997_4_8_12"] == r97
        assert g["rec_2020_4_8_12"] == r20
        assert int(g["top10_2003_overlap"]) == ov
        _assert_close(float(g["spearman_vs_level_locked"]), rho, f"spearman {name}", 1e-6)


def test_cross_check_against_archive_csvs() -> None:
    """Cross-check canonical outputs row-by-row against mirrored B14/B05/B07 reference CSVs."""
    summary: dict[str, Any] = json.loads(
        (PROC_DIR / "canonical_summary.json").read_text(encoding="utf-8")
    )

    rec_rows = {
        (r["shock"], r["series"], r["direction"], r["baseline_q"]): r
        for r in _read_csv(PROC_DIR / "recovery_matrix_b14_b05_b07.csv")
        if r["group"] == "b14_indicator"
    }
    assert len(rec_rows) == 120
    b14_ref = [
        r for r in _read_csv(ARCHIVE_RR / "eksplorasi" / "B14" / "pemulihan-b14.csv")
        if r["shock"] != "2026"
    ]
    assert len(b14_ref) == 120
    for ref in b14_ref:
        key = (
            ref["shock"],
            SERIES_ID_MAP.get(ref["seri"], ref["seri"]),
            DIR_MAP[ref["arah_memburuk"]],
            ref["baseline_triwulan"],
        )
        got = rec_rows[key]
        _assert_close(float(got["baseline_value"]), float(ref["nilai_baseline"]), f"b14 {key}")
        assert got["status"] == STATUS_MAP[ref["status"]]
        assert got["dur_from_shock"] == ref["durasi_dari_awal_shock"]
        assert got["min_dur_shock"] == ref["durasi_min_dari_awal"]
        if ref["baseline_triwulan"] == "8":
            assert got["verdict_8q"] == VERDICT_MAP[ref["putusan_keseluruhan_8q"]]

    gap_got = {r["quarter"]: r for r in _read_csv(PROC_DIR / "credit_to_gdp_gap_1991_2025.csv")}
    gap_ref = _read_csv(ARCHIVE_RR / "eksplorasi" / "B05" / "celah-kredit-b05.csv")
    assert len(gap_ref) == 140
    for ref in gap_ref:
        got = gap_got[ref["triwulan"]]
        for gcol, rcol in (
            ("credit_to_gdp_pct", "rasio_kredit_pdb_pct"),
            ("credit_nominal_bn_idr", "kredit_nominal_miliar_idr"),
            ("implied_gdp_bn_idr", "pdb_nominal_tersirat_miliar_idr"),
            ("hp_trend_1sided", "tren_hp_1sisi"),
            ("hp_gap_pp", "celah_hp_pp"),
            ("delta_20q_pp", "perubahan_20q_pp"),
        ):
            _assert_close(float(got[gcol]), float(ref[rcol]), f"b05 {ref['triwulan']} {gcol}")
        for gcol, rcol in (
            ("above_2pp", "di_atas_2pp"),
            ("above_10pp", "di_atas_10pp"),
            ("sign_disagree_vs_d20", "beda_tanda_gap_vs_delta20"),
            ("move_1q_disagree_vs_d20", "beda_gerak_1q_gap_vs_delta20"),
        ):
            assert got[gcol] == BOOL_MAP[ref[rcol]]

    b05_3 = _read_csv(ARCHIVE_RR / "eksplorasi" / "B05" / "tiga-versi-indeks-b05.csv")
    grid_map = {str(item["name"]): item for item in summary["grid_9versions"]}
    for ref in b05_3:
        if ref["bagian"] == "studi_kasus_e3" and ref["versi_indeks"] in (
            *CREDIT_ID_MAP.keys(),
            "terkunci_tak_dibulatkan",
        ):
            raw_ver = ref["versi_indeks"]
            mapped = "locked" if raw_ver == "terkunci_tak_dibulatkan" else CREDIT_ID_MAP[raw_ver]
            tol = 5e-5 if raw_ver == "terkunci" else 1e-6
            g = grid_map[f"level__{mapped}"]
            yr = "1997" if ref["jendela_atau_id"] == "1997Q3-1999Q4" else "2020"
            assert g[f"peak_{yr}"] == ref["triwulan_puncak"]
            pk_val = float(ref["nilai_puncak"])
            mn_val = float(ref["rata_rata_jendela"])
            _assert_close(float(g[f"peak_val_{yr}"]), pk_val, f"b05 pk {yr}", tol)
            _assert_close(float(g[f"mean_{yr}"]), mn_val, f"b05 mn {yr}", tol)
            exp_rec = f"{ref['pulih_4q']}/{ref['pulih_8q']}/{ref['pulih_12q']}"
            assert g[f"rec_{yr}_4_8_12"] == exp_rec
            assert int(g["top10_2003_overlap"]) == int(ref["irisan_top10_2003_vs_terkunci"])
        elif ref["bagian"] == "kesimpulan_e4":
            cid = ref["jendela_atau_id"].split(":")[0]
            cm = CREDIT_ID_MAP[ref["versi_indeks"]]
            res_val = ref["detail"].split("=", 1)[1].split(" ", 1)[0]
            assert summary["b05_summary"]["conclusions_by_credit"][cid][cm] == YNU_MAP[res_val]

    idx_got = {r["quarter"]: r for r in _read_csv(PROC_DIR / "index_9versions_1991_2025.csv")}
    b07_seri = _read_csv(ARCHIVE_RR / "eksplorasi" / "B07" / "seri-indeks-b07.csv")
    assert len(b07_seri) == 140
    for ref in b07_seri:
        got = idx_got[ref["triwulan"]]
        for gcol, rcol in (
            ("rate_rm20_min8", "rerata_bergulir_20q_min8"),
            ("interest_rate_gap", "bunga_selisih"),
            ("interest_rate_real", "bunga_riil"),
            ("level__locked", "indeks_tingkat"),
            ("gap__locked", "indeks_selisih"),
            ("real__locked", "indeks_riil"),
        ):
            if ref[rcol] == "":
                assert got[gcol] == ""
            else:
                _assert_close(float(got[gcol]), float(ref[rcol]), f"b07 {ref['triwulan']} {gcol}")

    b07_g9 = _read_csv(ARCHIVE_RR / "eksplorasi" / "B07" / "sensitivitas-9versi-b07.csv")
    assert len(b07_g9) == 9
    for ref in b07_g9:
        name = f"{RATE_ID_MAP[ref['ukuran_bunga']]}__{CREDIT_ID_MAP[ref['versi_kredit']]}"
        g = grid_map[name]
        assert g["peak_1997"] == ref["puncak_1997"]
        assert g["peak_2020"] == ref["puncak_2020"]
        _assert_close(float(g["peak_val_1997"]), float(ref["nilai_puncak_1997"]), f"g9 p97 {name}")
        _assert_close(float(g["mean_1997"]), float(ref["rerata_1997"]), f"g9 m97 {name}")
        _assert_close(float(g["peak_val_2020"]), float(ref["nilai_puncak_2020"]), f"g9 p20 {name}")
        _assert_close(float(g["mean_2020"]), float(ref["rerata_2020"]), f"g9 m20 {name}")
        assert g["rec_1997_4_8_12"] == _norm_triplet(ref["pulih_1997_4_8_12q"])
        assert g["rec_2020_4_8_12"] == _norm_triplet(ref["pulih_2020_4_8_12q"])
        assert g["fragile_1997"] == BOOL_MAP[ref["rapuh_1997"]]
        assert g["fragile_2020"] == BOOL_MAP[ref["rapuh_2020"]]
        assert g["conclusions"]["K1"] == YNU_MAP[ref["K1_hampir_pasti"]]
        for kid in ("K2", "K3a", "K3b", "K4", "K5", "K6"):
            assert g["conclusions"][kid] == YNU_MAP[ref[kid]]
        assert int(g["top10_2003_overlap"]) == int(ref["irisan_top10_vs_tingkat_terkunci"])
        _assert_close(
            float(g["spearman_vs_level_locked"]),
            float(ref["spearman_penuh_vs_tingkat_terkunci"]),
            f"g9 rho {name}",
        )


def test_hashes_determinism_and_no_lookahead_guard() -> None:
    """Processed artifacts must match summary hashes, stay 2x bit-identical, and resist leakage."""
    core = _load_core()
    run_fn: Callable[[Path, Path], dict[str, Any]] = core.run_canonical_pipeline
    summary: dict[str, Any] = json.loads(
        (PROC_DIR / "canonical_summary.json").read_text(encoding="utf-8")
    )
    for fname, expected_sha in summary["output_hashes"].items():
        assert _sha256(PROC_DIR / fname) == expected_sha
    for fname, expected_sha in summary["input_hashes"].items():
        assert _sha256(RAW_DIR / fname) == expected_sha

    with tempfile.TemporaryDirectory() as tmp:
        out_a, out_b = Path(tmp) / "run_a", Path(tmp) / "run_b"
        res_a = run_fn(RAW_DIR, out_a)
        res_b = run_fn(RAW_DIR, out_b)
        assert res_a["bundle_sha256"] == res_b["bundle_sha256"]
        assert res_a["output_hashes"] == res_b["output_hashes"]
        for fname in (
            "index_9versions_1991_2025.csv",
            "recovery_matrix_b14_b05_b07.csv",
            "credit_to_gdp_gap_1991_2025.csv",
            "canonical_summary.json",
        ):
            assert _sha256(out_a / fname) == _sha256(PROC_DIR / fname)

    _, ser, _, ratio, _, _ = core.load_inputs(RAW_DIR)
    orig_gap = core.hp_one_sided(ratio, len(ratio) - 1)[1]
    assert core.hp_one_sided([*ratio, 9999999.0, -9999999.0], len(ratio) - 1)[1] == orig_gap
    orig_rgap = core.trailing_gap(ser["bunga"])[1][-1]
    mut_rgap = core.trailing_gap([*ser["bunga"], 9999999.0, -9999999.0])[1]
    assert mut_rgap[len(ser["bunga"]) - 1] == orig_rgap


def test_interior_counterfactual_no_lookahead() -> None:
    """Mutating interior future quarters must not change HP gap, rate gap, or spell baselines."""
    core = _load_core()
    cq, ser, qa, ratio, _, _ = core.load_inputs(RAW_DIR)
    qm = {q: i for i, q in enumerate(cq)}
    rs = qa.index("1991Q1")

    for off in (0, 26, 70, 116, len(cq) - 2):
        t = rs + off
        ref_gap = core.hp_one_sided(ratio, t)[1]
        for fv in (9e6, -9e6):
            spike_next = [*ratio]
            spike_next[t + 1] = fv
            assert core.hp_one_sided(spike_next, t)[1] == ref_gap
            tail_mut = [*ratio[: t + 1], *([fv] * (len(ratio) - t - 1))]
            assert core.hp_one_sided(tail_mut, t)[1] == ref_gap

    bunga = ser["bunga"]
    ref_rgap = core.trailing_gap(bunga)[1]
    for i in (7, 26, 70, 116, len(bunga) - 2):
        assert ref_rgap[i] is not None
        for fv in (9e6, -9e6):
            spike_next = [*bunga]
            spike_next[i + 1] = fv
            assert core.trailing_gap(spike_next)[1][i] == ref_rgap[i]
            tail_mut = [*bunga[: i + 1], *([fv] * (len(bunga) - i - 1))]
            assert core.trailing_gap(tail_mut)[1][i] == ref_rgap[i]

    for sk in core.SHOCKS:
        t0 = qm[sk]
        for bw in core.BASELINES:
            for col, vs in ser.items():
                sg = float(core.SIGNS.get(col, 1.0))
                ref_sp = core.eval_spell(vs, t0, bw, sg)
                for fv in (9e6, -9e6):
                    mut_from_t0 = [*vs[:t0], *([fv] * (len(vs) - t0))]
                    assert core.eval_spell(mut_from_t0, t0, bw, sg).base == ref_sp.base
                if ref_sp.status == "recovered" and ref_sp.tr is not None:
                    cut = ref_sp.tr + 2
                    if cut < len(vs):
                        for fv in (9e6, -9e6):
                            mut_post = [*vs[:cut], *([fv] * (len(vs) - cut))]
                            assert core.eval_spell(mut_post, t0, bw, sg) == ref_sp

    try:
        core.eval_spell(ser["infl"], 4, 8, 1.0)
    except AssertionError as exc:
        assert "Invalid spell window" in str(exc)
    else:
        raise AssertionError("Expected eval_spell to raise AssertionError when t0 < bw")
    assert core.km_q90([]) is None


def test_payload_packer_preserves_bom_and_crlf_sha256() -> None:
    """Base64 payload packer must preserve UTF-8 BOM, CRLF, and exact SHA-256 digests."""
    core = _load_core()
    with tempfile.TemporaryDirectory() as tmp:
        src_dir = Path(tmp) / "src"
        dst_dir = Path(tmp) / "dst"
        src_dir.mkdir()
        samples = (
            b"\xef\xbb\xbfa,b\r\n1,2\r\n3,4\n",
            b'\xef\xbb\xbf{"k": "v"}\r\n',
            b"q,indeks\r\n1991Q1,0.1\r\n",
            b"\xef\xbb\xbfobservation_date,v\r\n1976-01-01,10.0\r\n",
            b"observation_date,v\n1976-01-01,20.0\r\n",
        )
        for fname, raw_bytes in zip(core.RAW_FILES, samples, strict=True):
            (src_dir / fname).write_bytes(raw_bytes)
        packed = core.pack_raw_payload_hex(src_dir)
        core.unpack_raw_payload_hex(packed, dst_dir)
        for fname in core.RAW_FILES:
            assert (dst_dir / fname).read_bytes() == (src_dir / fname).read_bytes()
            assert _sha256(dst_dir / fname) == _sha256(src_dir / fname)

        real_dst = Path(tmp) / "real_dst"
        core.unpack_raw_payload_hex(core.pack_raw_payload_hex(RAW_DIR), real_dst)
        for fname in core.RAW_FILES:
            assert _sha256(real_dst / fname) == _sha256(RAW_DIR / fname)


def test_no_forbidden_archive_or_external_references() -> None:
    """Repo scripts, tests, notebooks, manifest, and docs must stay self-contained."""
    forbidden_arsip = "kode-inti/" + "arsip"
    forbidden_ext = "Down" + "loads/paket-riset"
    forbidden_home = "/" + "home/"
    personal_home_re = re.compile(r"(^|[^a-zA-Z0-9_.-])/" + r"home/(?!<user>)[a-zA-Z0-9_-]+")

    strict_paths = [
        *sorted((REPO_ROOT / "scripts").rglob("*.py")),
        *sorted((REPO_ROOT / "scripts").rglob("*.sh")),
        *sorted((REPO_ROOT / "tests").rglob("*.py")),
        *sorted((REPO_ROOT / "notebooks").rglob("*.ipynb")),
        REPO_ROOT / "data" / "MANIFEST.json",
        REPO_ROOT / "docs" / "FEATURE_MAP.md",
    ]
    for path in strict_paths:
        txt = path.read_text(encoding="utf-8")
        assert forbidden_arsip not in txt, f"Sealed archive reference in {path.name}"
        assert forbidden_ext not in txt, f"External folder reference in {path.name}"
        assert forbidden_home not in txt, f"Personal home path in {path.name}"

    for doc_path in sorted((REPO_ROOT / "docs").rglob("*.md")):
        txt = doc_path.read_text(encoding="utf-8")
        assert personal_home_re.search(txt) is None, f"Personal home path in {doc_path.name}"
        if doc_path.name != "ROADMAP.md":
            assert forbidden_arsip not in txt, f"Sealed archive reference in {doc_path.name}"
            assert forbidden_ext not in txt, f"External folder reference in {doc_path.name}"
