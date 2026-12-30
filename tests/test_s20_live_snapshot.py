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
