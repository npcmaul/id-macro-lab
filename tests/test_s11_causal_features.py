"""S1.1 contract, quarantine, no-lookahead, synthetic math, and twin-receipt tests."""

from __future__ import annotations

import base64
import csv
import hashlib
import importlib.util
import json
import math
import re
import sys
from datetime import date, datetime
from pathlib import Path
from types import ModuleType
from typing import Any
from zoneinfo import ZoneInfo

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = REPO_ROOT / "data" / "raw"
PROC_DIR = REPO_ROOT / "data" / "processed"
RUNS_DIR = REPO_ROOT / "data" / "colab_runs"
MANIFEST_PATH = REPO_ROOT / "data" / "MANIFEST.json"
DAILY_PATH = PROC_DIR / "daily_causal_features_2000_2025.csv"
MONTHLY_PATH = PROC_DIR / "monthly_emp_features_2000_2025.csv"
SUMMARY_PATH = PROC_DIR / "s11_data_summary.json"
CUTOFF = "2025-12-31"
DATE_GE_2026_RE = re.compile(r"(?<![0-9])202[6-9]-\d{2}-\d{2}(?![0-9])")


def _load_mod(name: str, rel: str) -> ModuleType:
    path = REPO_ROOT / rel
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


FETCH_MOD = _load_mod("fetch_market_macro", "scripts/fetch_market_macro.py")
FEAT_MOD = _load_mod("build_causal_features", "scripts/build_causal_features.py")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_smap() -> dict[str, list[tuple[str, float]]]:
    return {k: FEAT_MOD._load_series_csv(RAW_DIR / f"{k}.csv") for k in FEAT_MOD.RAW_KEYS}


def test_zero_2026_dates_and_manifest_parity() -> None:
    """Enforce zero >= 2026 dates in raw/processed data and MANIFEST SHA-256 parity."""
    manifest: dict[str, Any] = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["cutoff_inclusive"] == CUTOFF
    assert manifest["max_date_le_2025"] is True
    assert manifest["zero_2026_rows"] is True

    files_meta: dict[str, dict[str, Any]] = manifest["files"]
    assert len(files_meta) == 9
    for rel, meta in files_meta.items():
        p = REPO_ROOT / rel
        assert p.is_file(), f"Missing manifest file: {rel}"
        assert _sha256(p) == meta["sha256"], f"SHA mismatch for {rel}"
        assert p.stat().st_size == meta["bytes"], f"Byte size mismatch for {rel}"
        if rel.endswith(".csv"):
            assert meta["max_date_le_2025"] is True
            assert meta["max_date"] <= CUTOFF
            with p.open(encoding="utf-8", newline="") as fh:
                rows = list(csv.reader(fh))[1:]
            assert len(rows) == meta["rows"]
            assert rows[0][0] == meta["min_date"]
            assert rows[-1][0] == meta["max_date"]

    for csv_path in (*sorted(RAW_DIR.glob("*.csv")), DAILY_PATH, MONTHLY_PATH):
        text = csv_path.read_text(encoding="utf-8")
        assert DATE_GE_2026_RE.search(text) is None, f"Post-2025 date leaked in {csv_path.name}"
        with csv_path.open(encoding="utf-8", newline="") as fh:
            reader = csv.reader(fh)
            next(reader)
            for row in reader:
                assert row[0] <= CUTOFF, f"Row date > {CUTOFF} in {csv_path.name}: {row[0]}"

    for jp in (MANIFEST_PATH, RAW_DIR / "s11_fetch_meta.json", SUMMARY_PATH):
        txt = jp.read_text(encoding="utf-8")
        assert DATE_GE_2026_RE.search(txt) is None, f"Post-2025 date in {jp.name}"


def test_daily_and_monthly_counterfactual_no_lookahead() -> None:
    """Mutating raw rows after t0 (+9e6/-9e6) leaves causal features <= t0 bit-identical."""
    base_map = _load_smap()
    base_daily = FEAT_MOD.build_daily_features(base_map)
    t0 = "2020-01-31"
    causal_cols = [c for c in FEAT_MOD.DAILY_COLS if not c.startswith("y_")]

    for sign, mag in (("pos", 9e6), ("neg", -9e6)):
        mut = {
            k: [(d, v + mag if d > t0 else v) for d, v in s]
            for k, s in base_map.items()
        }
        # Keep prices positive for log checks on -9e6 mutation
        if sign == "neg":
            mut = {
                k: [(d, v * 0.01 if d > t0 else v) for d, v in s]
                for k, s in base_map.items()
            }
        mut_daily = FEAT_MOD.build_daily_features(mut)
        for rb, rm in zip(base_daily, mut_daily, strict=True):
            if rb["date"] <= t0:
                for col in causal_cols:
                    assert rb[col] == rm[col], f"Leakage ({sign}) in {col} at {rb['date']}"

    # Monthly publication-lag boundary checks: mutating 2020-01-01 must NOT touch earlier months
    mut_id10 = {
        k: [(d, v + 9e6 if (k == "id10y_m" and d == "2020-01-01") else v) for d, v in s]
        for k, s in base_map.items()
    }
    id10_res = FEAT_MOD.build_daily_features(mut_id10)
    feb_seen = False
    for rb, rm in zip(base_daily, id10_res, strict=True):
        if rb["date"] < "2020-02-01":
            assert rb["id10y_m_lag1"] == rm["id10y_m_lag1"]
            assert rb["id_us_spread_10y"] == rm["id_us_spread_10y"]
        elif "2020-02-01" <= rb["date"] < "2020-03-01":
            feb_seen = True
            assert rb["id10y_m_lag1"] != rm["id10y_m_lag1"]
    assert feb_seen

    mut_res = {
        k: [
            (d, v + 9e6 if (k in ("id_reserves_m", "id_cpi_m") and d == "2020-01-01") else v)
            for d, v in s
        ]
        for k, s in base_map.items()
    }
    res_out = FEAT_MOD.build_daily_features(mut_res)
    mar_seen = False
    for rb, rm in zip(base_daily, res_out, strict=True):
        if rb["date"] < "2020-03-01":
            assert rb["id_reserves_yoy_lag2"] == rm["id_reserves_yoy_lag2"]
            assert rb["id_cpi_yoy_lag2"] == rm["id_cpi_yoy_lag2"]
        elif "2020-03-01" <= rb["date"] < "2020-04-01":
            mar_seen = True
            assert rb["id_reserves_yoy_lag2"] != rm["id_reserves_yoy_lag2"]
            assert rb["id_cpi_yoy_lag2"] != rm["id_cpi_yoy_lag2"]
    assert mar_seen

    # Monthly expanding EMP counterfactual check (mutate strictly after 2020-01-31)
    base_m = FEAT_MOD.build_monthly_emp(base_map)
    m_causal = [c for c in FEAT_MOD.MONTHLY_COLS if c != "y_emp_next_gt_q85"]
    mut_m_map = {
        k: [(d, v * 50.0 if d > "2020-01-31" else v) for d, v in s]
        for k, s in base_map.items()
    }
    mut_m = FEAT_MOD.build_monthly_emp(mut_m_map)
    for rb, rm in zip(base_m, mut_m, strict=True):
        if rb["month"] <= "2020-01-01":
            for col in m_causal:
                assert rb[col] == rm[col], f"Monthly EMP leak in {col} at {rb['month']}"


def test_synthetic_targets_and_emp_math() -> None:
    """Verify exact forward return/drawdown targets and causal expanding EMP math."""
    # Construct 65 consecutive dates starting 2020-01-01
    dates = [f"2020-{(i // 28) + 1:02d}-{(i % 28) + 1:02d}" for i in range(65)]
    fx_px = [100.0 for _ in range(65)]
    fx_px[20] = 100.0 * math.exp(0.04)  # +4.0% > 3.0%
    fx_px[60] = 100.0 * math.exp(0.06)  # +6.0% > 5.0%
    ih_px = [100.0 for _ in range(65)]
    ih_px[0] = 100.0
    ih_px[10] = 94.0  # -6.0% within (0, 20] -> < -5.0%
    ih_px[40] = 88.0  # -12.0% within (0, 60] -> < -10.0%
    fx_t = FEAT_MOD._forward_fx_targets(list(zip(dates, fx_px, strict=True)))
    ih_t = FEAT_MOD._forward_dd_targets(list(zip(dates, ih_px, strict=True)))

    assert abs(fx_t[dates[0]]["y_fx_20d"] - 4.0) < 1e-9
    assert abs(fx_t[dates[0]]["y_fx_60d"] - 6.0) < 1e-9
    assert fx_t[dates[0]]["y_fx_20d_gt3"] == 1.0
    assert fx_t[dates[0]]["y_fx_60d_gt5"] == 1.0
    assert fx_t[dates[50]]["y_fx_20d"] is None

    assert abs(ih_t[dates[0]]["y_ihsg_dd_20d"] - (-6.0)) < 1e-9
    assert abs(ih_t[dates[0]]["y_ihsg_dd_60d"] - (-12.0)) < 1e-9
    assert ih_t[dates[0]]["y_ihsg_dd_20d_lt_m5"] == 1.0
    assert ih_t[dates[0]]["y_ihsg_dd_60d_lt_m10"] == 1.0

    # Verify _expanding_z_prev strictly excludes current month
    seq: list[float | None] = [float(i % 3 + 1) for i in range(13)]
    seq[12] = 999.0
    z = FEAT_MOD._expanding_z_prev(seq, min_p=12)
    assert all(v is None for v in z[:12])
    prev = [float(x) for x in seq[:12] if x is not None]
    mu = sum(prev) / 12.0
    sd = math.sqrt(sum((x - mu) ** 2 for x in prev) / 12.0)
    assert abs(z[12] - (999.0 - mu) / sd) < 1e-12


def test_unpack_rejects_path_traversal(tmp_path: Path) -> None:
    """Both unpack_log helpers must refuse path traversal and unexpected paths."""
    b64 = base64.b64encode(b"x").decode("ascii")
    bad_log_1 = tmp_path / "bad1.log"
    bad_log_1.write_text(
        f"===BEGIN_FILE:../evil.csv===\n{b64}\n===END_FILE:../evil.csv===\n",
        encoding="utf-8",
    )
    bad_log_3 = tmp_path / "bad3.log"
    bad_log_3.write_text(
        f"===BEGIN_FILE:../evil.csv===\n{b64}\n===END_FILE:../evil.csv===\n"
        f"===BEGIN_FILE:{FEAT_MOD.OUT_MONTHLY}===\n{b64}\n===END_FILE:{FEAT_MOD.OUT_MONTHLY}===\n"
        f"===BEGIN_FILE:{FEAT_MOD.OUT_SUMMARY}===\n{b64}\n===END_FILE:{FEAT_MOD.OUT_SUMMARY}===\n",
        encoding="utf-8",
    )
    for mod, log_p in ((FETCH_MOD, bad_log_1), (FEAT_MOD, bad_log_3)):
        try:
            mod.unpack_log(log_p, tmp_path / "out")
        except ValueError as exc:
            assert "unsafe" in str(exc).lower()
        else:
            raise AssertionError(f"Expected {mod.__name__}.unpack_log to reject path traversal")


def test_raw_daily_hygiene_and_usdidr_sanity() -> None:
    """Enforce zero weekend dates across daily CSVs and clean ECB USD/IDR series."""
    manifest: dict[str, Any] = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    fx_meta = manifest["files"]["data/raw/usdidr_d.csv"]
    assert fx_meta["source"] == "ecb"
    assert fx_meta["series_id"] == "EXR/D.IDR+USD.EUR.SP00.A"
    assert manifest["files"]["data/raw/ihsg_d.csv"]["exchange_timezone"] == "Asia/Jakarta"
    assert manifest["files"]["data/raw/eido_d.csv"]["exchange_timezone"] == "America/New_York"

    for key in ("usdidr_d", "ihsg_d", "eido_d", "vix_d", "us10y_d"):
        series = FEAT_MOD._load_series_csv(RAW_DIR / f"{key}.csv")
        weekends = [d for d, _ in series if date.fromisoformat(d).weekday() >= 5]
        assert not weekends, f"Weekend dates found in {key}: {weekends[:5]}"

    fx_2000 = [
        (d, v) for d, v in FEAT_MOD._load_series_csv(RAW_DIR / "usdidr_d.csv")
        if "2000-01-01" <= d <= CUTOFF
    ]
    assert fx_2000, "Empty usdidr_d slice on 2000-2025"
    for d, v in fx_2000:
        assert 6000.0 <= v <= 20000.0, f"Out-of-range USD/IDR at {d}: {v}"
    for i in range(1, len(fx_2000)):
        d_cur, v_cur = fx_2000[i]
        _, v_prv = fx_2000[i - 1]
        lr = abs(math.log(v_cur / v_prv))
        assert lr <= 0.15, f"Extreme single-day FX jump at {d_cur}: {lr:.4f}"

    with MONTHLY_PATH.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        m_rows = list(reader)
    assert len(m_rows) == 312
    missing_fx_m = [r["month"] for r in m_rows if not r["usdidr_m"].strip()]
    assert not missing_fx_m, f"Missing usdidr_m months: {missing_fx_m}"


def test_parsers_exchange_tz_and_ecb_cross_rate() -> None:
    """Verify Yahoo exchange-timezone conversion and ECB USD/IDR cross-rate math."""
    ts_sun_bst_midnight = int(datetime(2020, 6, 7, 23, 0, tzinfo=ZoneInfo("UTC")).timestamp())
    ts_post_cutoff = int(datetime(2026, 1, 2, 2, 0, tzinfo=ZoneInfo("UTC")).timestamp())
    payload = json.dumps({
        "chart": {
            "result": [{
                "meta": {"exchangeTimezoneName": "Europe/London"},
                "timestamp": [ts_sun_bst_midnight, ts_post_cutoff],
                "indicators": {"quote": [{"close": [14000.0, 15000.0]}]},
            }]
        }
    }).encode("utf-8")
    y_rows, y_drop, tz_name = FETCH_MOD.parse_yahoo_chart(payload, CUTOFF)
    assert tz_name == "Europe/London"
    assert y_rows == [("2020-06-08", 14000.0)]
    assert y_drop == 1

    ecb_csv = (
        b"TIME_PERIOD,CURRENCY,OBS_VALUE\n"
        b"2020-06-08,IDR,16000.0\n"
        b"2020-06-08,USD,1.125\n"
        b"2020-06-09,IDR,16100.0\n"
        b"2026-01-02,IDR,18000.0\n"
        b"2026-01-02,USD,1.10\n"
    )
    e_rows, e_drop = FETCH_MOD.parse_ecb_usdidr_csv(ecb_csv, CUTOFF)
    assert len(e_rows) == 1
    assert e_rows[0][0] == "2020-06-08"
    assert abs(e_rows[0][1] - (16000.0 / 1.125)) < 1e-9
    assert e_drop == 1


def test_strict_us_close_timezone_causality() -> None:
    """Mutating US-close series at d >= t0 must leave US/spread features <= t0 bit-identical."""
    base_map = _load_smap()
    base_daily = FEAT_MOD.build_daily_features(base_map)
    t0 = "2020-03-16"
    us_keys = {"vix_d", "us10y_d", "eido_d"}
    us_cols = (
        "vix_level", "vix_chg_5d", "vix_chg_20d", "vix_pct_60d",
        "us10y_level", "us10y_chg_20d_bps", "us10y_chg_60d_bps",
        "eido_close", "eido_ret_20d", "eido_rv_20d", "eido_dd_60d",
        "id_us_spread_10y",
    )

    for sign, is_add, factor in (("pos", True, 9e6), ("neg", False, 0.01)):
        mut = {
            k: [
                (d, (v + factor if is_add else v * factor) if (k in us_keys and d >= t0) else v)
                for d, v in s
            ]
            for k, s in base_map.items()
        }
        mut_daily = FEAT_MOD.build_daily_features(mut)
        for rb, rm in zip(base_daily, mut_daily, strict=True):
            if rb["date"] <= t0:
                for col in us_cols:
                    assert rb[col] == rm[col], (
                        f"US-close leakage ({sign}) in {col} at {rb['date']}"
                    )

    row_2020_03_16 = next(r for r in base_daily if r["date"] == "2020-03-16")
    assert row_2020_03_16["vix_level"] is not None
    assert abs(float(row_2020_03_16["vix_level"]) - 57.83) < 1e-6
    assert abs(float(row_2020_03_16["vix_level"]) - 82.69) > 1.0


def test_twin_colab_receipts_and_summary_hash_parity() -> None:
    """Verify bit-identical twin Colab CPU receipts (all 4 digests) and summary parity."""
    summary: dict[str, Any] = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    assert summary["schema_version"] == 1
    assert summary["zero_2026_rows"] is True
    assert summary["cutoff_inclusive"] == CUTOFF
    assert "timestamp" not in json.dumps(summary).lower()

    assert summary["output_hashes"] == {
        FEAT_MOD.OUT_DAILY: _sha256(DAILY_PATH),
        FEAT_MOD.OUT_MONTHLY: _sha256(MONTHLY_PATH),
    }
    for rel, exp_sha in summary["input_hashes"].items():
        assert _sha256(REPO_ROOT / rel) == exp_sha, f"Summary input hash mismatch for {rel}"

    fetch_sha = _sha256(REPO_ROOT / "scripts" / "fetch_market_macro.py")
    build_sha = _sha256(REPO_ROOT / "scripts" / "build_causal_features.py")
    receipts = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(RUNS_DIR.glob("*.json"))]

    fetch_rcpts = [
        r for r in receipts
        if r["script_path"] == "scripts/fetch_market_macro.py"
        and r["script_sha256"] == fetch_sha
        and r["exit_code"] == 0
        and r["active_assignments_after"] == 0
    ]
    assert len(fetch_rcpts) >= 1

    build_rcpts = [
        r for r in receipts
        if r["script_path"] == "scripts/build_causal_features.py"
        and r["script_sha256"] == build_sha
        and r["exit_code"] == 0
        and r["active_assignments_after"] == 0
    ]
    assert len(build_rcpts) >= 2, "Need at least 2 independent Colab CPU receipts"
    timestamps = {r["timestamp_utc"] for r in build_rcpts}
    assert len(timestamps) >= 2, "Twin receipts must have distinct timestamps"

    digests_by_key: dict[str, set[str]] = {}
    for r in build_rcpts:
        tail = str(r.get("log_tail", ""))
        for k in ("DAILY", "MONTHLY", "SUMMARY", "BUNDLE"):
            m = re.search(rf"OUT_SHA256_{k}=([0-9a-f]{{64}})", tail)
            assert m is not None, f"Missing OUT_SHA256_{k} in receipt {r['timestamp_utc']}"
            digests_by_key.setdefault(k, set()).add(m.group(1))
    for k, vals in digests_by_key.items():
        assert len(vals) == 1, f"Non-identical OUT_SHA256_{k} across twin receipts: {vals}"
    assert next(iter(digests_by_key["DAILY"])) == _sha256(DAILY_PATH)
    assert next(iter(digests_by_key["MONTHLY"])) == _sha256(MONTHLY_PATH)
    assert next(iter(digests_by_key["SUMMARY"])) == _sha256(SUMMARY_PATH)
    written_map = {
        FEAT_MOD.OUT_DAILY: _sha256(DAILY_PATH),
        FEAT_MOD.OUT_MONTHLY: _sha256(MONTHLY_PATH),
        FEAT_MOD.OUT_SUMMARY: _sha256(SUMMARY_PATH),
    }
    exp_bundle = hashlib.sha256(json.dumps(written_map, sort_keys=True).encode("utf-8")).hexdigest()
    assert next(iter(digests_by_key["BUNDLE"])) == exp_bundle
