"""S2.0 isolated live risk snapshot schema, honesty, parity, and security tests."""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import math
import re
import sys
from datetime import date
from pathlib import Path
from types import ModuleType
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SNAP_PATH = REPO_ROOT / "data" / "live" / "risk_snapshot.json"
SUMMARY_PATH = REPO_ROOT / "data" / "processed" / "walkforward_summary.json"
RUNS_DIR = REPO_ROOT / "data" / "colab_runs"
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
KILLED_KEYS = {
    "fx_q95_60d",
    "ihsg_q05_60d",
    "fx_prob_60d_gt5",
    "ihsg_prob_60d_lt_m10",
    "emp_prob_next_gt_q85",
}


def _load_mod(name: str, rel: str) -> ModuleType:
    path = REPO_ROOT / rel
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


LIVE_MOD = _load_mod("build_live_risk_snapshot", "scripts/build_live_risk_snapshot.py")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _assert_no_nonfinite(obj: Any) -> None:
    if isinstance(obj, float):
        assert math.isfinite(obj), f"Non-finite float found: {obj}"
    elif isinstance(obj, dict):
        for v in obj.values():
            _assert_no_nonfinite(v)
    elif isinstance(obj, list):
        for v in obj:
            _assert_no_nonfinite(v)


def test_snapshot_schema_size_freshness_and_no_nonfinite() -> None:
    """Snapshot JSON must be schema v1, <500 KB, valid as_of_date, and strictly finite."""
    raw = SNAP_PATH.read_bytes()
    assert 10_000 < len(raw) < 500_000, f"Unexpected snapshot size: {len(raw)} bytes"
    snap: dict[str, Any] = json.loads(raw.decode("utf-8"))
    _assert_no_nonfinite(snap)
    assert snap["schema_version"] == 1
    assert ISO_DATE_RE.match(snap["as_of_date"])
    assert snap["data_freshness"]["as_of_date"] == snap["as_of_date"]
    assert len(snap["data_freshness"]["sources"]) == 8
    for key, meta in snap["data_freshness"]["sources"].items():
        assert meta["status"] == "OK", f"Source {key} not OK"
        assert ISO_DATE_RE.match(meta["latest_date"])
    # Omit volatile runtime timestamps for twin-run determinism
    assert "generated_at" not in snap and "timestamp" not in json.dumps(snap).lower()

    for asset, px_col, src_key in (("usd_idr", "spot", "usdidr_d"), ("ihsg", "close", "ihsg_d")):
        block = snap[asset]
        assert ISO_DATE_RE.match(block["as_of_date"])
        assert block["as_of_date"] == snap["data_freshness"]["sources"][src_key]["latest_date"]
        assert block["risk_tier"] in ("Calm", "Watch", "High")
        assert block["band_1in20_20d_level"] > 0.0
        assert block["band_1in10_20d_level"] > 0.0
        if asset == "usd_idr":
            assert block["band_1in20_20d_level"] >= block["band_1in10_20d_level"]
        else:
            assert block["band_1in20_20d_level"] <= block["band_1in10_20d_level"]
        assert block["series"]["columns"] == [
            "date", px_col, "band_1in10", "band_1in20",
            "band_1in20_pct", "prob_tail_pct", "exp_macro_band",
        ]
        rows = block["series"]["rows"]
        assert len(rows) > 1500
        assert rows[0][0] >= "2005-01-01"
        assert rows[-1][0] == block["as_of_date"]
        assert all(len(r) == 7 for r in rows)
        if asset == "usd_idr":
            assert all(r[3] >= r[2] for r in rows)
        else:
            assert all(r[3] <= r[2] for r in rows)


def test_honesty_guardrails_emp_overlays_and_killed_claims() -> None:
    """EMP must be history-only, overlays marked experimental/non-sig, killed targets excluded."""
    snap: dict[str, Any] = json.loads(SNAP_PATH.read_text(encoding="utf-8"))

    emp = snap["emp_context"]
    assert emp["is_forecast"] is False
    assert "history" in emp["disclosure"].lower() or "historical" in emp["disclosure"].lower()
    assert "forecast" not in emp or "prob" not in json.dumps(emp).lower()
    assert len(emp["series"]) >= 300
    assert emp["latest_regime"] in ("Calm", "Elevated", "High Defense")

    ov = snap["experimental_overlays"]
    assert set(ov.keys()) == {"fx_20d_extreme_macro", "ihsg_60d_drawdown_macro"}
    for name, item in ov.items():
        assert item["is_experimental"] is True, f"{name} missing is_experimental=True"
        assert item["dm_p_lt_005"] is False, f"{name} must declare dm_p_lt_005=False"
        assert "not statistically significant" in item["disclosure"].lower()

    # Zero killed-target forecast payloads on live risk cards / overlays
    active_keys = {
        *(m["task_key"] for m in snap["proof_ledger"]["models"]),
        *(v["task_key"] for v in ov.values()),
    }
    assert KILLED_KEYS.isdisjoint(active_keys)
    killed_keys = {k["task_key"] for k in snap["killed_claims"]}
    assert killed_keys == KILLED_KEYS


def test_proof_ledger_exact_parity_with_s12_summary() -> None:
    """Proof ledger and killed_claims must match sealed walkforward_summary.json exactly."""
    snap: dict[str, Any] = json.loads(SNAP_PATH.read_text(encoding="utf-8"))
    summary: dict[str, Any] = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    pl = snap["proof_ledger"]
    assert pl["eval_cutoff"] == summary["cutoff_inclusive"]
    assert pl["max_oos_date"] == summary["max_oos_date"]
    assert pl["counts_primary_13"] == summary["counts_primary_13"]

    for m in pl["models"]:
        t = summary["tasks"][m["task_key"]]
        assert m["n_oos"] == t["n_oos"]
        assert m["best_baseline"] == t["best_baseline"]
        assert m["dm_p_lt_005"] is False
        if t["kind"] == "q":
            exp_sk = round(t["best_baseline_skill_vs_b1"] * 100, 2)
            assert abs(m["bl_skill_vs_b1_pct"] - exp_sk) < 0.011
            assert abs(
                m["bl_observed_tail_pct"]
                - round(t["observed_tail_rate"][t["best_baseline"]] * 100, 2)
            ) < 0.011
        else:
            assert m["events"] == t["events"]
            assert abs(m["bl_auroc"] - round(t["auroc"][t["best_baseline"]], 3)) < 0.0011


def test_unpack_log_rejects_path_traversal(tmp_path: Path) -> None:
    """unpack_log must refuse path traversal and unexpected output paths."""
    b64 = base64.b64encode(b"{}").decode("ascii")
    bad_log = tmp_path / "bad_s20.log"
    bad_log.write_text(
        f"===BEGIN_FILE:../evil.json===\n{b64}\n===END_FILE:../evil.json===\n",
        encoding="utf-8",
    )
    try:
        LIVE_MOD.unpack_log(bad_log, tmp_path / "out")
    except ValueError as exc:
        assert "unsafe" in str(exc).lower()
    else:
        raise AssertionError("Expected build_live_risk_snapshot.unpack_log to reject traversal")


def test_twin_colab_receipts_snapshot_sha_parity() -> None:
    """Verify bit-identical twin Colab CPU receipts matching risk_snapshot.json on disk."""
    script_sha = _sha256(REPO_ROOT / "scripts" / "build_live_risk_snapshot.py")
    receipts = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(RUNS_DIR.glob("*.json"))]
    live_rcpts = [
        r for r in receipts
        if r["script_path"] == "scripts/build_live_risk_snapshot.py"
        and r["script_sha256"] == script_sha
        and r["exit_code"] == 0
        and r["active_assignments_after"] == 0
    ]
    assert len(live_rcpts) >= 2, "Need at least 2 independent S2.0 Colab CPU receipts"
    assert len({r["timestamp_utc"] for r in live_rcpts}) >= 2

    digests: dict[str, set[str]] = {}
    for r in live_rcpts:
        tail = str(r.get("log_tail", ""))
        for k in ("SNAPSHOT", "BUNDLE"):
            m = re.search(rf"OUT_SHA256_{k}=([0-9a-f]{{64}})", tail)
            assert m is not None, f"Missing OUT_SHA256_{k} in receipt {r['timestamp_utc']}"
            digests.setdefault(k, set()).add(m.group(1))
    assert len(digests["SNAPSHOT"]) == 1
    assert len(digests["BUNDLE"]) == 1
    disk_sha = _sha256(SNAP_PATH)
    assert next(iter(digests["SNAPSHOT"])) == disk_sha
    exp_bundle = hashlib.sha256(
        json.dumps({LIVE_MOD.OUT_SNAPSHOT: disk_sha}, sort_keys=True).encode("utf-8")
    ).hexdigest()
    assert next(iter(digests["BUNDLE"])) == exp_bundle


def test_forward_fan_and_terminal_distribution() -> None:
    """Both assets must carry causal 21-step forward_fan and 16-bin terminal_distribution."""
    raw = SNAP_PATH.read_bytes()
    assert len(raw) < 400_000, f"Snapshot exceeds 400 KB target: {len(raw)} bytes"
    snap: dict[str, Any] = json.loads(raw.decode("utf-8"))
    lvl_keys = ("p05", "p10", "p25", "p50", "p75", "p90", "p95")
    pct_keys = ("p05_pct", "p10_pct", "p50_pct", "p90_pct", "p95_pct")

    for asset in ("usd_idr", "ihsg"):
        block = snap[asset]
        assert block["fan_basis"] == "close_to_close_fhs_ewma"
        fan = block["forward_fan"]
        assert len(fan) == 21
        prev_d = ""
        for idx, pt in enumerate(fan):
            assert pt["step"] == idx
            d_str = str(pt["date"])
            assert ISO_DATE_RE.match(d_str)
            assert date.fromisoformat(d_str).weekday() < 5
            if idx == 0:
                assert d_str == block["as_of_date"]
                for k in lvl_keys:
                    assert abs(pt[k] - round(block["spot"], 1)) <= 0.1
                for pk in pct_keys:
                    assert pt[pk] == 0.0
            else:
                assert d_str > prev_d
            prev_d = d_str
            vals = [float(pt[k]) for k in lvl_keys]
            assert all(math.isfinite(v) and v > 0.0 for v in vals)
            assert all(vals[j] <= vals[j + 1] for j in range(len(vals) - 1))
            for pk in pct_keys:
                assert math.isfinite(float(pt[pk]))

        dist = block["terminal_distribution"]
        assert dist["horizon_days"] == 20
        assert isinstance(dist["n_historical_paths"], int) and dist["n_historical_paths"] > 1000
        bins = dist["bins"]
        assert len(bins) == 16
        prob_sum = 0.0
        for b in bins:
            low, high, mid, prob = (
                float(b["low"]), float(b["high"]), float(b["mid"]), float(b["prob_pct"])
            )
            assert all(math.isfinite(x) for x in (low, high, mid, prob))
            assert low <= mid <= high
            assert prob >= 0.0
            prob_sum += prob
        assert 99.5 <= prob_sum <= 100.5, f"{asset} bin probabilities sum to {prob_sum}"

    # Verify exact mathematical parity on USD/IDR (close-to-close)
    fx = snap["usd_idr"]
    assert abs(fx["forward_fan"][20]["p90"] - fx["band_1in10_20d_level"]) <= 0.2
    assert abs(fx["forward_fan"][20]["p95"] - fx["band_1in20_20d_level"]) <= 0.2


def test_macro_vitals_cross_market_analogs_and_replay() -> None:
    """Verify S2.0c additive blocks: bounds, units, covid_2020 anchor, and breach causality."""
    raw = SNAP_PATH.read_bytes()
    assert len(raw) < 400_000, f"Snapshot exceeds 400 KB cap: {len(raw)} bytes"
    snap: dict[str, Any] = json.loads(raw.decode("utf-8"))

    # A. macro_vitals (discontinued id_cpi_m excluded)
    mv = snap["macro_vitals"]
    assert set(mv.keys()) == {"eido_vs_ihsg", "vix", "id_us_spread_10y", "bi_reserves"}
    assert "id_cpi_m" not in json.dumps(mv).lower()
    for sec in mv.values():
        interp = str(sec["interpretation"])
        assert 4 <= len(interp.split()) <= 14
        assert "\u2014" not in interp and "\u2013" not in interp

    ei = mv["eido_vs_ihsg"]
    assert ISO_DATE_RE.match(ei["latest_date"]) and ei["eido_close"] > 0.0
    assert ei["signal"] in ("Global selling", "Global bounce", "Aligned")
    assert abs(ei["lead_diff_pp"] - round(ei["eido_ret_5d_pct"] - ei["ihsg_ret_5d_pct"], 2)) <= 0.01

    vx = mv["vix"]
    assert ISO_DATE_RE.match(vx["latest_date"]) and 5.0 <= vx["level"] <= 100.0
    assert 0.0 <= vx["pct_252d"] <= 100.0
    assert vx["regime"] in ("Calm", "Elevated", "Stress")

    sp = mv["id_us_spread_10y"]
    assert ISO_DATE_RE.match(sp["id10y_date"]) and ISO_DATE_RE.match(sp["us10y_date"])
    assert 0.0 <= sp["spread_pct_60m"] <= 100.0
    assert abs(sp["spread_pp"] - round(sp["id10y_pct"] - sp["us10y_pct"], 2)) <= 0.01
    assert math.isfinite(sp["us10y_chg_20d_bps"])

    res = mv["bi_reserves"]
    assert re.match(r"^\d{4}-\d{2}$", res["latest_month"])
    # TRESEGIDM052N is in USD millions; dividing by 1000 yields ~140-160 USD bn
    assert 100.0 <= res["usd_bn"] <= 250.0, f"BI reserves unit sanity failed: {res['usd_bn']}"
    assert -25.0 <= res["mom_pct"] <= 25.0
    assert res["yoy_pct"] is None or math.isfinite(res["yoy_pct"])

    # B. cross_market
    cm = snap["cross_market"]
    assert cm["basis"] == "daily_simple_returns_overlapping_dates"
    assert cm["n_overlap_days"] >= 4000
    for k in ("corr_ihsg_fx_60d", "corr_ihsg_fx_252d", "corr_ihsg_fx_all"):
        assert -1.0 <= cm[k] <= 1.0
    assert isinstance(cm["interpretation"], str) and len(cm["interpretation"].split()) >= 5

    # C. crisis_analogs
    ca = snap["crisis_analogs"]
    assert set(ca.keys()) == {"ihsg", "usd_idr"}
    ep_keys = {"gfc_2008", "taper_2013", "covid_2020", "curr_2026"}
    for asset in ("ihsg", "usd_idr"):
        assert set(ca[asset].keys()) == ep_keys
        for ep in ca[asset].values():
            pts = ep["points"]
            assert 1 <= len(pts) <= 65
            assert pts[0] == [0, 100.0]
            offs = [p[0] for p in pts]
            assert all(offs[i] < offs[i + 1] for i in range(len(offs) - 1))
            assert all(math.isfinite(p[1]) and p[1] > 0.0 for p in pts)
            assert math.isfinite(ep["pct_move"])
    ih_cov = ca["ihsg"]["covid_2020"]
    assert "2020-01-01" <= ih_cov["anchor_date"] <= "2020-02-29"
    assert "2020-03-01" <= ih_cov["extreme_date"] <= "2020-12-31"
    assert -45.0 <= ih_cov["pct_move"] <= -25.0, f"Unexpected IHSG COVID move: {ih_cov['pct_move']}"
    fx_cov = ca["usd_idr"]["covid_2020"]
    assert "2020-01-01" <= fx_cov["anchor_date"] <= "2020-02-29"
    assert fx_cov["pct_move"] >= 10.0

    # D. live_2026_replay (strict breach causality)
    rep = snap["live_2026_replay"]
    assert set(rep.keys()) == {"ihsg", "usd_idr"}
    for asset in ("ihsg", "usd_idr"):
        block = rep[asset]
        rows = block["rows"]
        assert len(rows) > 100
        assert block["start_date"] == rows[0][0] >= "2026-01-01"
        assert math.isfinite(block["ytd_pct"])
        prev_d = ""
        ev_cnt = 0
        h10 = 0
        h20 = 0
        for i, r in enumerate(rows):
            assert len(r) == 7
            d_str, px, b10, b20, _exp, f20, f10 = r
            assert d_str > prev_d
            prev_d = d_str
            assert all(math.isfinite(v) and v > 0.0 for v in (px, b10, b20))
            if i + 20 < len(rows):
                assert f20 in (0, 1) and f10 in (0, 1)
                ev_cnt += 1
                h20 += f20
                h10 += f10
            else:
                assert f20 is None and f10 is None
        assert block["n_eval"] == ev_cnt and ev_cnt > 0
        assert abs(block["hit_1in10_pct"] - round(100.0 * h10 / ev_cnt, 1)) <= 0.1
        assert abs(block["hit_1in20_pct"] - round(100.0 * h20 / ev_cnt, 1)) <= 0.1
