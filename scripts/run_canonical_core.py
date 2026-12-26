"""Canonical deterministic core pipeline for id-macrofinancial-regimes (S1.1)."""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import math
import os
import tempfile
import zlib
from collections.abc import Sequence
from pathlib import Path
from typing import Any, NamedTuple

TOL, HP_LAM, ROLL_W, ROLL_MIN = 1e-12, 400000.0, 20, 8
BASELINES, SHOCKS = (4, 8, 12), ("1997Q3", "2008Q3", "2013Q3", "2020Q1")
EPS = (("1997Q3", "1999Q4"), ("2008Q3", "2009Q4"), ("2013Q3", "2015Q4"), ("2020Q1", "2021Q4"))
NEXT_SK = {"1997Q3": "2008Q3", "2008Q3": "2013Q3", "2013Q3": "2020Q1", "2020Q1": None}
INDS, RATES = ("infl", "pdb", "kurs", "kredit", "bunga"), ("level", "gap", "real")
CREDITS = ("locked", "flipped", "no_credit")
SIGNS = {"infl": 1.0, "pdb": -1.0, "kurs": 1.0, "kredit": -1.0, "bunga": 1.0}
RAW_FILES = (
    "data_core_1991_2025.csv", "index_1_0_parameters.json", "index_1_0_baseline.csv",
    "bis_credit_to_gdp_1976_2025.csv", "bis_credit_nominal_1976_2025.csv",
)
OUT_FILES = (
    "index_9versions_1991_2025.csv", "recovery_matrix_b14_b05_b07.csv",
    "credit_to_gdp_gap_1991_2025.csv", "canonical_summary.json",
)
B14_SPECS = (
    ("infl", "infl", "up", 1.0, "diff(4)"), ("pdb", "pdb", "down", -1.0, "diff(4)"),
    ("kurs", "kurs", "up", 1.0, "diff(1)"),
    ("kurs_cumulative", "kurs_cumulative", "up", 1.0, "cumulative_diff1"),
    ("reer", "reer", "down", -1.0, "diff(1)"), ("reer", "reer", "up", 1.0, "diff(1)"),
    ("kredit", "kredit", "down", -1.0, "diff(4)"), ("kredit", "kredit", "up", 1.0, "diff(4)"),
    ("bunga", "bunga", "up", 1.0, "level"),
    ("index_1_0_baseline", "index_1_0_baseline", "up", 1.0, "composite"),
)
REC_COLS = [
    "group", "shock", "series", "direction", "transform", "baseline_q", "baseline_value",
    "status", "first_worse_q", "recovery_q", "dur_from_shock", "dur_from_worse",
    "censored", "min_dur_shock", "crosses_next_shock", "fragile", "verdict_8q",
]
IDX_COLS = [
    "quarter", "infl", "gdp", "fx_log_change", "reer_log_change", "real_credit_yoy",
    "interest_rate_level", "rate_rm20_min8", "interest_rate_gap", "interest_rate_real",
    "index_1_0_baseline", *(f"{r}__{c}" for r in RATES for c in CREDITS),
]
GAP_COLS = [
    "quarter", "credit_to_gdp_pct", "credit_nominal_bn_idr", "implied_gdp_bn_idr",
    "hp_trend_1sided", "hp_gap_pp", "delta_20q_pp", "above_2pp", "above_10pp",
    "sign_disagree_vs_d20", "move_1q_disagree_vs_d20", "in_12q_pre_shock", "in_1997q3_1999q4",
]
f6 = "{:.6f}".format


class Spell(NamedTuple):
    status: str
    base: float
    tw: int | None
    tr: int | None
    ds: int | None
    dw: int | None
    mds: int | None


class Build(NamedTuple):
    name: str
    qs: tuple[str, ...]
    qmap: dict[str, int]
    vals: tuple[float, ...]
    stds: dict[str, float]


def parse_fred(raw: bytes, sid: str) -> tuple[list[str], list[float]]:
    mmap, qs, vs = {1: "Q1", 4: "Q2", 7: "Q3", 10: "Q4"}, [], []
    for r in list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))[1:]:
        if not r or not r[0].strip():
            continue
        yr, mo, dy = (int(p) for p in r[0].strip().split("-"))
        v = float(r[1].strip())
        if yr >= 2026 or mo not in mmap or dy != 1 or not math.isfinite(v) or v <= 0.0:
            raise AssertionError(f"Invalid FRED row in {sid}: {r}")
        qs.append(f"{yr:04d}{mmap[mo]}")
        vs.append(v)
    if qs != [f"{q // 4:04d}Q{(q % 4) + 1}" for q in range(1976 * 4, 2026 * 4)]:
        raise AssertionError(f"{sid}: expected 200 quarters 1976Q1..2025Q4")
    return qs, vs


def load_inputs(
    d: Path,
) -> tuple[list[str], dict[str, list[float]], list[str], list[float], list[float], dict[str, str]]:
    raws = {n: (d / n).read_bytes() for n in RAW_FILES}
    prm: dict[str, Any] = json.loads(raws[RAW_FILES[1]].decode("utf-8"))
    if {k: float(v) for k, v in prm["tanda"].items()} != SIGNS or prm.get(
        "sampel_parameter"
    ) != "1991Q1-2025Q4":
        raise AssertionError("Locked indicator signs or sample range mismatch")
    rows = list(csv.DictReader(io.StringIO(raws[RAW_FILES[0]].decode("utf-8"))))
    qs = [r["triwulan"].strip() for r in rows]
    exp_q = [f"{q // 4:04d}Q{(q % 4) + 1}" for q in range(1991 * 4, 2026 * 4)]
    if any(int(q[:4]) >= 2026 for q in qs) or qs != exp_q:
        raise AssertionError("Core data must cover 1991Q1..2025Q4 with zero 2026 rows")
    ser = {c: [float(r[c]) for r in rows] for c in (*INDS, "reer")}
    if any(not math.isfinite(v) for vs in ser.values() for v in vs):
        raise AssertionError("Non-finite value in core data")
    b_rows = list(csv.DictReader(io.StringIO(raws[RAW_FILES[2]].decode("utf-8"))))
    if [r["triwulan"].strip() for r in b_rows] != qs:
        raise AssertionError("Baseline quarters mismatch core data")
    ser["index_1_0_baseline"] = [float(r["indeks"]) for r in b_rows]
    if any(not math.isfinite(v) for v in ser["index_1_0_baseline"]):
        raise AssertionError("Non-finite value in baseline index")
    run = 0.0
    ser["kurs_cumulative"] = [(run := run + v) for v in ser["kurs"]]
    qr, ratio = parse_fred(raws[RAW_FILES[3]], "QIDPAM770A")
    qc, cred = parse_fred(raws[RAW_FILES[4]], "CRDQIDAPABIS")
    if qr != qc:
        raise AssertionError("BIS CSV calendars differ")
    return qs, ser, qr, ratio, cred, {n: hashlib.sha256(raws[n]).hexdigest() for n in RAW_FILES}


def trailing_gap(bunga: Sequence[float]) -> tuple[list[float | None], list[float | None]]:
    rm = [None if i + 1 < ROLL_MIN else math.fsum(c) / len(c) for i in range(len(bunga))
          for c in (bunga[max(0, i - ROLL_W + 1) : i + 1],)]
    return rm, [None if m is None else b - m for b, m in zip(bunga, rm, strict=True)]


def build_variant(
    rm: str, cm: str, cq: Sequence[str], ser: dict[str, list[float]], rr: Sequence[float | None],
) -> Build:
    keep = [i for i, v in enumerate(rr) if v is not None]
    qs, rates = tuple(cq[i] for i in keep), [v for i in keep if (v := rr[i]) is not None]
    cols = ("infl", "pdb", "kurs", "bunga") if cm == "no_credit" else INDS
    sg = {**SIGNS, **({"kredit": 1.0} if cm == "flipped" else {})}
    st = {c: (mu, math.sqrt(math.fsum((x - mu) ** 2 for x in xs) / len(xs)))
          for c in cols for xs in (rates if c == "bunga" else [ser[c][i] for i in keep],)
          for mu in (math.fsum(xs) / len(xs),)}
    w = 1.0 / len(cols)
    vals = tuple(math.fsum(
        (((rates[p] if c == "bunga" else ser[c][s]) - st[c][0]) / st[c][1]) * sg[c] * w
        for c in cols) for p, s in enumerate(keep))
    return Build(f"{rm}__{cm}", qs, {q: p for p, q in enumerate(qs)}, vals,
                 {c: st[c][1] for c in cols})


def eval_spell(vs: Sequence[float], t0: int, bw: int, sg: float) -> Spell:
    if bw <= 0 or t0 < bw or t0 >= len(vs):
        raise AssertionError(f"Invalid spell window: t0={t0}, bw={bw}, n={len(vs)}")
    n, base = len(vs), math.fsum(vs[t0 - bw : t0]) / bw
    tw = next((i for i in range(t0, min(t0 + 4, n - 1) + 1) if sg * (vs[i] - base) > TOL), None)
    if tw is None:
        return Spell("did_not_worsen", base, None, None, None, None, None)
    tr = next((i for i in range(tw + 1, n - 1)
               if sg * (vs[i] - base) <= TOL and sg * (vs[i + 1] - base) <= TOL), None)
    if tr is not None:
        return Spell("recovered", base, tw, tr, tr - t0, tr - tw, None)
    sh = 0 if (tw < n - 1 and sg * (vs[n - 1] - base) <= TOL) else 1
    return Spell("censored", base, tw, None, None, None, (n - 1) - t0 + sh)


def fragility(sps: dict[int, Spell]) -> str:
    sts = {sps[b].status for b in BASELINES}
    if len(sts) > 1:
        return "yes"
    if sts == {"recovered"}:
        ds = [d for b in BASELINES if (d := sps[b].ds) is not None]
        dw = [d for b in BASELINES if (d := sps[b].dw) is not None]
        return "yes" if (max(ds) - min(ds) > 4 or max(dw) - min(dw) > 4) else "no"
    return "no"


def km_q90(sps: Sequence[Spell]) -> int | None:
    if not sps:
        return None
    items = [(0, True) if s.status == "did_not_worsen"
             else ((s.ds, True) if s.ds is not None else ((s.mds or 1) - 1, False)) for s in sps]
    surv = 1.0
    for k in range(max(t for t, _ in items) + 1):
        nk = sum(1 for t, _ in items if t >= k)
        if nk == 0:
            break
        surv *= 1.0 - sum(1 for t, ev in items if ev and t == k) / nk
        if 1.0 - surv >= 0.90 - TOL:
            return k
    return None


def hp_one_sided(y: Sequence[float], end_i: int) -> tuple[float, float, float]:
    px, m = y[: end_i + 1], end_i + 1
    d0, d1, d2 = [1.0] * m, [0.0] * m, [0.0] * m
    for j in range(m - 2):
        d0[j], d0[j + 1], d0[j + 2] = d0[j] + HP_LAM, d0[j + 1] + 4 * HP_LAM, d0[j + 2] + HP_LAM
        d1[j], d1[j + 1], d2[j] = d1[j] - 2 * HP_LAM, d1[j + 1] - 2 * HP_LAM, d2[j] + HP_LAM
    l1, l2, dg, z = [0.0] * m, [0.0] * m, [0.0] * m, [0.0] * m
    for i in range(m):
        l2[i] = d2[i - 2] / dg[i - 2] if i >= 2 else 0.0
        s1 = (d1[i - 1] - (l2[i] * l1[i - 1] * dg[i - 2] if i >= 2 else 0.0)) if i >= 1 else 0.0
        l1[i] = s1 / dg[i - 1] if i >= 1 else 0.0
        p1, p2 = (l1[i] ** 2 * dg[i - 1] if i >= 1 else 0.0), (l2[i] ** 2 * dg[i - 2] if i >= 2
                                                               else 0.0)
        dg[i] = d0[i] - p1 - p2
        if dg[i] <= 0.0:
            raise AssertionError(f"Non-positive HP pivot at i={i}")
        z[i] = px[i] - (l1[i] * z[i - 1] if i >= 1 else 0.0) - (l2[i] * z[i - 2] if i >= 2
                                                                else 0.0)
    tau = [z[i] / dg[i] for i in range(m)]
    for i in range(m - 1, -1, -1):
        tau[i] -= (l1[i + 1] * tau[i + 1] if i + 1 < m else 0.0) + (
            l2[i + 2] * tau[i + 2] if i + 2 < m else 0.0)
    res = max(abs(
        d0[i] * tau[i] + (d1[i - 1] * tau[i - 1] if i >= 1 else 0.0)
        + (d1[i] * tau[i + 1] if i + 1 < m else 0.0) + (d2[i - 2] * tau[i - 2] if i >= 2 else 0.0)
        + (d2[i] * tau[i + 2] if i + 2 < m else 0.0) - px[i]
    ) for i in range(m))
    if res >= 1e-7:
        raise AssertionError(f"HP residual exceeded 1e-7: {res:.3e}")
    return tau[-1], px[-1] - tau[-1], res


def check_no_lookahead(
    ratio: Sequence[float], rs: int, gaps: Sequence[float], bunga: Sequence[float],
    rgaps: Sequence[float | None], ser: dict[str, list[float]], qm: dict[str, int],
) -> None:
    for off in range(len(gaps)):
        t = rs + off
        tail_r = max(4, len(ratio) - t - 1)
        for fv in (9e6, -9e6):
            mr = [*ratio[: t + 1], *([fv] * tail_r)]
            if hp_one_sided(mr, t)[1] != gaps[off]:
                raise AssertionError(f"HP look-ahead leakage at offset={off} fv={fv}")
    for i, exp in enumerate(rgaps):
        if exp is None:
            continue
        tail_b = max(4, len(bunga) - i - 1)
        for fv in (9e6, -9e6):
            mb = [*bunga[: i + 1], *([fv] * tail_b)]
            if trailing_gap(mb)[1][i] != exp:
                raise AssertionError(f"Rate gap leakage at i={i} fv={fv}")
    for sk in SHOCKS:
        t0 = qm[sk]
        for b in BASELINES:
            for col, vs in ser.items():
                sg = SIGNS.get(col, 1.0)
                ref_base = eval_spell(vs, t0, b, sg).base
                tail_s = max(4, len(vs) - t0)
                for fv in (9e6, -9e6):
                    mut = [*vs[:t0], *([fv] * tail_s)]
                    if eval_spell(mut, t0, b, sg).base != ref_base:
                        raise AssertionError(f"Baseline leakage at {sk} B={b} col={col}")


def spearman(xs: Sequence[float], ys: Sequence[float]) -> float:
    def ranks(vs: Sequence[float]) -> list[float]:
        idx, out, p = sorted(range(len(vs)), key=lambda i: vs[i]), [0.0] * len(vs), 0
        while p < len(vs):
            e = p + 1
            while e < len(vs) and vs[idx[e]] == vs[idx[p]]:
                e += 1
            for k in range(p, e):
                out[idx[k]] = 0.5 * (p + 1 + e)
            p = e
        return out
    rx, ry = ranks(xs), ranks(ys)
    mx, my = math.fsum(rx) / len(rx), math.fsum(ry) / len(ry)
    den = math.sqrt(math.fsum((x - mx) ** 2 for x in rx) * math.fsum((y - my) ** 2 for y in ry))
    return 0.0 if den == 0.0 else math.fsum(
        (x - mx) * (y - my) for x, y in zip(rx, ry, strict=True)) / den


def rec_row(
    grp: str, sk: str, sn: str, dr: str, tfm: str, b: int, sp: Spell,
    qs: Sequence[str], qm: dict[str, int], fr: str, v8: str,
) -> dict[str, str]:
    nxt, end_i = NEXT_SK[sk], sp.tr if sp.tr is not None else len(qs) - 1
    cr = "na" if (nxt is None or sp.status == "did_not_worsen") else (
        "yes" if end_i >= qm[nxt] else "no")
    return dict(zip(REC_COLS, (
        grp, sk, sn, dr, tfm, str(b), f6(sp.base), sp.status,
        "" if sp.tw is None else qs[sp.tw], "" if sp.tr is None else qs[sp.tr],
        "" if sp.ds is None else str(sp.ds), "" if sp.dw is None else str(sp.dw),
        "yes" if sp.status == "censored" else "no", "" if sp.mds is None else str(sp.mds),
        cr, fr, v8,
    ), strict=True))


def eval_variant(bld: Build) -> tuple[dict[str, Any], dict[str, dict[int, Spell]], list[str]]:
    def longer(a: Spell, b: Spell) -> str:
        if a.status == "did_not_worsen":
            return "no"
        if b.status == "did_not_worsen":
            return "yes"
        if a.ds is not None and b.ds is not None:
            return "yes" if a.ds > b.ds else "no"
        if a.mds is not None and b.ds is not None:
            return "yes" if a.mds > b.ds else "undecided"
        if a.ds is not None and b.mds is not None:
            return "no" if a.ds <= b.mds else "undecided"
        return "undecided"
    res: dict[str, Any] = {"n_obs": len(bld.qs)}
    sp_out = {sk: {b: eval_spell(bld.vals, bld.qmap[sk], b, 1.0) for b in BASELINES}
              for sk in SHOCKS}
    st: dict[str, tuple[str, float, float, dict[int, Spell]]] = {}
    for yr, sq, eq in (("1997", "1997Q3", "1999Q4"), ("2020", "2020Q1", "2021Q4")):
        si, ei, spm = bld.qmap[sq], bld.qmap[eq], sp_out[sq]
        pk = max(range(si, ei + 1), key=lambda i: (bld.vals[i], -i))
        wm = math.fsum(bld.vals[si : ei + 1]) / (ei - si + 1)
        st[yr] = (bld.qs[pk], bld.vals[pk], wm, spm)
        durs = ["did_not_worsen" if spm[b].status == "did_not_worsen" else (
            str(spm[b].ds) if spm[b].ds is not None else f">={spm[b].mds}") for b in BASELINES]
        res.update({f"peak_{yr}": bld.qs[pk], f"peak_val_{yr}": round(bld.vals[pk], 6),
                    f"mean_{yr}": round(wm, 6), f"fragile_{yr}": fragility(spm),
                    f"rec_{yr}_4_8_12": "/".join(durs)})
    (p97, v97, m97, s97), (p20, v20, m20, s20) = st["1997"], st["2020"]
    k4 = "yes" if ((s97[8].ds or 0) > 12 or (s97[8].mds or 0) > 12) else (
        "undecided" if s97[8].status == "censored" else "no")
    ch = [longer(s97[b], s20[b]) for b in BASELINES]
    k6 = "yes" if all(c == "yes" for c in ch) else ("no" if any(c == "no" for c in ch)
                                                     else "undecided")
    top = [bld.qs[i] for i in sorted(
        range(bld.qmap["2003Q1"], len(bld.qs)), key=lambda i: (-bld.vals[i], i))[:10]]
    res["conclusions"] = {"K1": "yes" if v97 > v20 else "no", "K2": "yes" if m97 > m20 else "no",
                          "K3a": "yes" if p97 == "1998Q3" else "no",
                          "K3b": "yes" if p20 == "2020Q2" else "no",
                          "K4": k4, "K5": "yes" if s20[8].status == "censored" else "no", "K6": k6}
    return res, sp_out, top


def run_canonical_pipeline(data_dir: Path, out_dir: Path) -> dict[str, Any]:
    cq, ser, qa, ratio, cred, in_h = load_inputs(data_dir)
    qm, (rm20, rgap) = {q: i for i, q in enumerate(cq)}, trailing_gap(ser["bunga"])
    rmap: dict[str, list[float | None]] = {
        "level": [float(v) for v in ser["bunga"]], "gap": rgap,
        "real": [b - inf for b, inf in zip(ser["bunga"], ser["infl"], strict=True)],
    }
    blds = {(r, c): build_variant(r, c, cq, ser, rmap[r]) for r in RATES for c in CREDITS}
    bb = blds[("level", "locked")]
    rdiff = max(abs(a - b) for a, b in zip(bb.vals, ser["index_1_0_baseline"], strict=True))
    if rdiff > 0.00005 + TOL:
        raise AssertionError(f"Baseline index rounding diff exceeded: {rdiff}")
    rs = qa.index("1991Q1")
    hp = [hp_one_sided(ratio, i) for i in range(rs, len(qa))]
    tr_r, gp_r, max_r = [x[0] for x in hp], [x[1] for x in hp], max(x[2] for x in hp)
    check_no_lookahead(ratio, rs, gp_r, ser["bunga"], rgap, ser, qm)
    imap = {k: dict(zip(b.qs, b.vals, strict=True)) for k, b in blds.items()}
    idx_rows = [dict(zip(IDX_COLS, (
        q, *(f6(ser[c][i]) for c in ("infl", "pdb", "kurs", "reer", "kredit", "bunga")),
        "" if (m := rm20[i]) is None else f6(m), "" if (g := rgap[i]) is None else f6(g),
        f6(ser["bunga"][i] - ser["infl"][i]), f6(ser["index_1_0_baseline"][i]),
        *("" if q not in imap[(r, c)] else f6(imap[(r, c)][q]) for r in RATES for c in CREDITS),
    ), strict=True)) for i, q in enumerate(cq)]
    eps = {i for s, e in EPS for i in range(qm[s], qm[e] + 1)}
    plit = [i for i in range(12, len(cq)) if i not in eps]
    pcln = [i for i in plit if i + 6 < len(cq) and not any(
        qm[s] - 4 <= i <= qm[s] - 1 for s in SHOCKS)]
    pstr = [i for i in pcln if all(j not in eps for j in range(i - 8, i))]
    rec_rows, vc = [], {"ordinary": 0, "unusual": 0, "undecided": 0}
    for sn, col, dr, sg, tfm in B14_SPECS:
        q90s = [km_q90([eval_spell(ser[col], i, 8, sg) for i in p]) for p in (pstr, pcln, plit)]
        for sk in SHOCKS:
            spb = {b: eval_spell(ser[col], qm[sk], b, sg) for b in BASELINES}
            fr = fragility(spb)
            for b in BASELINES:
                v8 = ""
                if b == 8:
                    s8 = spb[8]
                    pvs = ["ordinary" if s8.status == "did_not_worsen" else (
                        "undecided" if q is None else (
                            ("ordinary" if s8.ds <= q else "unusual") if s8.ds is not None
                            else ("unusual" if (s8.mds or 0) > q else "undecided"))) for q in q90s]
                    v8 = pvs[0] if pvs[0] == pvs[1] == pvs[2] else "undecided"
                    vc[v8] += 1
                rec_rows.append(rec_row("b14_indicator", sk, sn, dr, tfm, b, spb[b], cq, qm,
                                        fr, v8))
    b_info, _, b_top = eval_variant(bb)
    grid9: list[dict[str, Any]] = []
    for r in RATES:
        for c in CREDITS:
            bld = blds[(r, c)]
            inf, spm, t10 = eval_variant(bld)
            sp_c = spearman([imap[("level", "locked")][q] for q in bld.qs], bld.vals)
            inf.update({"name": bld.name, "rate_mode": r, "credit_mode": c, "top10_2003": t10,
                        "top10_2003_overlap": len(set(b_top) & set(t10)),
                        "spearman_vs_level_locked": round(sp_c, 6)})
            grid9.append(inf)
            for sk in SHOCKS:
                fr = fragility(spm[sk])
                for b in BASELINES:
                    rec_rows.append(rec_row("grid_9version", sk, bld.name, "up", "composite",
                                            b, spm[sk][b], bld.qs, bld.qmap, fr, ""))
    pre = {s: set(range(qm[s] - 12, qm[s])) for s in SHOCKS}
    all_p, d20 = set().union(*pre.values()), [ratio[rs + i] - ratio[rs + i - 20]
                                              for i in range(len(cq))]
    gap_rows = [dict(zip(GAP_COLS, (
        q, f6(ratio[rs + i]), f6(cred[rs + i]), f6(100.0 * cred[rs + i] / ratio[rs + i]),
        f6(tr_r[i]), f6(gp_r[i]), f6(d20[i]), "yes" if gp_r[i] > 2.0 else "no",
        "yes" if gp_r[i] > 10.0 else "no",
        "yes" if ((0 if abs(gp_r[i]) <= TOL else (1 if gp_r[i] > 0 else -1))
                  != (0 if abs(d20[i]) <= TOL else (1 if d20[i] > 0 else -1))) else "no",
        "" if i == 0 else ("yes" if (gp_r[i] - gp_r[i - 1]) * (d20[i] - d20[i - 1]) < 0 else "no"),
        ";".join(s for s in SHOCKS if i in pre[s]), "yes" if "1997Q3" <= q <= "1999Q4" else "no",
    ), strict=True)) for i, q in enumerate(cq)]
    pre_g, non_g = [gp_r[i] for i in sorted(all_p)], [gp_r[i] for i in range(len(cq))
                                                      if i not in all_p]
    ia, ib = qa.index("1997Q2"), qa.index("1998Q2")
    ra, rb, ca, cb = ratio[ia], ratio[ib], cred[ia], cred[ib]
    ya, yb, lm = 100.0 * ca / ra, 100.0 * cb / rb, (rb - ra) / (math.log(rb) - math.log(ra))
    gm = {g["name"]: g for g in grid9}
    lc = {c: gm[f"level__{c}"] for c in CREDITS}
    b05_c = {cid: {**{c: str(vals_fn(lc[c])) for c in CREDITS}, "holds_all_3": "yes" if all(
        str(vals_fn(lc[c])) == "yes" for c in CREDITS) else "no"} for cid, vals_fn in (
        ("C1", lambda g: g["conclusions"]["K1"]), ("C2", lambda g: g["conclusions"]["K2"]),
        ("C3a", lambda g: g["conclusions"]["K3a"]), ("C3b", lambda g: g["conclusions"]["K3b"]),
        ("C4", lambda g: g["conclusions"]["K4"]), ("C5", lambda g: g["conclusions"]["K5"]),
        ("C6", lambda g: g["conclusions"]["K6"]),
        ("C7", lambda g: "yes" if g["fragile_1997"] == g["fragile_2020"] == "no" else "no"),
        ("C8", lambda g: "yes" if g["top10_2003_overlap"] >= 8 else "no"),
    )}
    r3 = {r: gm[f"{r}__locked"]["conclusions"] for r in RATES}
    chg = [k for k in ("K2", "K3a", "K3b", "K4", "K5", "K6") if len({r3[r][k] for r in RATES}) > 1]
    rl, gdp98 = blds[("real", "locked")], ser["pdb"][qm["1998Q2"]]
    csv_map: dict[str, str] = {}
    for fn, cols, rows in ((OUT_FILES[0], IDX_COLS, idx_rows), (OUT_FILES[1], REC_COLS, rec_rows),
                           (OUT_FILES[2], GAP_COLS, gap_rows)):
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        csv_map[fn] = buf.getvalue()
    sm: dict[str, Any] = {
        "schema_version": 1, "input_hashes": in_h, "no_lookahead_guard": "PASS",
        "no_lookahead_scope": (
            "one_sided_hp_gap_trailing_20q_rate_gap_and_pre_shock_baselines_causal; "
            "composite_zscores_full_sample_1991_2025_ddof0"
        ),
        "zscore_standardization_scope": "full_sample_1991_2025",
        "zero_2026_rows": True, "max_rounding_diff_vs_baseline": round(rdiff, 6),
        "max_hp_linear_residual": max_r,
        "b14_summary": {"pool_counts": {"literal": len(plit), "clean": len(pcln),
                                        "strict_8": len(pstr)},
                        "verdict_counts_8q": vc,
                        "rows_indicator": sum(r["group"] == "b14_indicator" for r in rec_rows),
                        "locked_1997_4_8_12": b_info["rec_1997_4_8_12"],
                        "locked_2020_4_8_12": b_info["rec_2020_4_8_12"]},
        "b05_summary": {
            "disagree_sign_count": sum(r["sign_disagree_vs_d20"] == "yes" for r in gap_rows),
            "disagree_move_count": sum(r["move_1q_disagree_vs_d20"] == "yes" for r in gap_rows),
            "basel_pre_shock_gt2_share": round(sum(v > 2.0 for v in pre_g) / len(pre_g), 4),
            "basel_non_pre_gt2_share": round(sum(v > 2.0 for v in non_g) / len(non_g), 4),
            "basel_pre_shock_gt10_share": round(sum(v > 10.0 for v in pre_g) / len(pre_g), 4),
            "basel_non_pre_gt10_share": round(sum(v > 10.0 for v in non_g) / len(non_g), 4),
            "decomp_1997q2_1998q2": {
                "ratio_start": round(ra, 4), "ratio_end": round(rb, 4),
                "delta_pp": round(rb - ra, 4), "lmdi_credit_pp": round(lm * math.log(cb / ca), 4),
                "lmdi_gdp_pp": round(-lm * math.log(yb / ya), 4),
                "log_real_gdp_yoy_pct": round(gdp98, 4),
                "approx_real_gdp_pct": round((math.exp(gdp98 / 100.0) - 1.0) * 100.0, 4)},
            "conclusions_by_credit": b05_c,
            "conclusions_hold_all_3": {k: v["holds_all_3"] for k, v in b05_c.items()},
        },
        "b07_summary": {"verdict": "same" if not chg else "changes", "changed_conclusions": chg,
                        "by_rate": r3, "net_infl_coef_per_1pp": round(
                            0.2 / rl.stds["infl"] - 0.2 / rl.stds["bunga"], 6)},
        "grid_9versions": grid9,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    out_h, bh = {}, hashlib.sha256()
    for fn in OUT_FILES[:3]:
        raw = csv_map[fn].encode("utf-8")
        (out_dir / fn).write_bytes(raw)
        out_h[fn] = hashlib.sha256(raw).hexdigest()
        bh.update(raw)
    sm["output_hashes"] = dict(out_h)
    stxt = json.dumps(sm, indent=2, sort_keys=True) + "\n"
    raw_s = stxt.encode("utf-8")
    (out_dir / OUT_FILES[3]).write_bytes(raw_s)
    out_h[OUT_FILES[3]] = hashlib.sha256(raw_s).hexdigest()
    bh.update(raw_s)
    return {"files": {**csv_map, OUT_FILES[3]: stxt}, "output_hashes": out_h,
            "bundle_sha256": bh.hexdigest(), "summary": sm}


def pack_raw_payload_hex(data_dir: Path) -> str:
    payload = {
        n: base64.b64encode((data_dir / n).read_bytes()).decode("ascii") for n in RAW_FILES
    }
    return zlib.compress(json.dumps(payload, sort_keys=True).encode("ascii"), level=9).hex()


def unpack_raw_payload_hex(payload_hex: str, target_dir: Path) -> Path:
    raw_json = zlib.decompress(bytes.fromhex(payload_hex.strip())).decode("ascii")
    bundle: dict[str, str] = json.loads(raw_json)
    target_dir.mkdir(parents=True, exist_ok=True)
    for n in RAW_FILES:
        (target_dir / n).write_bytes(base64.b64decode(bundle[n].encode("ascii")))
    return target_dir


def main() -> int:
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    ap = argparse.ArgumentParser(description="Run canonical S1.1 macrofinancial pipeline.")
    ap.add_argument("--data-dir", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--payload-hex", type=str, default="")
    ap.add_argument("--emit-files", action="store_true")
    args = ap.parse_args()
    if args.payload_hex:
        with tempfile.TemporaryDirectory() as tmp:
            od = Path("/content/s11_out") if Path("/content").is_dir() else Path(tmp) / "out"
            raw_d = unpack_raw_payload_hex(args.payload_hex, Path(tmp) / "r")
            res = run_canonical_pipeline(raw_d, od)
    else:
        root = Path(__file__).resolve().parents[1]
        res = run_canonical_pipeline(args.data_dir or root / "data" / "raw",
                                     args.out_dir or root / "data" / "processed")
    if args.emit_files or args.payload_hex:
        for fn in OUT_FILES:
            print(f"===BEGIN_FILE:{fn}===\n{res['files'][fn]}===END_FILE:{fn}===")
    ih, oh, sm = res["summary"]["input_hashes"], res["output_hashes"], res["summary"]
    pairs = (("INPUT_SHA256_CORE", ih[RAW_FILES[0]]), ("INPUT_SHA256_PARAM", ih[RAW_FILES[1]]),
             ("INPUT_SHA256_BASE", ih[RAW_FILES[2]]), ("INPUT_SHA256_QIDPAM", ih[RAW_FILES[3]]),
             ("INPUT_SHA256_CRDQID", ih[RAW_FILES[4]]), ("OUT_SHA256_INDEX9", oh[OUT_FILES[0]]),
             ("OUT_SHA256_RECOVERY", oh[OUT_FILES[1]]), ("OUT_SHA256_HPGAP", oh[OUT_FILES[2]]),
             ("OUT_SHA256_SUMMARY", oh[OUT_FILES[3]]), ("OUT_SHA256_BUNDLE", res["bundle_sha256"]),
             ("NO_LOOKAHEAD_GUARD", sm["no_lookahead_guard"]),
             ("ZERO_2026_ROWS", str(sm["zero_2026_rows"]).lower()),
             ("B07_VERDICT", sm["b07_summary"]["verdict"]))
    for k, v in pairs:
        print(f"{k}={v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
