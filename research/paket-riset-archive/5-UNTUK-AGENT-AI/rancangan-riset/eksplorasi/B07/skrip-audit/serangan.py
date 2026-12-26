"""Adversarial attacks on B07 (all 6 audit roles) from locked core data."""

from __future__ import annotations

import csv
import importlib.util
import itertools
import sys
from pathlib import Path

_spec = importlib.util.spec_from_file_location("hitung_ulang", Path(__file__).with_name("hitung-ulang.py"))
assert _spec is not None and _spec.loader is not None
_hu = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_hu)

INDICATORS = _hu.INDICATORS
LOCKED_SIGNS = _hu.LOCKED_SIGNS
build_index = _hu.build_index
cmp_k6_one = _hu.cmp_k6_one
combine_k6 = _hu.combine_k6
eval_spell = _hu.eval_spell
fmt_dur = _hu.fmt_dur
mean = _hu.mean
spearman = _hu.spearman
std0 = _hu.std0


def load_data(root: Path) -> list[dict[str, float | str]]:
    with (root / "kode-inti" / "data-inti-1991-2025.csv").open(newline="") as f:
        return [
            {k: (v if k == "triwulan" else float(v)) for k, v in row.items()}
            for row in csv.DictReader(f)
        ]


def build_gap_window(rows: list[dict[str, float | str]], win: int, min_p: int = 8) -> tuple[list[str], list[float], list[float]]:
    bunga = [float(r["bunga"]) for r in rows]
    kept: list[int] = []
    gaps: list[float] = []
    for i in range(len(bunga)):
        w = bunga[max(0, i - win + 1) : i + 1]
        if len(w) >= min_p:
            kept.append(i)
            gaps.append(bunga[i] - mean(w))
    qs = [str(rows[i]["triwulan"]) for i in kept]
    cols = list(INDICATORS)
    z_map: dict[str, list[float]] = {}
    for c in cols:
        xs = gaps if c == "bunga" else [float(rows[i][c]) for i in kept]
        mu, sd = mean(xs), std0(xs)
        z_map[c] = [((x - mu) / sd) * LOCKED_SIGNS[c] * 0.2 for x in xs]
    idx = [sum(z_map[c][k] for c in cols) for k in range(len(qs))]
    return qs, idx, gaps


def top10_2003(qs: list[str], vals: list[float]) -> list[str]:
    late = [(q, v) for q, v in zip(qs, vals) if q >= "2003Q1"]
    return [q for q, _ in sorted(late, key=lambda x: x[1], reverse=True)[:10]]


def main() -> None:
    root = Path(sys.argv[1])
    rows = load_data(root)
    q_t, idx_t, cb_t, _ = build_index(rows, "tingkat", "terkunci")
    q_s, idx_s, cb_s, rb_s = build_index(rows, "selisih", "terkunci")
    q_r, idx_r, cb_r, rb_r = build_index(rows, "riil", "terkunci")
    top_t = set(top10_2003(q_t, idx_t))
    t_map = dict(zip(q_t, idx_t))

    print("=== ATTACK 1 (Statistician): Baseline lengths 4..16 ===")
    for name, qs, vals in [("tingkat", q_t, idx_t), ("selisih", q_s, idx_s), ("riil", q_r, idx_r)]:
        r97 = []
        r20 = []
        for L in range(4, 17):
            s97 = eval_spell(qs, vals, "1997Q3", L)
            s20 = eval_spell(qs, vals, "2020Q1", L)
            r97.append(f"{L}:{fmt_dur(s97[1], s97[2], s97[3])}")
            r20.append(f"{L}:{fmt_dur(s20[1], s20[2], s20[3])}")
        print(f"  {name} 1997Q3: {', '.join(r97)}")
        print(f"  {name} 2020Q1: {', '.join(r20)}")

    print("\n=== ATTACK 2 (Statistician): Rolling window length 12..28 & common N=133 ===")
    for win in (12, 16, 20, 24, 28):
        qs, vals, _ = build_gap_window(rows, win, min_p=8)
        s97 = {L: eval_spell(qs, vals, "1997Q3", L) for L in (4, 8, 12)}
        s20 = {L: eval_spell(qs, vals, "2020Q1", L) for L in (4, 8, 12)}
        d97 = "/".join(fmt_dur(s97[L][1], s97[L][2], s97[L][3]) for L in (4, 8, 12))
        d20 = "/".join(fmt_dur(s20[L][1], s20[L][2], s20[L][3]) for L in (4, 8, 12))
        k6 = combine_k6([cmp_k6_one(s97[L][1], s97[L][2], s97[L][3], s20[L][1], s20[L][2], s20[L][3]) for L in (4, 8, 12)])
        ov = len(top_t & set(top10_2003(qs, vals)))
        sp = spearman([t_map[q] for q in qs], vals)
        print(f"  win={win:2d}: 1997={d97:10s} 2020={d20:14s} K5={'ya' if s20[8][1]=='tersensor' else 'tidak'} K6={k6:22s} top10={ov}/10 sp={sp:.4f}")

    # Common N=133 (1992Q4-2025Q4) for tingkat and riil
    rows133 = [r for r in rows if str(r["triwulan"]) >= "1992Q4"]
    for rm in ("tingkat", "riil"):
        qs, vals, _, _ = build_index(rows133, rm, "terkunci")
        s97 = {L: eval_spell(qs, vals, "1997Q3", L) for L in (4, 8, 12)}
        s20 = {L: eval_spell(qs, vals, "2020Q1", L) for L in (4, 8, 12)}
        d97 = "/".join(fmt_dur(s97[L][1], s97[L][2], s97[L][3]) for L in (4, 8, 12))
        d20 = "/".join(fmt_dur(s20[L][1], s20[L][2], s20[L][3]) for L in (4, 8, 12))
        ov = len(top_t & set(top10_2003(qs, vals)))
        print(f"  common N=133 {rm:7s}: 1997={d97:10s} 2020={d20:14s} top10_vs_t140={ov}/10")

    print("\n=== ATTACK 3 (Economist & Risk Researcher): Mechanism of K5 (riil) & K6 (selisih) ===")
    # 3a. Why 2020Q1 recovers in 2022Q2 in riil
    bl_r8 = eval_spell(q_r, idx_r, "2020Q1", 8)[0]
    bl_t8 = eval_spell(q_t, idx_t, "2020Q1", 8)[0]
    print(f"  2020Q1 8Q baselines: tingkat={bl_t8:.4f}, riil={bl_r8:.4f}")
    infl_all = [float(r["infl"]) for r in rows]
    mu_i, sd_i = mean(infl_all), std0(infl_all)
    r_idx_map = dict(zip(q_r, idx_r))
    r_cb_map = dict(zip(q_r, cb_r))
    t_cb_map = dict(zip(q_t, cb_t))
    print("  Q      | infl  | bunga | riil  | z_infl*0.2 | cb_riil | net_infl_eff | idx_riil (vs bl) | idx_tingkat (vs bl)")
    for i, r in enumerate(rows):
        q = str(r["triwulan"])
        if "2021Q4" <= q <= "2023Q2":
            inf = float(r["infl"])
            bng = float(r["bunga"])
            rl = bng - inf
            zi = ((inf - mu_i) / sd_i) * 0.2
            cbr = r_cb_map[q]
            # net contribution of infl relative to mean_infl
            net_inf = (inf - mu_i) * (0.2 / sd_i - 0.2 / std0(rb_r))
            print(
                f"  {q} | {inf:5.2f} | {bng:5.2f} | {rl:5.2f} | {zi:+10.4f} | {cbr:+7.4f} | {net_inf:+12.4f} | "
                f"{r_idx_map[q]:+7.4f} ({r_idx_map[q]-bl_r8:+.4f}) | {t_map[q]:+7.4f} ({t_map[q]-bl_t8:+.4f})"
            )

    # 3b. Counterfactual 1: remove duplicate infl when using riil (4 indicators: pdb, kurs, kredit, bunga_riil)
    cols4 = ["pdb", "kurs", "kredit", "bunga"]
    z4 = {}
    for c in cols4:
        xs = rb_r if c == "bunga" else [float(r[c]) for r in rows]
        mu, sd = mean(xs), std0(xs)
        z4[c] = [((x - mu) / sd) * LOCKED_SIGNS[c] * 0.25 for x in xs]
    idx_r4 = [sum(z4[c][k] for c in cols4) for k in range(len(rows))]
    s97_4 = {L: eval_spell(q_r, idx_r4, "1997Q3", L) for L in (4, 8, 12)}
    s20_4 = {L: eval_spell(q_r, idx_r4, "2020Q1", L) for L in (4, 8, 12)}
    print(
        f"  4-ind (no separate infl, with bunga_riil): 1997={'/'.join(fmt_dur(s97_4[L][1],s97_4[L][2],s97_4[L][3]) for L in (4,8,12))}, "
        f"2020={'/'.join(fmt_dur(s20_4[L][1],s20_4[L][2],s20_4[L][3]) for L in (4,8,12))}, "
        f"top10_ov={len(top_t & set(top10_2003(q_r, idx_r4)))}/10"
    )

    # 3c. Counterfactual 2: perfect-foresight ex-ante real rate (bunga_t - infl_{t+4}, ends 2024Q4, N=136)
    rows_pf = rows[:-4]
    pf_rate = [float(rows[i]["bunga"]) - float(rows[i + 4]["infl"]) for i in range(len(rows_pf))]
    q_pf = [str(r["triwulan"]) for r in rows_pf]
    z_pf = {}
    for c in INDICATORS:
        xs = pf_rate if c == "bunga" else [float(r[c]) for r in rows_pf]
        mu, sd = mean(xs), std0(xs)
        z_pf[c] = [((x - mu) / sd) * LOCKED_SIGNS[c] * 0.2 for x in xs]
    idx_pf = [sum(z_pf[c][k] for c in INDICATORS) for k in range(len(q_pf))]
    s97_pf = {L: eval_spell(q_pf, idx_pf, "1997Q3", L) for L in (4, 8, 12)}
    s20_pf = {L: eval_spell(q_pf, idx_pf, "2020Q1", L) for L in (4, 8, 12)}
    top_pf = top10_2003(q_pf, idx_pf)
    print(
        f"  Ex-ante perfect-foresight (bunga_t - infl_{{t+4}}, N=136 to 2024Q4): "
        f"1997={'/'.join(fmt_dur(s97_pf[L][1],s97_pf[L][2],s97_pf[L][3]) for L in (4,8,12))}, "
        f"2020={'/'.join(fmt_dur(s20_pf[L][1],s20_pf[L][2],s20_pf[L][3]) for L in (4,8,12))}, "
        f"top10_ov_vs_tingkat={len(top_t & set(top_pf))}/10, top10={top_pf}"
    )

    # 3d. Why 1997Q3 recovers in 2003Q1 (22Q) in selisih vs 2004Q4 (29Q) in tingkat
    bl_s8 = eval_spell(q_s, idx_s, "1997Q3", 8)[0]
    bl_t97 = eval_spell(q_t, idx_t, "1997Q3", 8)[0]
    s_idx_map = dict(zip(q_s, idx_s))
    s_cb_map = dict(zip(q_s, cb_s))
    s_gap_map = dict(zip(q_s, rb_s))
    bunga_all = [float(r["bunga"]) for r in rows]
    rm20_map = {
        str(rows[i]["triwulan"]): mean(bunga_all[max(0, i - 19) : i + 1])
        for i in range(7, len(rows))
    }
    print(f"\n  1997Q3 8Q baselines: tingkat={bl_t97:.4f}, selisih={bl_s8:.4f}")
    print("  Q      | bunga | rm20  | gap    | cb_tingkat | cb_selisih | idx_selisih (vs bl) | idx_tingkat (vs bl)")
    for r in rows:
        q = str(r["triwulan"])
        if "2002Q3" <= q <= "2005Q1":
            print(
                f"  {q} | {float(r['bunga']):5.2f} | {rm20_map[q]:5.2f} | {s_gap_map[q]:+6.2f} | "
                f"{t_cb_map[q]:+10.4f} | {s_cb_map[q]:+10.4f} | "
                f"{s_idx_map[q]:+7.4f} ({s_idx_map[q]-bl_s8:+.4f}) | {t_map[q]:+7.4f} ({t_map[q]-bl_t97:+.4f})"
            )

    print("\n=== ATTACK 4 (Data Auditor): Post-2023 interest-rate splice sensitivity (2024Q1-2025Q4) ===")
    for shift in (-1.0, -0.79, -0.5, 0.0, 0.5, 0.79, 1.0):
        mod_rows = []
        for r in rows:
            nr = dict(r)
            if str(r["triwulan"]) >= "2024Q1":
                nr["bunga"] = float(r["bunga"]) + shift
            mod_rows.append(nr)
        line = []
        for rm in ("tingkat", "selisih", "riil"):
            qs, vals, _, _ = build_index(mod_rows, rm, "terkunci")
            s20 = {L: eval_spell(qs, vals, "2020Q1", L) for L in (4, 8, 12)}
            d20 = "/".join(fmt_dur(s20[L][1], s20[L][2], s20[L][3]) for L in (4, 8, 12))
            in_25q1 = "2025Q1" in top10_2003(qs, vals)
            line.append(f"{rm}:2020={d20}(25Q1_top10={in_25q1})")
        print(f"  shift={shift:+5.2f}pp | " + " | ".join(line))

    print("\n=== ATTACK 5 (Policy Historian): Entering/leaving quarters anatomy ===")
    row_map = {str(r["triwulan"]): r for r in rows}
    for q in ("2003Q1", "2003Q4", "2004Q1", "2005Q4", "2006Q1", "2006Q2", "2006Q3", "2006Q4", "2015Q3", "2025Q1"):
        r = row_map[q]
        print(
            f"  {q}: infl={float(r['infl']):5.2f}, pdb={float(r['pdb']):5.2f}, kurs={float(r['kurs']):+6.2f}, "
            f"kredit={float(r['kredit']):+6.2f}, bunga={float(r['bunga']):5.2f}, gap={s_gap_map[q]:+6.2f}, "
            f"riil={float(r['bunga'])-float(r['infl']):+6.2f} | idx(t/s/r)={t_map[q]:+.3f}/{s_idx_map[q]:+.3f}/{r_idx_map[q]:+.3f}"
        )

    print("\n=== ATTACK 6 (Skeptical Reviewer): 32 sign patterns for K1, K2, K3a, K3b ===")
    for rm in ("tingkat", "selisih", "riil"):
        qs, _, _, rb = build_index(rows, rm, "terkunci")
        kept = [rows[i] for i, r in enumerate(rows) if str(r["triwulan"]) in set(qs)]
        z_raw = {}
        for c in INDICATORS:
            xs = rb if c == "bunga" else [float(r[c]) for r in kept]
            mu, sd = mean(xs), std0(xs)
            z_raw[c] = [(x - mu) / sd * 0.2 for x in xs]
        cnt = {"K1": 0, "K2": 0, "K3a": 0, "K3b": 0}
        for sgn in itertools.product((1.0, -1.0), repeat=5):
            vals = [sum(z_raw[c][k] * s for c, s in zip(INDICATORS, sgn)) for k in range(len(qs))]
            w97 = [(q, v) for q, v in zip(qs, vals) if "1997Q3" <= q <= "1999Q4"]
            w20 = [(q, v) for q, v in zip(qs, vals) if "2020Q1" <= q <= "2021Q4"]
            p97q, p97v = max(w97, key=lambda x: x[1])
            p20q, p20v = max(w20, key=lambda x: x[1])
            if p97v > p20v:
                cnt["K1"] += 1
            if mean([v for _, v in w97]) > mean([v for _, v in w20]):
                cnt["K2"] += 1
            if p97q == "1998Q3":
                cnt["K3a"] += 1
            if p20q == "2020Q2":
                cnt["K3b"] += 1
        print(f"  {rm:7s}: K1={cnt['K1']}/32, K2={cnt['K2']}/32, K3a={cnt['K3a']}/32, K3b={cnt['K3b']}/32")


if __name__ == "__main__":
    main()
