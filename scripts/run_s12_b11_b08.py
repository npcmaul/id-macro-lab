"""S1.2a pre-registered B11 global variance share + B08 data-vintage revision tracker.

Deterministic compute only (locked rules: research/pre_reg_s12_b11_b08.md, Amendment A1):
  --payload-hex HEX    Colab CPU: deterministic B11 + B08 compute on a packed input bundle.
  --data-dir DIR       Offline deterministic compute on a repo checkout.
  --out-dir DIR        Write the 4 deterministic artifacts to DIR.
  --emit-files         Print data/processed artifacts as ===BEGIN_FILE=== blocks.
Fetch/quarantine and log unpacking live in scripts/fetch_s12_inputs.py.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import lzma
import math
import random
from bisect import bisect_left, bisect_right
from collections.abc import Sequence
from pathlib import Path
from typing import Any

CUTOFF, SEED, N_BOOT, BLOCK, NW_LAGS, WIN = "2026-01-01", 20261226, 500, 4, 4, 40
QS = tuple(f"{y}Q{q}" for y in range(1991, 2026) for q in range(1, 5))
QI = {q: i for i, q in enumerate(QS)}
RATES, CREDITS = ("level", "gap", "real"), ("locked", "flipped", "no_credit")
IDX = tuple(f"{r}__{c}" for r in RATES for c in CREDITS)
DEPS = (*IDX, "infl", "pdb", "kurs", "kredit", "bunga")
FACTORS = ("us_10y_rate", "vix_level", "global_comm_yoy", "partner_gdp_yoy")
GF_INPUTS = (*FACTORS, "us_gdp_yoy", "imf_comm_yoy")
SPECS = ("primary", "imf_commodity", "us_growth")
SPEC_SRC = {"primary": {}, "imf_commodity": {"global_comm_yoy": "imf_comm_yoy"},
            "us_growth": {"partner_gdp_yoy": "us_gdp_yoy"}}
SIGNS = {"infl": 1.0, "pdb": -1.0, "kurs": 1.0, "kredit": -1.0, "bunga": 1.0}
CRISIS = ("1997Q3", "1999Q4")
VDIR, GF_PATH = "data/vintages/v1_2026_12", "data/raw/global_factors_1991_2025.csv"
FROZEN_SUMS = ("research/paket-riset-archive/5-UNTUK-AGENT-AI/rancangan-riset/kode-inti/"
               "SHA256SUMS-25des2026")
STATIC_INPUTS = ("data/raw/data_core_1991_2025.csv", "data/raw/bis_credit_to_gdp_1976_2025.csv",
                 "data/raw/bis_credit_nominal_1976_2025.csv", GF_PATH,
                 "data/processed/index_9versions_1991_2025.csv", FROZEN_SUMS)
OUT_FILES = ("b11_global_variance_share.csv", "b11_rolling_40q_variance.csv",
             "b08_vintage_revision_ledger.csv", "s12_b11_b08_summary.json")
SH = tuple(f"shapley_{f}" for f in FACTORS)
B11_COLS = ["series", "sample", "spec", "n_obs", "r2", "adj_r2", "r2_ci_p05", "r2_ci_p50",
            "r2_ci_p95", "adj_r2_ci_p05", "adj_r2_ci_p50", "adj_r2_ci_p95", *SH,
            *(f"{p}_{f}" for p in ("beta", "hac_se", "hac_t") for f in FACTORS),
            "ar1_dep", "r2_placebo_p50", "r2_placebo_p95", "exceeds_placebo_p95",
            "r2_drop_ex_1997_99", "crisis_driven_flag"]
ROLL_COLS = ["end_quarter", "series", "start_quarter", "n_obs", "r2", "adj_r2", *SH]
LEDGER_COLS = ["series_id", "kind", "source_status", "frozen_sha256", "vintage_sha256",
               "sha_changed", "snapshot_sha256", "n_overlap_obs", "max_abs_diff",
               "max_pct_diff", "pct_basis", "drift_gt_5pct", "zero_2026_verified"]
g12, fsum, sqrt, log = "{:.12g}".format, math.fsum, math.sqrt, math.log
Row = dict[str, str]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def qof(d: str) -> str:
    return f"{d[:4]}Q{(int(d[5:7]) - 1) // 3 + 1}"


def qshift(q: str, k: int) -> str:
    n = int(q[:4]) * 4 + int(q[5]) - 1 + k
    return f"{n // 4:04d}Q{n % 4 + 1}"


def qmean(obs: list[tuple[str, float]], annual: bool = False) -> dict[str, float]:
    acc: dict[str, list[float]] = {}
    for d, v in obs:
        for q in ([f"{d[:4]}Q{k}" for k in range(1, 5)] if annual else [qof(d)]):
            acc.setdefault(q, []).append(v)
    return {q: fsum(vs) / len(vs) for q, vs in sorted(acc.items())}


def yoy(qd: dict[str, float], lag: int = 4) -> dict[str, float]:
    return {q: 100.0 * (log(v) - log(qd[p])) for q, v in qd.items()
            if (p := qshift(q, -lag)) in qd and v > 0 and qd[p] > 0}


def read_obs(text: str) -> list[tuple[str, float]]:
    out = [(r[0].strip(), float(r[1])) for r in
           list(csv.reader(io.StringIO(text.lstrip("\ufeff"))))[1:]
           if len(r) >= 2 and r[0].strip() and r[1].strip() not in ("", ".")]
    assert all(d < CUTOFF for d, _ in out), "2026+ observation reached disk"
    return out


def read_rows(text: str) -> list[Row]:
    return list(csv.DictReader(io.StringIO(text.lstrip("\ufeff"))))


def solve(a: list[list[float]], b: list[float]) -> list[float]:
    n = len(b)
    m = [[*a[i], b[i]] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        m = [[x if r == c else x - (m[r][c] / m[c][c]) * y
              for x, y in zip(m[r], m[c], strict=True)] for r in range(n)]
    return [m[i][n] / m[i][i] for i in range(n)]


def dot(u: Sequence[float], v: Sequence[float]) -> float:
    return fsum(p * q for p, q in zip(u, v, strict=True))


def ols_r2(y: Sequence[float], xs: Sequence[Sequence[float]]) -> float:
    if not xs:
        return 0.0
    ym, xm = fsum(y) / len(y), [fsum(x) / len(y) for x in xs]
    yc = [v - ym for v in y]
    xc = [[v - m for v in x] for x, m in zip(xs, xm, strict=True)]
    bet = solve([[dot(u, v) for v in xc] for u in xc], [dot(u, yc) for u in xc])
    res = [yc[t] - fsum(b * x[t] for b, x in zip(bet, xc, strict=True)) for t in range(len(y))]
    return 1.0 - dot(res, res) / dot(yc, yc)


def adj(r2: float, n: int, k: int) -> float:
    return 1.0 - (1.0 - r2) * (n - 1) / (n - k - 1)


def shapley(y: Sequence[float], xs: Sequence[Sequence[float]]) -> tuple[float, list[float]]:
    k = len(xs)
    r2s = {s: ols_r2(y, [xs[j] for j in range(k) if s >> j & 1]) for s in range(1 << k)}
    wt = {c: math.factorial(c) * math.factorial(k - c - 1) / math.factorial(k)
          for c in range(k)}
    sh = [fsum(wt[bin(s).count("1")] * (r2s[s | 1 << j] - r2s[s])
               for s in range(1 << k) if not s >> j & 1) for j in range(k)]
    return r2s[(1 << k) - 1], sh


def hac(y: Sequence[float], xs: Sequence[Sequence[float]]) -> tuple[list[float], list[float]]:
    n = len(y)
    xr = [[1.0, *(x[t] for x in xs)] for t in range(n)]
    k = len(xr[0])
    xtx = [[fsum(r[i] * r[j] for r in xr) for j in range(k)] for i in range(k)]
    beta = solve(xtx, [fsum(r[i] * v for r, v in zip(xr, y, strict=True)) for i in range(k)])
    u = [v - dot(beta, r) for r, v in zip(xr, y, strict=True)]
    s = [[fsum(u[t] ** 2 * xr[t][i] * xr[t][j] for t in range(n)) + fsum(
        (1.0 - lag / (NW_LAGS + 1)) * fsum(
            u[t] * u[t - lag] * (xr[t][i] * xr[t - lag][j] + xr[t - lag][i] * xr[t][j])
            for t in range(lag, n))
        for lag in range(1, NW_LAGS + 1)) for j in range(k)] for i in range(k)]
    inv = [solve(xtx, [1.0 if r == c else 0.0 for r in range(k)]) for c in range(k)]
    var = [fsum(fsum(inv[i][a] * s[a][b] for a in range(k)) * inv[b][i]
                for b in range(k)) for i in range(k)]
    return beta[1:], [sqrt(max(v, 0.0)) for v in var[1:]]


def pct(vs: Sequence[float], q: float) -> float:
    s, h = sorted(vs), q * (len(vs) - 1)
    lo = math.floor(h)
    return s[lo] + (h - lo) * (s[min(lo + 1, len(s) - 1)] - s[lo])


def boot(y: Sequence[float], xs: Sequence[Sequence[float]]) -> tuple[list[float], list[float]]:
    rng, n = random.Random(SEED), len(y)
    res: list[tuple[float, float]] = []
    for _ in range(N_BOOT):
        ix: list[int] = []
        while len(ix) < n:
            ix.extend(range((st := rng.randrange(n - BLOCK + 1)), st + BLOCK))
        ixn = ix[:n]
        r2 = ols_r2([y[i] for i in ixn], [[x[i] for i in ixn] for x in xs])
        res.append((r2, adj(r2, n, len(xs))))
    return [r[0] for r in res], [r[1] for r in res]


def design(dep: dict[str, float | None], gf: dict[str, list[float | None]], qs: Sequence[str],
           ) -> tuple[list[str], list[float], list[list[float]]]:
    keep = [q for q in qs if dep.get(q) is not None and all(gf[f][QI[q]] is not None
                                                            for f in FACTORS)]
    y = [v for q in keep if (v := dep[q]) is not None]
    xs = [[v for q in keep if (v := gf[f][QI[q]]) is not None] for f in FACTORS]
    return keep, y, xs


def window(dep: dict[str, float | None], gf: dict[str, list[float | None]], series: str,
           t: int) -> Row | None:
    keep, y, xs = design(dep, gf, QS[t - WIN + 1 : t + 1])
    r2, sh = shapley(y, xs)
    return dict(zip(ROLL_COLS, (QS[t], series, keep[0], str(WIN), repr(r2),
                                repr(adj(r2, WIN, 4)), *map(repr, sh)), strict=True)
                ) if len(keep) == WIN else None


def roll(dep: dict[str, float | None], gf: dict[str, list[float | None]], series: str,
         ) -> list[Row]:
    return [r for t in range(WIN - 1, len(QS)) if (r := window(dep, gf, series, t)) is not None]


def lookahead_ok(dep: dict[str, float | None], gf: dict[str, list[float | None]],
                 rows: Sequence[Row]) -> bool:
    cand = [r for r in rows if r["end_quarter"] != QS[-1]]
    return all(window({**dep, **{q: fv for q in QS[t + 1:]}},
                      {f: [*v[: t + 1], *([fv] * (len(v) - t - 1))] for f, v in gf.items()},
                      ref["series"], t) == ref
               for ref in cand[:: max(1, len(cand) // 6)] for t in (QI[ref["end_quarter"]],)
               for fv in (9e6, -9e6))


def dense(vs: Sequence[float | None]) -> list[float]:
    out: list[float] = []
    for v in vs:
        assert v is not None, "Missing primary factor value"
        out.append(float(v))
    return out


def pearson(a: Sequence[float], b: Sequence[float]) -> float:
    ma, mb = fsum(a) / len(a), fsum(b) / len(b)
    da, db = [x - ma for x in a], [y - mb for y in b]
    den = sqrt(dot(da, da) * dot(db, db))
    return 0.0 if den == 0.0 else dot(da, db) / den


def ar1_of(y: Sequence[float], idxs: Sequence[int]) -> float:
    pairs = [(y[p], y[p + 1]) for p in range(len(idxs) - 1) if idxs[p + 1] == idxs[p] + 1]
    return 0.0 if len(pairs) < 2 else pearson([p[0] for p in pairs], [p[1] for p in pairs])


def chance(y: Sequence[float], keep: Sequence[str], gf: dict[str, list[float | None]],
           ) -> tuple[float, float, float]:
    idxs, cols, n = [QI[q] for q in keep], [dense(gf[f]) for f in FACTORS], len(QS)
    rs = [ols_r2(y, [[c[(i + s) % n] for i in idxs] for c in cols]) for s in range(8, 133)]
    return ar1_of(y, idxs), pct(rs, 0.50), pct(rs, 0.95)


def composites(ind: dict[str, list[float]]) -> dict[str, dict[str, float]]:
    b = ind["bunga"]
    rm = [None if i < 7 else fsum(c) / len(c) for i in range(len(b))
          for c in (b[max(0, i - 19) : i + 1],)]
    rates: dict[str, list[float | None]] = {
        "level": list(b), "gap": [None if m is None else v - m for v, m in zip(b, rm, strict=True)],
        "real": [v - f for v, f in zip(b, ind["infl"], strict=True)]}
    out: dict[str, dict[str, float]] = {}
    for r in RATES:
        keep = [i for i, v in enumerate(rates[r]) if v is not None]
        for c in CREDITS:
            cols = ("infl", "pdb", "kurs", "bunga") if c == "no_credit" else tuple(SIGNS)
            sg = {**SIGNS, "kredit": 1.0 if c == "flipped" else -1.0}
            vals = {col: [v for i in keep if (v := (rates[r][i] if col == "bunga"
                                                    else ind[col][i])) is not None] for col in cols}
            z = {col: [(x - mu) / sd for x in xs] for col, xs in vals.items()
                 for mu in (fsum(xs) / len(xs),)
                 for sd in (sqrt(fsum((x - mu) ** 2 for x in xs) / len(xs)),)}
            out[f"{r}__{c}"] = {QS[i]: fsum(z[col][p] * sg[col] / len(cols) for col in cols)
                                for p, i in enumerate(keep)}
    return out


def ranks(vs: Sequence[float]) -> list[float]:
    s = sorted(vs)
    lo = {v: bisect_left(s, v) for v in set(vs)}
    hi = {v: bisect_right(s, v) for v in set(vs)}
    return [0.5 * (lo[v] + hi[v] + 1) for v in vs]


def claims(ind: dict[str, list[float]]) -> dict[str, Any]:
    comp = composites(ind)
    res = {name: {
        "K2": "yes" if (fsum(s[q] for q in w97) / len(w97)
                        > fsum(s[q] for q in w20) / len(w20)) else "no",
        "K3a": "yes" if max(w97, key=s.__getitem__) == "1998Q3" else "no",
        "K3b": "yes" if max(w20, key=s.__getitem__) == "2020Q2" else "no"}
        for name, s in comp.items()
        for w97 in ([q for q in s if "1997Q3" <= q <= "1999Q4"],)
        for w20 in ([q for q in s if "2020Q1" <= q <= "2021Q4"],)}
    keep = [i for i, q in enumerate(QS) if not CRISIS[0] <= q <= CRISIS[1]]
    idxs = [[fsum((ind[c][i] - mu[c]) / sd[c] * SIGNS[c] / 5 for c in SIGNS) for i in keep]
            for sub in (list(range(len(QS))), keep)
            for mu in ({c: fsum(ind[c][i] for i in sub) / len(sub) for c in SIGNS},)
            for sd in ({c: sqrt(fsum((ind[c][i] - mu[c]) ** 2 for i in sub) / len(sub))
                        for c in SIGNS},)]
    k05 = pearson(idxs[0], idxs[1])
    lk, fl = comp["level__locked"], comp["level__flipped"]
    rho = pearson(ranks([lk[q] for q in QS]), ranks([fl[q] for q in QS]))
    tops = [set(sorted((q for q in QS if q >= "2003Q1"), key=lambda q: (-s[q], q))[:10])
            for s in (lk, fl)]
    return {"by_version": res, "K05_pearson_ex_1997_99": g12(k05),
            "K05": "yes" if k05 >= 0.90 else "no", "K07_spearman_locked_vs_flipped": g12(rho),
            "K07_top10_2003_overlap": len(tops[0] & tops[1]),
            "K07": "yes" if rho < 0.90 else "no", "composites": comp}


def rebuild(v: dict[str, list[tuple[str, float]]]) -> dict[str, list[float]] | None:
    need = ("IDNCPIALLMINMEI", "IMF_CPI_IDN_M", "IRSTCB01IDM156N", "IR3TIB01IDM156N",
            "CRDQIDAPABIS", "IDNGDPRQPSMEI", "CCUSMA02IDM618N", "CCRETT01IDM661N")
    if any(not v.get(s) for s in need):
        return None
    c, i4 = dict(v["IDNCPIALLMINMEI"]), dict(v["IMF_CPI_IDN_M"])
    if not (ov := sorted(set(c) & set(i4))):
        return None
    ratio, last = c[ov[-1]] / i4[ov[-1]], max(c)
    cp = qmean(sorted([*c.items(), *((d, x * ratio) for d, x in i4.items() if d > last)]))
    rate, ib = qmean(v["IRSTCB01IDM156N"]), qmean(v["IR3TIB01IDM156N"])
    rate.update({q: x - 0.79 for q, x in ib.items() if q > max(rate)})
    cr, g = qmean(v["CRDQIDAPABIS"]), qmean(v["IDNGDPRQPSMEI"])
    lr = {q: log(cr[q]) - log(cp[q]) for q in cr if q in cp}
    kr = {q: 100.0 * (x - lr[p]) for q, x in lr.items() if (p := qshift(q, -4)) in lr}
    ser = {"infl": yoy(cp), "pdb": g, "kurs": yoy(qmean(v["CCUSMA02IDM618N"]), 1),
           "reer": yoy(qmean(v["CCRETT01IDM661N"]), 1), "kredit": kr, "bunga": rate}
    if any(q not in s for s in ser.values() for q in QS):
        return None
    return {k: [s[q] for q in QS] for k, s in ser.items()}


def diff_row(sid: str, kind: str, got: Sequence[float], ref: Sequence[float], basis: str,
             base: Row) -> Row:
    mu = fsum(ref) / len(ref)
    sd = sqrt(fsum((x - mu) ** 2 for x in ref) / len(ref))
    ad = [abs(a - b) for a, b in zip(got, ref, strict=True)]
    pc = [100.0 * d / (abs(b) if basis == "pct_of_level" else sd)
          for d, b in zip(ad, ref, strict=True)]
    return dict.fromkeys(LEDGER_COLS, "") | base | {
        "series_id": sid, "kind": kind, "n_overlap_obs": str(len(ad)),
        "max_abs_diff": g12(max(ad)), "max_pct_diff": g12(max(pc)), "pct_basis": basis,
        "drift_gt_5pct": "yes" if max(pc) > 5.0 else "no"}


def b08(files: dict[str, str], core: list[Row]) -> tuple[list[Row], dict[str, Any]]:
    man: dict[str, Any] = json.loads(files[f"{VDIR}/VINTAGE_MANIFEST.json"])
    frozen: dict[str, str] = {p[1]: p[0] for ln in files[FROZEN_SUMS].splitlines()
                              if len(p := ln.split()) == 2}
    vint: dict[str, list[tuple[str, float]]] = {
        s: read_obs(files[f"{VDIR}/{s}.csv"]) for s in man["series"]
        if f"{VDIR}/{s}.csv" in files}
    ref_raw, blank = {
        "QIDPAM770A": "data/raw/bis_credit_to_gdp_1976_2025.csv",
        "CRDQIDAPABIS": "data/raw/bis_credit_nominal_1976_2025.csv"}, dict.fromkeys(LEDGER_COLS, "")
    rows: list[Row] = []
    for sid, e in sorted(man["series"].items()):
        raw_f = e["frozen_name"] in frozen
        fz = frozen.get(e["frozen_name"], sha(files[ref_raw[sid]].encode())
                        if sid in ref_raw else "")
        vs = str(e.get("upstream_raw_sha256", ""))
        sha_state = "na" if not (raw_f and vs) else ("yes" if fz != vs else "no")
        base = blank | {
            "source_status": f"http_{e['http_status']}" + ("" if e["fetched"] else "_not_fetched"),
            "frozen_sha256": fz, "vintage_sha256": vs,
            "snapshot_sha256": str(e.get("snapshot_sha256", "")), "sha_changed": sha_state,
            "zero_2026_verified": "na" if sid not in vint else (
                "yes" if all(d < CUTOFF for d, _ in vint[sid]) else "no")}
        rows.append(base | {"series_id": sid, "kind": "raw_vintage", "n_overlap_obs": "0",
                            "drift_gt_5pct": "na"})
        if sid in ref_raw and sid in vint:
            fr, vd = dict(read_obs(files[ref_raw[sid]])), dict(vint[sid])
            ov = sorted(set(fr) & set(vd))
            rows[-1] = diff_row(sid, "raw_vintage", [vd[d] for d in ov], [fr[d] for d in ov],
                                "pct_of_level", base)
    ind_f = {k: [float(r[k]) for r in core] for k in (
        "infl", "pdb", "kurs", "reer", "kredit", "bunga")}
    ind_v = rebuild(vint)
    for k in ind_f:
        base = blank | {"series_id": f"core:{k}", "kind": "reconstructed_indicator",
                        "source_status": "rebuilt_from_vintage" if ind_v is not None
                        else "blocked_missing_input", "sha_changed": "na",
                        "zero_2026_verified": "yes" if ind_v is not None else "na"}
        rows.append(base | ({"drift_gt_5pct": "na"} if ind_v is None else diff_row(
            f"core:{k}", "reconstructed_indicator", ind_v[k], ind_f[k], "pct_of_sd", base)))
    fz_c = claims(ind_f)
    v_c = None if ind_v is None else claims(ind_v)
    inv: dict[str, Any] = {
        key: {"frozen": fv, "vintage": vv,
              "verdict": "blocked" if vv is None else ("invariant" if vv == fv else "changes")}
        for key in ("K2", "K3a", "K3b")
        for fv in ({n: fz_c["by_version"][n][key] for n in IDX},)
        for vv in (None if v_c is None else {n: v_c["by_version"][n][key] for n in IDX},)}
    inv |= {
        key: {"frozen": {k: fz_c[k] for k in fz_c if k == key or k.startswith(key + "_")},
              "vintage": None if v_c is None else {
                  k: v_c[k] for k in fz_c if k == key or k.startswith(key + "_")},
              "verdict": "blocked" if v_c is None else (
                  "invariant" if v_c[key] == fz_c[key] else "changes")}
        for key in ("K05", "K07")}
    return rows, {"invariance": inv, "frozen_composites": fz_c["composites"],
                  "vintage_rebuilt": ind_v is not None, "fetch_manifest": man}


def to_csv(cols: Sequence[str], rows: Sequence[Row]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(cols), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def fit_b11(d: str, dep: dict[str, float | None], gf: dict[str, list[float | None]],
            spec: str) -> tuple[list[Row], float]:
    rows: list[Row] = []
    resid = 0.0
    for sample, qs in (("full", QS), ("ex_1997_99", tuple(
            q for q in QS if not CRISIS[0] <= q <= CRISIS[1]))):
        keep, y, xs = design(dep, gf, qs)
        assert len(keep) >= 10, f"Insufficient observations for {d}/{spec}/{sample}: {len(keep)}"
        r2, sh = shapley(y, xs)
        resid = max(resid, abs(fsum(sh) - r2))
        beta, se = hac(y, xs)
        br, ba = boot(y, xs)
        tt = [b / s for b, s in zip(beta, se, strict=True)]
        row: Row = {"series": d, "sample": sample, "spec": spec, "n_obs": str(len(keep)),
                    "r2": repr(r2), "adj_r2": repr(adj(r2, len(keep), 4)),
                    "r2_ci_p05": repr(pct(br, 0.05)), "r2_ci_p50": repr(pct(br, 0.5)),
                    "r2_ci_p95": repr(pct(br, 0.95)), "adj_r2_ci_p05": repr(pct(ba, 0.05)),
                    "adj_r2_ci_p50": repr(pct(ba, 0.5)), "adj_r2_ci_p95": repr(pct(ba, 0.95))}
        row |= {f"shapley_{f}": repr(v) for f, v in zip(FACTORS, sh, strict=True)}
        row |= {f"{st}_{f}": g12(v) for st, vals in (
            ("beta", beta), ("hac_se", se), ("hac_t", tt))
                for f, v in zip(FACTORS, vals, strict=True)}
        if spec == "primary":
            ar1, p50, p95 = chance(y, keep, gf)
            row |= {"ar1_dep": repr(ar1), "r2_placebo_p50": repr(p50),
                    "r2_placebo_p95": repr(p95),
                    "exceeds_placebo_p95": "yes" if r2 > p95 else "no"}
        else:
            row |= dict.fromkeys(("ar1_dep", "r2_placebo_p50", "r2_placebo_p95",
                                  "exceeds_placebo_p95"), "")
        rows.append(row)
    drop = float(rows[0]["r2"]) - float(rows[1]["r2"])
    flag = "yes" if drop > 0.20 else "no"
    for row in rows:
        row["r2_drop_ex_1997_99"] = repr(drop)
        row["crisis_driven_flag"] = flag
    return rows, resid


def compute(files: dict[str, str]) -> dict[str, Any]:
    idx = {r["quarter"]: r for r in read_rows(files[STATIC_INPUTS[4]])}
    core = read_rows(files[STATIC_INPUTS[0]])
    cmap = {r["triwulan"]: r for r in core}
    gfr = read_rows(files[GF_PATH])
    assert [r["quarter"] for r in gfr] == list(QS) and list(idx) == list(QS), (
        "Inputs must cover exactly 1991Q1..2025Q4")
    assert list(cmap) == list(QS), "Core inputs must cover exactly 1991Q1..2025Q4"
    vrows = [r for p in sorted(files) if p.startswith(VDIR + "/") and p.endswith(".csv")
             for r in read_rows(files[p])]
    zero_ok = (all(q < "2026" for q in idx) and all(q < "2026" for q in cmap)
               and all(r["quarter"] < "2026" for r in gfr)
               and all(str(r.get("observation_date", "")) < CUTOFF for r in vrows))
    assert zero_ok, "2026 observation detected in compute inputs"
    gf_all: dict[str, list[float | None]] = {
        k: [float(r[k]) if r[k] else None for r in gfr] for k in GF_INPUTS}
    assert all((v is None) == (q < "1993Q1") for q, v in zip(
        QS, gf_all["imf_comm_yoy"], strict=True)), "imf_comm_yoy must be blank before 1993Q1"
    assert not any(v is None for k in ("us_10y_rate", "vix_level", "global_comm_yoy",
                                       "partner_gdp_yoy", "us_gdp_yoy") for v in gf_all[k])
    spec_gf = {sp: {f: gf_all[SPEC_SRC[sp].get(f, f)] for f in FACTORS} for sp in SPECS}
    spec_missing = {sp: {f: sum(v is None for v in spec_gf[sp][f]) for f in FACTORS}
                    for sp in SPECS}
    missing_factors = spec_missing["primary"]
    deps: dict[str, dict[str, float | None]] = {
        d: {q: float((idx[q] if d in IDX else cmap[q])[d])
            if (idx[q] if d in IDX else cmap[q])[d] else None for q in QS} for d in DEPS}
    b11, rolls, resid = list[Row](), list[Row](), 0.0
    roll_heads: dict[str, dict[str, Any]] = {}
    for d in DEPS:
        print(f"B11 {d}", flush=True)
        for spec in SPECS:
            print(f"B11 {d} spec={spec}", flush=True)
            rows, r_d = fit_b11(d, deps[d], spec_gf[spec], spec)
            b11.extend(rows)
            resid = max(resid, r_d)
            print(f"B11 {d} {spec} done r2_full={rows[0]['r2']}", flush=True)
        if d in IDX:
            print(f"ROLL {d}", flush=True)
            rr = roll(deps[d], spec_gf["primary"], d)
            rolls.extend(rr)
            r2v = [float(r["r2"]) for r in rr]
            roll_heads[d] = {
                "n_windows": len(rr), "mean_r2": g12(fsum(r2v) / len(r2v)),
                "min_r2": g12(min(r2v)),
                "min_r2_end_quarter": rr[r2v.index(min(r2v))]["end_quarter"],
                "max_r2": g12(max(r2v)), "max_end_quarter": rr[r2v.index(max(r2v))]["end_quarter"],
                "last_r2": g12(r2v[-1])}
    resid = max([resid, *(abs(fsum(float(r[c]) for c in SH) - float(r["r2"])) for r in rolls)])
    ledger, b08s = b08(files, core)
    fc = b08s["frozen_composites"]
    par = max(abs(float(fc[n][q]) - float(idx[q][n])) for n in IDX for q in fc[n])
    look = all(lookahead_ok(deps[d], spec_gf["primary"],
                            [r for r in rolls if r["series"] == d]) for d in IDX)
    assert resid < 1e-10 and par <= 1e-6 and look, (
        f"Invariant failed: shapley={resid} parity={par} lookahead={look}")
    bmap = {(r["series"], r["spec"], r["sample"]): r for r in b11}
    heads: dict[str, Any] = {}
    for d in DEPS:
        pf, pe = bmap[(d, "primary", "full")], bmap[(d, "primary", "ex_1997_99")]
        flags = {sp: float(bmap[(d, sp, "full")]["r2_drop_ex_1997_99"]) > 0.20 for sp in SPECS}
        head: dict[str, Any] = {
            "r2_full": float(pf["r2"]), "r2_ex_1997_99": float(pe["r2"]),
            "r2_drop_ex_1997_99": float(pf["r2_drop_ex_1997_99"]),
            "crisis_driven": flags, "crisis_driven_robust": len(set(flags.values())) == 1,
            "above_chance_full": pf["exceeds_placebo_p95"] == "yes",
            "chance_benchmark_full": {
                "ar1_dep": float(pf["ar1_dep"]), "r2_placebo_p50": float(pf["r2_placebo_p50"]),
                "r2_placebo_p95": float(pf["r2_placebo_p95"]),
                "exceeds_placebo_p95": pf["exceeds_placebo_p95"] == "yes"},
            "r2_by_spec": {sp: {
                "r2_full": float(bmap[(d, sp, "full")]["r2"]),
                "r2_ex_1997_99": float(bmap[(d, sp, "ex_1997_99")]["r2"]),
                "r2_drop_ex_1997_99": float(bmap[(d, sp, "full")]["r2_drop_ex_1997_99"]),
                "crisis_driven": flags[sp]} for sp in SPECS}}
        if d in roll_heads:
            head["rolling_40q"] = roll_heads[d]
        heads[d] = head
    texts = {OUT_FILES[0]: to_csv(B11_COLS, b11), OUT_FILES[1]: to_csv(ROLL_COLS, rolls),
             OUT_FILES[2]: to_csv(LEDGER_COLS, ledger)}
    sm: dict[str, Any] = {
        "schema_version": 1, "pre_registration": "research/pre_reg_s12_b11_b08.md",
        "pre_registration_amendment": "A1", "zero_2026_rows": zero_ok, "seed": SEED,
        "bootstrap": {"B": N_BOOT, "block_len": BLOCK}, "newey_west_maxlags": NW_LAGS,
        "rolling_window_q": WIN, "vix_missing_quarters": missing_factors["vix_level"],
        "factor_missing_quarters": missing_factors, "spec_missing_quarters": spec_missing,
        "spec_factor_sources": {"primary": {"global_comm_yoy": "PPIACO", "partner_gdp_yoy":
                                            "fixed-weight partner growth composite"},
                                "imf_commodity": {"global_comm_yoy": "PALLFNFINDEXQ YoY"},
                                "us_growth": {"partner_gdp_yoy": "US GDPC1 YoY"}},
        "chance_benchmark": {"n_shifts": 125, "shifts": "s=8..132 on 140-quarter ring",
                             "method": "circularly shift the 4-factor block, then apply sample "
                                       "filter; deterministic, no random numbers",
                             "role": "descriptive benchmark, not a p-value"},
        "input_hashes": {p: sha(files[p].encode()) for p in sorted(files)},
        "global_factor_provenance": b08s["fetch_manifest"]["global_factors"],
        "vintage_fetch": b08s["fetch_manifest"]["series"],
        "vintage_manifest_sha256": sha(files[f"{VDIR}/VINTAGE_MANIFEST.json"].encode()),
        "b11_headline": heads, "shapley_max_residual": resid,
        "shapley_residual_lt_1e-10": True,
        "crisis_driven_count": sum(bool(h["crisis_driven"]["primary"]) for h in heads.values()),
        "crisis_driven_count_by_spec": {
            sp: sum(bool(h["crisis_driven"][sp]) for h in heads.values()) for sp in SPECS},
        "crisis_driven_robust_definition": (
            "bool true iff the crisis_driven flag (>0.20 full-minus-ex_1997_99 R2 drop) is "
            "identical across all three spec values (all true or all false)"),
        "rolling_no_lookahead_guard": "PASS", "composite_rebuild_max_diff": g12(par),
        "b08_vintage_rebuilt": b08s["vintage_rebuilt"], "b08_invariance": b08s["invariance"],
        "b08_drift_gt_5pct": sorted(r["series_id"] for r in ledger
                                    if r["drift_gt_5pct"] == "yes"),
        "zero_2026_verified": all(r["zero_2026_verified"] in ("yes", "na") for r in ledger),
        "b08_sha_changed_na_raw_series": sorted(
            r["series_id"] for r in ledger if r["kind"] == "raw_vintage"
            and r["sha_changed"] == "na"),
        "b08_value_comparison_scope": (
            "Revision verdicts and drift use only overlapping-quarter value comparisons <=2025Q4."),
        "b08_sha_note": (
            "Whole-file SHA-256 changes can reflect appended 2026 rows or format differences and "
            "are not proof of a historical revision; sha_changed=na where formats differ or only "
            "a repo copy exists."),
        "b08_core_revisions": {r["series_id"]: {
            "source_status": r["source_status"], "n_overlap_obs": int(r["n_overlap_obs"]),
            "max_abs_diff": float(r["max_abs_diff"]) if r["max_abs_diff"] else None,
            "max_pct_diff": float(r["max_pct_diff"]) if r["max_pct_diff"] else None,
            "pct_basis": r["pct_basis"], "drift_gt_5pct": r["drift_gt_5pct"],
            "zero_2026_verified": r["zero_2026_verified"]}
            for r in ledger if r["kind"] == "reconstructed_indicator"},
        "b08_raw_overlap_revisions": {r["series_id"]: {
            "n_overlap_obs": int(r["n_overlap_obs"]),
            "max_abs_diff": float(r["max_abs_diff"]) if r["max_abs_diff"] else None,
            "max_pct_diff": float(r["max_pct_diff"]) if r["max_pct_diff"] else None,
            "pct_basis": r["pct_basis"], "drift_gt_5pct": r["drift_gt_5pct"]}
            for r in ledger if r["kind"] == "raw_vintage" and int(r["n_overlap_obs"]) > 0},
        "disclosures": {
            "fixed_weight_partner_composite": (
                "Weights 0.40/0.30/0.30 are round pre-set numbers, not measured trade shares; "
                "label: fixed-weight partner growth composite."),
            "annual_world_bank_timing": (
                "World Bank annual growth is repeated in all four quarters of each year and "
                "carries up to 3 quarters of within-year information; rolling 40Q windows are "
                "backward-looking in membership but not real-time."),
            "commodity_proxy": (
                "Primary commodity factor label: US producer prices, all commodities "
                "(pre-registered proxy)."),
            "imf_commodity_sensitivity": (
                "imf_commodity replaces the proxy with PALLFNFINDEXQ YoY, available "
                "1993Q1-2025Q4; it is a sensitivity spec, not the primary series."),
            "us_growth_sensitivity": (
                "us_growth replaces the partner composite with US GDPC1 YoY."),
            "bootstrap_upward_bias": (
                "Moving-block bootstrap R2 confidence intervals are biased upward in small "
                "samples and may exclude the point estimate; read with adj_r2."),
            "chance_benchmark_not_pvalue": (
                "Circular-shift placebo R2 benchmark uses 125 deterministic shifts (s=8..132) "
                "and is descriptive, not a p-value."),
            "descriptive_not_causal": (
                "Variance shares and Shapley decompositions are descriptive co-movement, not "
                "causal structural shocks."),
            "b08_sha_semantics": (
                "Whole-file SHA-256 differences are not proof of a historical revision (upstream "
                "files append rows at/after the cutoff and some frozen formats differ); "
                "sha_changed=na where formats differ or only a repo copy exists."),
            "b08_revision_comparison_scope": (
                "Revision verdicts and drift max differences use only overlapping-quarter "
                "value comparisons <=2025Q4.")}}
    payloads = [texts[fn].encode() for fn in OUT_FILES[:3]]
    sm["output_hashes"] = dict(zip(OUT_FILES[:3], map(sha, payloads), strict=True))
    texts[OUT_FILES[3]] = json.dumps(sm, indent=2, sort_keys=True) + "\n"
    payloads.append(texts[OUT_FILES[3]].encode())
    return {"files": texts,
            "output_hashes": dict(zip(OUT_FILES, map(sha, payloads), strict=True)),
            "bundle_sha256": sha(b"".join(payloads))}


def load_files(root: Path) -> dict[str, str]:
    paths = [*STATIC_INPUTS]
    paths.extend(sorted(p.relative_to(root).as_posix()
                        for p in (root / VDIR).iterdir() if p.is_file()))
    return {p: (root / p).read_bytes().decode("utf-8") for p in paths}


def pack_payload_hex(root: Path) -> str:
    return lzma.compress(json.dumps(load_files(root), sort_keys=True).encode()).hex()


def emit(files: dict[str, str]) -> None:
    for p, t in sorted(files.items()):
        print(f"===BEGIN_FILE:{p}===\n{t}===END_FILE:{p}===", flush=True)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="S1.2a B11 + B08 deterministic compute")
    ap.add_argument("--payload-hex", action="append", default=[])
    ap.add_argument("--data-dir", "--root", dest="root", type=Path,
                    default=Path.cwd())
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--emit-files", action="store_true")
    args = ap.parse_args(argv)
    files: dict[str, str] = (
        json.loads(lzma.decompress(bytes.fromhex("".join(args.payload_hex))))
        if args.payload_hex else load_files(args.root))
    res = compute(files)
    out = args.out_dir if args.out_dir is not None else (
        None if args.payload_hex else args.root / "data" / "processed")
    if out is not None:
        for fn, t in res["files"].items():
            (out / fn).parent.mkdir(parents=True, exist_ok=True)
            (out / fn).write_bytes(t.encode("utf-8"))
    if args.emit_files or args.payload_hex:
        emit({f"data/processed/{k}": v for k, v in res["files"].items()})
    lines = [*(f"OUT_SHA256_{fn.split('.')[0].upper()}={h}"
               for fn, h in res["output_hashes"].items()),
             f"OUT_SHA256_BUNDLE={res['bundle_sha256']}", "ZERO_2026_ROWS=true"]
    print("\n".join(lines), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
