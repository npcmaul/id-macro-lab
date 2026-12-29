"""S1.3a compute engine: B06 external benchmarks + A29 causal real-rate check.

Locked rules: research/pre_reg_s13_b06_a29.md (with Amendment A3).
Self-contained for Google Colab CPU execution via scripts/run_on_colab.sh.
Zero p-values, zero >= 2026 rows, strictly causal recursive AR(1).
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import math
import os
import re
import tempfile
import zlib
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

TOL = 1e-12
THRESH = 0.30
MIN_N = 40
INDS = ("infl", "pdb", "kurs", "kredit", "bunga")
CREDITS = ("locked", "flipped", "no_credit")
SIGNS = {"infl": 1.0, "pdb": -1.0, "kurs": 1.0, "kredit": -1.0, "bunga": 1.0}
PEAK_BAND = frozenset({"2005Q4", "2006Q1", "2006Q2", "2006Q3"})
INPUT_FILES = (
    "data_core_1991_2025.csv",
    "index_1_0_baseline.csv",
    "s13_benchmarks_1991_2025.csv",
    "s13_inflation_forecasts_1991_2025.csv",
    "s13_cpi_history_1980_2025.csv",
    "s13_fetch_meta.json",
)
OUT_FILES = (
    "b06_external_benchmarks.csv",
    "a29_exante_real_rate.csv",
    "s13_summary.json",
)
B06_COLS = (
    "benchmark", "source_flag", "status", "window_full", "n_full", "r_full",
    "window_ex_afc", "n_ex_afc", "r_ex_afc", "samples_identical",
    "overlap_dropped", "r_lo_full", "r_lo_ex_afc", "plain_pass",
    "independent_pass", "note",
)
A29_COLS = (
    "variant", "credit_mode", "status", "n_obs", "window",
    "net_infl_coef_per_1pp", "mean_ar1_beta", "rec_2020_status",
    "rec_2020_8q", "rec_2020_min_dur", "peak_1997", "peak_2020",
    "mean_1997", "mean_2020", "k2_mean97_gt_20", "k3a_peak_1998q3",
    "k3b_peak_2020q2", "top10_overlap_2005q4_2006q3", "top10_overlap_level_locked",
    "top10_2003",
)
f6 = "{:.6f}".format


def qshift(q: str, k: int) -> str:
    idx = int(q[:4]) * 4 + int(q[5]) - 1 + k
    return f"{idx // 4:04d}Q{idx % 4 + 1}"


def pearson(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    if len(xs) != len(ys) or len(xs) < 2:
        return None
    mx = math.fsum(xs) / len(xs)
    my = math.fsum(ys) / len(ys)
    vx = math.fsum((x - mx) ** 2 for x in xs)
    vy = math.fsum((y - my) ** 2 for y in ys)
    if vx <= TOL or vy <= TOL:
        return None
    return math.fsum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / math.sqrt(vx * vy)


def build_composite(
    qs: Sequence[str],
    ser: Mapping[str, Sequence[float]],
    cols: Sequence[str],
    signs: Mapping[str, float],
    rates_override: Sequence[float] | None = None,
) -> tuple[list[float], dict[str, float]]:
    n = len(qs)
    zmat: dict[str, list[float]] = {}
    stds: dict[str, float] = {}
    for c in cols:
        xs = list(rates_override) if (c == "bunga" and rates_override is not None) else list(ser[c])
        mu = math.fsum(xs) / n
        sd = math.sqrt(math.fsum((x - mu) ** 2 for x in xs) / n)
        stds[c] = sd
        zmat[c] = [(x - mu) / sd for x in xs]
    w = 1.0 / len(cols)
    vals = [math.fsum(zmat[c][i] * signs[c] * w for c in cols) for i in range(n)]
    return vals, stds


def eval_spell_8q(vs: Sequence[float], t0: int) -> tuple[str, int | None, int | None]:
    bw = 8
    n = len(vs)
    base = math.fsum(vs[t0 - bw : t0]) / bw
    tw = next((i for i in range(t0, min(t0 + 4, n - 1) + 1) if vs[i] - base > TOL), None)
    if tw is None:
        return "did_not_worsen", None, None
    tr = next(
        (
            i for i in range(tw + 1, n - 1)
            if vs[i] - base <= TOL and vs[i + 1] - base <= TOL
        ),
        None,
    )
    if tr is not None:
        return "recovered", tr - t0, None
    sh = 0 if (tw < n - 1 and vs[n - 1] - base <= TOL) else 1
    return "censored", None, (n - 1) - t0 + sh


def recursive_ar1(
    cpi_yoy_by_q: dict[str, float], target_qs: Sequence[str],
) -> tuple[list[float], list[float], int]:
    all_qs = sorted(cpi_yoy_by_q)
    fcsts: list[float] = []
    betas: list[float] = []
    burn_in = 0
    for t in target_qs:
        pairs = [
            (cpi_yoy_by_q[p], cpi_yoy_by_q[s])
            for s in all_qs
            if s <= t and (p := qshift(s, -4)) in cpi_yoy_by_q
        ]
        if len(pairs) < 12:
            burn_in += 1
        xs = [a for a, _ in pairs]
        ys = [b for _, b in pairs]
        mx = math.fsum(xs) / len(xs)
        my = math.fsum(ys) / len(ys)
        sxx = math.fsum((x - mx) ** 2 for x in xs)
        beta = 0.0 if sxx <= TOL else math.fsum(
            (x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)
        ) / sxx
        alpha = my - beta * mx
        fcsts.append(alpha + beta * cpi_yoy_by_q[t])
        betas.append(beta)
    return fcsts, betas, burn_in


def check_no_lookahead_ar1(
    cpi_yoy_by_q: dict[str, float], target_qs: Sequence[str], ref_fcsts: Sequence[float],
) -> None:
    for idx in (0, 28, 70, 116, len(target_qs) - 2):
        tq = target_qs[idx]
        for fv in (9e6, -9e6):
            mut = {k: (fv if k > tq else v) for k, v in cpi_yoy_by_q.items()}
            mf, _, _ = recursive_ar1(mut, target_qs[: idx + 1])
            if mf[idx] != ref_fcsts[idx]:
                raise AssertionError(f"AR(1) look-ahead leak at {tq} fv={fv}")


def run_b06(
    qs: Sequence[str],
    base_idx: Sequence[float],
    ser: dict[str, list[float]],
    bench_rows: Sequence[dict[str, str]],
    meta: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    idx_drop_kurs, _ = build_composite(qs, ser, ("infl", "pdb", "kredit", "bunga"), SIGNS)
    idx_drop_bunga, _ = build_composite(qs, ser, ("infl", "pdb", "kurs", "kredit"), SIGNS)
    bmap = {r["quarter"]: r for r in bench_rows}
    rows: list[dict[str, Any]] = []

    def eval_bench(
        name: str, src_flag: str, vals_opt: Sequence[float | None],
        lo_vals: Sequence[float], overlap_col: str, blocked_note: str = "",
    ) -> dict[str, Any]:
        if blocked_note:
            return {
                "benchmark": name, "source_flag": src_flag, "status": "BLOCKED",
                "window_full": "", "n_full": 0, "r_full": "",
                "window_ex_afc": "", "n_ex_afc": 0, "r_ex_afc": "",
                "samples_identical": "na", "overlap_dropped": overlap_col,
                "r_lo_full": "", "r_lo_ex_afc": "",
                "plain_pass": "no", "independent_pass": "no", "note": blocked_note,
            }
        full_i = [i for i, v in enumerate(vals_opt) if v is not None]
        ex_i = [i for i in full_i if not ("1997Q3" <= qs[i] <= "1999Q4")]
        if len(full_i) < MIN_N or len(ex_i) < MIN_N:
            return {
                "benchmark": name, "source_flag": src_flag, "status": "UNTESTABLE",
                "window_full": f"{qs[full_i[0]]}-{qs[full_i[-1]]}" if full_i else "",
                "n_full": len(full_i), "r_full": "", "window_ex_afc": "",
                "n_ex_afc": len(ex_i), "r_ex_afc": "", "samples_identical": "na",
                "overlap_dropped": overlap_col, "r_lo_full": "", "r_lo_ex_afc": "",
                "plain_pass": "no", "independent_pass": "no", "note": f"N < {MIN_N}",
            }
        vf: list[float] = [v for i in full_i if (v := vals_opt[i]) is not None]
        ve: list[float] = [v for i in ex_i if (v := vals_opt[i]) is not None]
        rf = pearson([base_idx[i] for i in full_i], vf)
        re_ = pearson([base_idx[i] for i in ex_i], ve)
        rlf = pearson([lo_vals[i] for i in full_i], vf)
        rle = pearson([lo_vals[i] for i in ex_i], ve)
        same = full_i == ex_i
        ok_plain = (rf is not None and re_ is not None and rf >= THRESH and re_ >= THRESH)
        ok_ind = (
            ok_plain and rlf is not None and rle is not None
            and rlf >= THRESH and rle >= THRESH
        )
        status = "UNTESTABLE" if (rf is None or re_ is None) else "OK"
        note = "mechanical overlap" if (ok_plain and not ok_ind) else (
            "full==ex_afc" if same else ""
        )
        return {
            "benchmark": name, "source_flag": src_flag, "status": status,
            "window_full": f"{qs[full_i[0]]}-{qs[full_i[-1]]}", "n_full": len(full_i),
            "r_full": "" if rf is None else f6(rf),
            "window_ex_afc": f"{qs[ex_i[0]]}-{qs[ex_i[-1]]}", "n_ex_afc": len(ex_i),
            "r_ex_afc": "" if re_ is None else f6(re_),
            "samples_identical": "yes" if same else "no",
            "overlap_dropped": overlap_col,
            "r_lo_full": "" if rlf is None else f6(rlf),
            "r_lo_ex_afc": "" if rle is None else f6(rle),
            "plain_pass": "yes" if ok_plain else "no",
            "independent_pass": "yes" if ok_ind else "no",
            "note": note,
        }

    fx_vals = [float(bmap[q]["fx_rv"]) if bmap[q]["fx_rv"] else None for q in qs]
    rows.append(eval_bench(
        "fx_rv", str(meta.get("fx_rv_source", "unknown")), fx_vals, idx_drop_kurs, "kurs",
    ))
    bs_vals = [float(bmap[q]["bond_spread"]) if bmap[q]["bond_spread"] else None for q in qs]
    bs_note = (
        "" if any(v is not None for v in bs_vals)
        else "FRED IRLTLT01IDM156N HTTP 404 (no proxy substituted per Amendment A3)"
    )
    rows.append(eval_bench(
        "bond_spread", "fred_IRLTLT01IDM156N_minus_GS10", bs_vals, idx_drop_bunga, "bunga", bs_note,
    ))
    lv_ok = int(meta.get("lv_raw_rows_count", 0)) > 0
    cd_vals = [float(bmap[q]["crisis_dummy"]) for q in qs]
    cd_note = "" if lv_ok else (
        "Candidate LV 2020 CSV URLs HTTP 404 (not hardcoded per Amendment A3)"
    )
    rows.append(eval_bench(
        "crisis_dummy", "laeven_valencia_2020", cd_vals, base_idx, "none", cd_note,
    ))
    plain_n = sum(1 for r in rows if r["plain_pass"] == "yes")
    ind_n = sum(1 for r in rows if r["independent_pass"] == "yes")
    upgrade = ind_n >= 2
    summary = {
        "threshold": THRESH,
        "attempt_number": 2,
        "stop_rule_final": not upgrade,
        "plain_passes": plain_n,
        "independent_passes": ind_n,
        "upgrade_allowed": upgrade,
        "label_verdict": (
            "upgrade_eligible" if upgrade else "Macro Conditions Index (permanent)"
        ),
        "fx_rv_source": str(meta.get("fx_rv_source", "unknown")),
        "benchmarks": rows,
    }
    return rows, summary


def eval_a29_variant(
    variant: str,
    cm: str,
    qs: Sequence[str],
    ser: dict[str, list[float]],
    rates: Sequence[float],
    drop_infl: bool,
    beta_mean: float | None,
    infl_mode: str,
    lvl_top10: set[str],
) -> dict[str, Any]:
    cols = [c for c in INDS if not (drop_infl and c == "infl") and not (
        cm == "no_credit" and c == "kredit"
    )]
    sg = {**SIGNS, **({"kredit": 1.0} if cm == "flipped" else {})}
    vals, stds = build_composite(qs, ser, cols, sg, rates_override=rates)
    w = 1.0 / len(cols)
    if infl_mode == "direct_plus_ar1":
        b = beta_mean if beta_mean is not None else 0.0
        net_coef = w / stds["infl"] - (w / stds["bunga"]) * b
    elif infl_mode == "no_infl_expost":
        net_coef = -w / stds["bunga"]
    elif infl_mode == "expost":
        net_coef = w / stds["infl"] - w / stds["bunga"]
    else:
        net_coef = w / stds["infl"]
    qm = {q: i for i, q in enumerate(qs)}
    st20, d20, md20 = eval_spell_8q(vals, qm["2020Q1"])
    i97s, i97e = qm["1997Q3"], qm["1999Q4"]
    i20s, i20e = qm["2020Q1"], qm["2021Q4"]
    p97 = qs[max(range(i97s, i97e + 1), key=lambda i: (vals[i], -i))]
    p20 = qs[max(range(i20s, i20e + 1), key=lambda i: (vals[i], -i))]
    m97 = math.fsum(vals[i97s : i97e + 1]) / (i97e - i97s + 1)
    m20 = math.fsum(vals[i20s : i20e + 1]) / (i20e - i20s + 1)
    t10 = [qs[i] for i in sorted(
        range(qm["2003Q1"], len(qs)), key=lambda i: (-vals[i], i)
    )[:10]]
    return {
        "variant": variant, "credit_mode": cm, "status": "OK", "n_obs": len(qs),
        "window": f"{qs[0]}-{qs[-1]}", "net_infl_coef_per_1pp": f6(net_coef),
        "mean_ar1_beta": "" if beta_mean is None else f6(beta_mean),
        "rec_2020_status": st20, "rec_2020_8q": "" if d20 is None else str(d20),
        "rec_2020_min_dur": "" if md20 is None else str(md20),
        "peak_1997": p97, "peak_2020": p20, "mean_1997": f6(m97), "mean_2020": f6(m20),
        "k2_mean97_gt_20": "yes" if m97 > m20 else "no",
        "k3a_peak_1998q3": "yes" if p97 == "1998Q3" else "no",
        "k3b_peak_2020q2": "yes" if p20 == "2020Q2" else "no",
        "top10_overlap_2005q4_2006q3": len(set(t10) & PEAK_BAND),
        "top10_overlap_level_locked": len(set(t10) & lvl_top10),
        "top10_2003": ";".join(t10),
    }


def run_a29(
    qs: Sequence[str],
    ser: dict[str, list[float]],
    cpi_hist: dict[str, float],
    fcst_rows: Sequence[dict[str, str]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    lvl_vals, _ = build_composite(qs, ser, INDS, SIGNS)
    qm = {q: i for i, q in enumerate(qs)}
    lvl_top10 = {qs[i] for i in sorted(
        range(qm["2003Q1"], len(qs)), key=lambda i: (-lvl_vals[i], i)
    )[:10]}
    ar1_fcst, ar1_betas, burn_in = recursive_ar1(cpi_hist, qs)
    check_no_lookahead_ar1(cpi_hist, qs, ar1_fcst)
    ar1_rr = [b - e for b, e in zip(ser["bunga"], ar1_fcst, strict=True)]
    beta_mean = math.fsum(ar1_betas) / len(ar1_betas)
    expost_rr = [b - inf for b, inf in zip(ser["bunga"], ser["infl"], strict=True)]
    rows: list[dict[str, Any]] = []
    for cm in CREDITS:
        rows.append(eval_a29_variant(
            "exante_ar1", cm, qs, ser, ar1_rr, False, beta_mean, "direct_plus_ar1", lvl_top10,
        ))
    for cm in CREDITS:
        rows.append(eval_a29_variant(
            "no_infl_4ind", cm, qs, ser, expost_rr, True, None, "no_infl_expost", lvl_top10,
        ))
    weo_covered = sum(1 for r in fcst_rows if r.get("weo_cpi_fcst", "").strip())
    for cm in CREDITS:
        rows.append({
            "variant": "weo_forecast", "credit_mode": cm, "status": "BLOCKED",
            "n_obs": weo_covered, "window": "", "net_infl_coef_per_1pp": "",
            "mean_ar1_beta": "", "rec_2020_status": "", "rec_2020_8q": "",
            "rec_2020_min_dur": "", "peak_1997": "", "peak_2020": "",
            "mean_1997": "", "mean_2020": "", "k2_mean97_gt_20": "",
            "k3a_peak_1998q3": "", "k3b_peak_2020q2": "",
            "top10_overlap_2005q4_2006q3": "", "top10_overlap_level_locked": "",
            "top10_2003": "",
        })
    # Oracle upper bound (NOT a result): infl_{t+4} perfect foresight, 1991Q1-2024Q4
    oq = qs[:-4]
    oser = {c: ser[c][:-4] for c in INDS}
    orr = [ser["bunga"][i] - ser["infl"][i + 4] for i in range(len(oq))]
    oracle = eval_a29_variant(
        "oracle_infl_t_plus_4", "locked", oq, oser, orr, False, None, "exogenous_fcst", lvl_top10,
    )
    oracle["label"] = "oracle upper bound (NOT a result)"

    locked_ok = [r for r in rows if r["credit_mode"] == "locked" and r["status"] == "OK"]
    n_pos_coef = sum(1 for r in locked_ok if float(r["net_infl_coef_per_1pp"]) >= 0.0)
    n_k22_diff = sum(
        1 for r in locked_ok
        if r["rec_2020_status"] != "recovered" or abs(int(r["rec_2020_8q"]) - 9) > 2
    )
    safe_breaks = [
        {"variant": r["variant"], "credit_mode": r["credit_mode"], "key": k, "value": r[col]}
        for r in rows if r["status"] == "OK"
        for k, col in (
            ("K2", "k2_mean97_gt_20"),
            ("K3a", "k3a_peak_1998q3"),
            ("K3b", "k3b_peak_2020q2"),
        )
        if r[col] != "yes"
    ]
    summary = {
        "available_causal_variants": [r["variant"] for r in locked_ok],
        "unavailable_variants": ["weo_forecast"] if weo_covered < MIN_N else [],
        "ar1_burn_in_quarters_post_1991": burn_in,
        "ar1_mean_beta": round(beta_mean, 6),
        "no_lookahead_ar1_guard": "PASS",
        "reading_rule_1_reversal": "resolved" if n_pos_coef >= 2 else "unresolved",
        "reading_rule_1_count": f"{n_pos_coef}/{len(locked_ok)}",
        "reading_rule_2_k22": (
            "specification artifact" if n_k22_diff >= 2 else "9Q survives causal checks"
        ),
        "reading_rule_2_count": f"{n_k22_diff}/{len(locked_ok)}",
        "safe_core_breaks": safe_breaks,
        "oracle_upper_bound": oracle,
        "variants": rows,
    }
    return rows, summary


def run_pipeline(data_dir: Path, out_dir: Path) -> dict[str, Any]:
    core_rows = list(csv.DictReader(io.StringIO(
        (data_dir / "data_core_1991_2025.csv").read_text(encoding="utf-8")
    )))
    qs = [r["triwulan"].strip() for r in core_rows]
    if any(int(q[:4]) >= 2026 for q in qs):
        raise AssertionError("2026 row detected in core data")
    ser = {c: [float(r[c]) for r in core_rows] for c in INDS}
    base_rows = list(csv.DictReader(io.StringIO(
        (data_dir / "index_1_0_baseline.csv").read_text(encoding="utf-8")
    )))
    base_idx = [float(r["indeks"]) for r in base_rows]
    bench_rows = list(csv.DictReader(io.StringIO(
        (data_dir / "s13_benchmarks_1991_2025.csv").read_text(encoding="utf-8")
    )))
    fcst_rows = list(csv.DictReader(io.StringIO(
        (data_dir / "s13_inflation_forecasts_1991_2025.csv").read_text(encoding="utf-8")
    )))
    cpi_rows = list(csv.DictReader(io.StringIO(
        (data_dir / "s13_cpi_history_1980_2025.csv").read_text(encoding="utf-8")
    )))
    cpi_hist = {
        r["quarter"].strip(): float(r["cpi_yoy"])
        for r in cpi_rows if r["cpi_yoy"].strip() and int(r["quarter"][:4]) < 2026
    }
    meta: dict[str, Any] = json.loads(
        (data_dir / "s13_fetch_meta.json").read_text(encoding="utf-8")
    )
    b06_rows, b06_sm = run_b06(qs, base_idx, ser, bench_rows, meta)
    a29_rows, a29_sm = run_a29(qs, ser, cpi_hist, fcst_rows)
    csv_map: dict[str, str] = {}
    for fn, cols, rlist in (
        (OUT_FILES[0], B06_COLS, b06_rows),
        (OUT_FILES[1], A29_COLS, a29_rows),
    ):
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rlist)
        csv_map[fn] = buf.getvalue()
    in_h = {
        n: hashlib.sha256((data_dir / n).read_bytes()).hexdigest() for n in INPUT_FILES
    }
    sm: dict[str, Any] = {
        "schema_version": 1,
        "amendment": "A3",
        "zero_2026_rows": True,
        "no_p_values": True,
        "input_hashes": in_h,
        "b06": b06_sm,
        "a29": a29_sm,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    out_h: dict[str, str] = {}
    bh = hashlib.sha256()
    for fn in OUT_FILES[:2]:
        raw = csv_map[fn].encode("utf-8")
        (out_dir / fn).write_bytes(raw)
        out_h[fn] = hashlib.sha256(raw).hexdigest()
        bh.update(raw)
    sm["output_hashes"] = dict(out_h)
    stxt = json.dumps(sm, indent=2, sort_keys=True) + "\n"
    raw_s = stxt.encode("utf-8")
    (out_dir / OUT_FILES[2]).write_bytes(raw_s)
    out_h[OUT_FILES[2]] = hashlib.sha256(raw_s).hexdigest()
    bh.update(raw_s)
    return {
        "files": {**csv_map, OUT_FILES[2]: stxt},
        "output_hashes": out_h,
        "bundle_sha256": bh.hexdigest(),
        "summary": sm,
    }


def pack_payload_hex(data_dir: Path) -> str:
    payload = {
        n: base64.b64encode((data_dir / n).read_bytes()).decode("ascii") for n in INPUT_FILES
    }
    return zlib.compress(json.dumps(payload, sort_keys=True).encode("ascii"), level=9).hex()


def unpack_payload_hex(payload_hex: str, target_dir: Path) -> Path:
    bundle: dict[str, str] = json.loads(
        zlib.decompress(bytes.fromhex(payload_hex.strip())).decode("ascii")
    )
    target_dir.mkdir(parents=True, exist_ok=True)
    for n in INPUT_FILES:
        (target_dir / n).write_bytes(base64.b64decode(bundle[n].encode("ascii")))
    return target_dir


def unpack_log(log_path: Path, out_dir: Path) -> None:
    txt = log_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    pairs = re.findall(r"===BEGIN_FILE:(\S+)===\n(.*?)===END_FILE:\1===", txt, re.S)
    assert pairs, "No BEGIN_FILE blocks found in log"
    out_dir.mkdir(parents=True, exist_ok=True)
    for fn, body in pairs:
        assert fn in OUT_FILES, f"Unexpected file in log: {fn}"
        (out_dir / fn).write_bytes(body.encode("utf-8"))
        print(f"UNPACKED {fn} sha256={hashlib.sha256(body.encode('utf-8')).hexdigest()[:16]}")


def main(argv: Sequence[str] | None = None) -> int:
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    ap = argparse.ArgumentParser(description="Run S1.3a B06 + A29 pipeline.")
    ap.add_argument("--data-dir", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--payload-hex", type=str, default="")
    ap.add_argument("--pack-payload", action="store_true")
    ap.add_argument("--unpack-log", type=Path, default=None)
    ap.add_argument("--emit-files", action="store_true")
    args = ap.parse_args(argv)
    if args.pack_payload:
        root = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
        print(pack_payload_hex(args.data_dir or root / "data" / "raw"))
        return 0
    if args.unpack_log is not None:
        root = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
        unpack_log(args.unpack_log, args.out_dir or root / "data" / "processed")
        return 0
    if args.payload_hex:
        with tempfile.TemporaryDirectory() as tmp:
            od = Path("/content/s13_out") if Path("/content").is_dir() else Path(tmp) / "out"
            raw_d = unpack_payload_hex(args.payload_hex, Path(tmp) / "r")
            res = run_pipeline(raw_d, od)
    else:
        root = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
        res = run_pipeline(
            args.data_dir or root / "data" / "raw",
            args.out_dir or root / "data" / "processed",
        )
    if args.emit_files or args.payload_hex:
        for fn in OUT_FILES:
            print(f"===BEGIN_FILE:{fn}===\n{res['files'][fn]}===END_FILE:{fn}===")
    oh = res["output_hashes"]
    sm = res["summary"]
    for k, v in (
        ("OUT_SHA256_B06", oh[OUT_FILES[0]]),
        ("OUT_SHA256_A29", oh[OUT_FILES[1]]),
        ("OUT_SHA256_SUMMARY", oh[OUT_FILES[2]]),
        ("OUT_SHA256_BUNDLE", res["bundle_sha256"]),
        ("ZERO_2026_ROWS", str(sm["zero_2026_rows"]).lower()),
        ("B06_LABEL", sm["b06"]["label_verdict"]),
        ("A29_REVERSAL", sm["a29"]["reading_rule_1_reversal"]),
        ("A29_K22", sm["a29"]["reading_rule_2_k22"]),
    ):
        print(f"{k}={v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
