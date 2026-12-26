"""Independent recomputation of all B07 CSV outputs from locked core data."""

from __future__ import annotations

import csv
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

INDICATORS = ("infl", "pdb", "kurs", "kredit", "bunga")
LOCKED_SIGNS = {"infl": 1.0, "pdb": -1.0, "kurs": 1.0, "kredit": -1.0, "bunga": 1.0}
TOL = 1e-12


@dataclass(frozen=True)
class CaseTuple:
    peak_q: str
    peak_val: float
    win_mean: float
    spells: dict[int, tuple[float, str, int | None, int | None, str, str]]
    fragile: bool


@dataclass(frozen=True)
class VersionSummary:
    p97: CaseTuple
    p20: CaseTuple
    conclusions: dict[str, str]
    top10: list[str]


def mean(xs: list[float]) -> float:
    return sum(xs) / len(xs)


def std0(xs: list[float]) -> float:
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


def ranks(xs: list[float]) -> list[float]:
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    out = [0.0] * len(xs)
    i = 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg_r = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            out[order[k]] = avg_r
        i = j + 1
    return out


def pearson(xs: list[float], ys: list[float]) -> float:
    mx, my = mean(xs), mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return num / (dx * dy)


def spearman(xs: list[float], ys: list[float]) -> float:
    return pearson(ranks(xs), ranks(ys))


def eval_spell(
    qs: list[str], vals: list[float], shock_q: str, bl_len: int
) -> tuple[float, str, int | None, int | None, str, str]:
    t0 = qs.index(shock_q)
    bl = mean(vals[t0 - bl_len : t0])
    # worse = higher index
    tw_idx: int | None = None
    for i in range(t0, min(len(vals), t0 + 5)):
        if vals[i] > bl + TOL:
            tw_idx = i
            break
    if tw_idx is None:
        return bl, "tidak_memburuk", None, None, "", ""
    tr_idx: int | None = None
    for i in range(tw_idx + 1, len(vals) - 1):
        if vals[i] <= bl + TOL and vals[i + 1] <= bl + TOL:
            tr_idx = i
            break
    if tr_idx is not None:
        return bl, "pulih", tr_idx - t0, None, qs[tw_idx], qs[tr_idx]
    n_last = len(vals) - 1
    lb = (n_last - t0) if vals[n_last] <= bl + TOL else (n_last - t0 + 1)
    return bl, "tersensor", None, lb, qs[tw_idx], ""


def fmt_dur(st: str, dur: int | None, lb: int | None) -> str:
    if st == "pulih" and dur is not None:
        return str(dur)
    if st == "tersensor" and lb is not None:
        return f">={lb}"
    return "tidak_memburuk"


def cmp_k6_one(
    st97: str, d97: int | None, lb97: int | None, st20: str, d20: int | None, lb20: int | None
) -> str:
    if st97 == "pulih" and st20 == "pulih":
        assert d97 is not None and d20 is not None
        return "ya" if d97 > d20 else "tidak"
    if st97 == "pulih" and st20 == "tersensor":
        assert d97 is not None and lb20 is not None
        return "tidak" if d97 <= lb20 else "belum_dapat_diputuskan"
    if st97 == "tersensor" and st20 == "pulih":
        assert lb97 is not None and d20 is not None
        return "ya" if lb97 > d20 else "belum_dapat_diputuskan"
    return "belum_dapat_diputuskan"


def combine_k6(parts: list[str]) -> str:
    if all(p == "ya" for p in parts):
        return "ya"
    if any(p == "tidak" for p in parts):
        return "tidak"
    return "belum_dapat_diputuskan"


def build_index(
    rows: list[dict[str, float | str]],
    rate_mode: str,
    credit_mode: str,
    fixed_stats: dict[str, tuple[float, float]] | None = None,
) -> tuple[list[str], list[float], list[float], list[float]]:
    bunga = [float(r["bunga"]) for r in rows]
    rm20: list[float | None] = []
    for i in range(len(bunga)):
        w = bunga[max(0, i - 19) : i + 1]
        rm20.append(mean(w) if len(w) >= 8 else None)

    kept_idx: list[int] = []
    rate_vals: list[float] = []
    for i, r in enumerate(rows):
        if rate_mode == "tingkat":
            kept_idx.append(i)
            rate_vals.append(float(r["bunga"]))
        elif rate_mode == "selisih":
            rm_val = rm20[i]
            if rm_val is not None:
                kept_idx.append(i)
                rate_vals.append(float(r["bunga"]) - rm_val)
        elif rate_mode == "riil":
            kept_idx.append(i)
            rate_vals.append(float(r["bunga"]) - float(r["infl"]))
        else:
            raise ValueError(rate_mode)

    cols = list(INDICATORS)
    signs = dict(LOCKED_SIGNS)
    if credit_mode == "tanda_kredit_dibalik":
        signs["kredit"] = 1.0
    elif credit_mode == "tanpa_kredit":
        cols = [c for c in cols if c != "kredit"]
    elif credit_mode != "terkunci":
        raise ValueError(credit_mode)

    w = 1.0 / len(cols)
    qs = [str(rows[i]["triwulan"]) for i in kept_idx]
    series_map: dict[str, list[float]] = {}
    for c in cols:
        if c == "bunga":
            series_map[c] = rate_vals
        else:
            series_map[c] = [float(rows[i][c]) for i in kept_idx]

    z_map: dict[str, list[float]] = {}
    for c in cols:
        xs = series_map[c]
        if fixed_stats is not None and c != "bunga":
            mu, sd = fixed_stats[c]
        else:
            mu, sd = mean(xs), std0(xs)
        z_map[c] = [((x - mu) / sd) * signs[c] * w for x in xs]

    idx_vals = [sum(z_map[c][k] for c in cols) for k in range(len(qs))]
    rate_contrib = z_map["bunga"]
    return qs, idx_vals, rate_contrib, rate_vals


def main() -> None:
    root = Path(sys.argv[1])
    b07 = root / "eksplorasi" / "B07"

    with (root / "kode-inti" / "data-inti-1991-2025.csv").open(newline="") as f:
        data_rows: list[dict[str, float | str]] = [
            {k: (v if k == "triwulan" else float(v)) for k, v in row.items()}
            for row in csv.DictReader(f)
        ]
    with (root / "kode-inti" / "indeks-1.0.csv").open(newline="") as f:
        locked_csv = {r["triwulan"]: float(r["indeks"]) for r in csv.DictReader(f)}
    params = json.loads((root / "kode-inti" / "parameter-indeks.json").read_text())
    param_stats = {
        c: (float(params["rata_rata"][c]), float(params["simpangan_baku"][c]))
        for c in INDICATORS
    }
    unrounded_stats = {
        c: (
            mean([float(r[c]) for r in data_rows]),
            std0([float(r[c]) for r in data_rows]),
        )
        for c in INDICATORS
    }

    # 1. Verify seri-indeks-b07.csv
    q_t, idx_t, cb_t, rb_t = build_index(data_rows, "tingkat", "terkunci")
    q_s, idx_s, cb_s, rb_s = build_index(data_rows, "selisih", "terkunci")
    q_r, idx_r, cb_r, rb_r = build_index(data_rows, "riil", "terkunci")
    _, idx_sf, _, _ = build_index(data_rows, "selisih", "terkunci", param_stats)
    _, idx_rf, _, _ = build_index(data_rows, "riil", "terkunci", param_stats)

    map_s = dict(zip(q_s, zip(idx_s, cb_s, rb_s, idx_sf)))
    map_t = dict(zip(q_t, zip(idx_t, cb_t, rb_t)))
    map_r = dict(zip(q_r, zip(idx_r, cb_r, rb_r, idx_rf)))

    max_diff_seri = 0.0
    mismatches = 0
    with (b07 / "seri-indeks-b07.csv").open(newline="") as f:
        seri_rows = list(csv.DictReader(f))
    assert len(seri_rows) == 140
    for r in seri_rows:
        q = r["triwulan"]
        checks = [
            (float(r["indeks_tingkat"]), map_t[q][0]),
            (float(r["kontribusi_bunga_tingkat"]), map_t[q][1]),
            (float(r["bunga_tingkat"]), map_t[q][2]),
            (float(r["indeks_riil"]), map_r[q][0]),
            (float(r["kontribusi_bunga_riil"]), map_r[q][1]),
            (float(r["bunga_riil"]), map_r[q][2]),
            (float(r["indeks_riil_skala_terkunci"]), map_r[q][3]),
            (float(r["indeks_1_0_csv"]), locked_csv[q]),
        ]
        if q in map_s:
            checks += [
                (float(r["indeks_selisih"]), map_s[q][0]),
                (float(r["kontribusi_bunga_selisih"]), map_s[q][1]),
                (float(r["bunga_selisih"]), map_s[q][2]),
                (float(r["indeks_selisih_skala_terkunci"]), map_s[q][3]),
            ]
        else:
            assert r["indeks_selisih"] == ""
        for a, b in checks:
            d = abs(a - b)
            if d > max_diff_seri:
                max_diff_seri = d
            if d > 1e-6:
                mismatches += 1
    print(f"seri-indeks-b07.csv: rows={len(seri_rows)}, max_abs_diff={max_diff_seri:.9f}, mismatches>1e-6={mismatches}")

    # Helper to evaluate a version
    def summarize_version(qs: list[str], vals: list[float]) -> VersionSummary:
        def win_stats(start: str, end: str) -> tuple[str, float, float]:
            sub = [(q, v) for q, v in zip(qs, vals) if start <= q <= end]
            pk_q, pk_v = max(sub, key=lambda x: x[1])
            return pk_q, pk_v, mean([v for _, v in sub])

        p97_q, p97_v, m97 = win_stats("1997Q3", "1999Q4")
        p20_q, p20_v, m20 = win_stats("2020Q1", "2021Q4")
        s97 = {L: eval_spell(qs, vals, "1997Q3", L) for L in (4, 8, 12)}
        s20 = {L: eval_spell(qs, vals, "2020Q1", L) for L in (4, 8, 12)}

        def is_fragile(sp: dict[int, tuple[float, str, int | None, int | None, str, str]]) -> bool:
            sts = {sp[L][1] for L in (4, 8, 12)}
            if len(sts) > 1:
                return True
            if next(iter(sts)) == "pulih":
                ds = [d for L in (4, 8, 12) if (d := sp[L][2]) is not None]
                assert len(ds) == 3
                return max(ds) - min(ds) > 4
            return False

        k1 = "ya" if p97_v > p20_v else "tidak"
        k2 = "ya" if m97 > m20 else "tidak"
        k3a = "ya" if p97_q == "1998Q3" else "tidak"
        k3b = "ya" if p20_q == "2020Q2" else "tidak"
        st97_8, d97_8, lb97_8 = s97[8][1], s97[8][2], s97[8][3]
        if st97_8 == "pulih":
            assert d97_8 is not None
            k4 = "ya" if d97_8 > 12 else "tidak"
        elif st97_8 == "tersensor":
            assert lb97_8 is not None
            k4 = "ya" if lb97_8 > 12 else "belum_dapat_diputuskan"
        else:
            k4 = "tidak"
        k5 = "ya" if s20[8][1] == "tersensor" else "tidak"
        k6_parts = [
            cmp_k6_one(s97[L][1], s97[L][2], s97[L][3], s20[L][1], s20[L][2], s20[L][3])
            for L in (4, 8, 12)
        ]
        k6 = combine_k6(k6_parts)
        late = [(q, v) for q, v in zip(qs, vals) if q >= "2003Q1"]
        top10 = [q for q, _ in sorted(late, key=lambda x: x[1], reverse=True)[:10]]
        return VersionSummary(
            p97=CaseTuple(p97_q, p97_v, m97, s97, is_fragile(s97)),
            p20=CaseTuple(p20_q, p20_v, m20, s20, is_fragile(s20)),
            conclusions={"K1": k1, "K2": k2, "K3a": k3a, "K3b": k3b, "K4": k4, "K5": k5, "K6": k6},
            top10=top10,
        )

    versions = {
        "tingkat": (q_t, idx_t),
        "indeks_1_0_csv": (q_t, [locked_csv[q] for q in q_t]),
        "selisih": (q_s, idx_s),
        "riil": (q_r, idx_r),
        "selisih_skala_terkunci": (q_s, idx_sf),
        "riil_skala_terkunci": (q_r, idx_rf),
        "selisih_skala_terkunci_tak_dibulatkan": build_index(data_rows, "selisih", "terkunci", unrounded_stats)[:2],
        "riil_skala_terkunci_tak_dibulatkan": build_index(data_rows, "riil", "terkunci", unrounded_stats)[:2],
    }
    summaries = {k: summarize_version(*v) for k, v in versions.items()}

    # 2. Verify kesimpulan-dan-pemulihan-b07.csv
    kes_mismatches = 0
    max_diff_kes = 0.0
    with (b07 / "kesimpulan-dan-pemulihan-b07.csv").open(newline="") as f:
        kes_rows = list(csv.DictReader(f))
    for r in kes_rows:
        bag = r["bagian"]
        ver = r["versi"]
        if bag == "studi_kasus_dan_pemulihan":
            ct = summaries[ver].p97 if r["jendela_atau_id"] == "1997Q3-1999Q4" else summaries[ver].p20
            pq, pv, mv, sp, frag = ct.peak_q, ct.peak_val, ct.win_mean, ct.spells, ct.fragile
            assert r["triwulan_puncak"] == pq
            for a, b in [
                (float(r["nilai_puncak"]), pv),
                (float(r["rata_rata_jendela"]), mv),
                (float(r["baseline_4q"]), sp[4][0]),
                (float(r["baseline_8q"]), sp[8][0]),
                (float(r["baseline_12q"]), sp[12][0]),
            ]:
                d = abs(a - b)
                max_diff_kes = max(max_diff_kes, d)
                if d > 1e-6:
                    kes_mismatches += 1
            for L, col in ((4, "pulih_4q"), (8, "pulih_8q"), (12, "pulih_12q")):
                if r[col] != fmt_dur(sp[L][1], sp[L][2], sp[L][3]):
                    kes_mismatches += 1
            if r["tw_8q"] != sp[8][4] or r["tr_8q"] != sp[8][5]:
                kes_mismatches += 1
            if r["rapuh_antar_baseline"] != ("ya" if frag else "tidak"):
                kes_mismatches += 1
        elif bag == "kesimpulan_K":
            kid = r["jendela_atau_id"].split(":")[0]
            if r["nilai_kesimpulan"] != summaries[ver].conclusions[kid]:
                kes_mismatches += 1
    print(f"kesimpulan-dan-pemulihan-b07.csv: rows={len(kes_rows)}, max_abs_diff={max_diff_kes:.9f}, mismatches={kes_mismatches}")

    # 3. Verify puncak-dan-korelasi-b07.csv
    top_t = set(summaries["tingkat"].top10)
    t_map = dict(zip(q_t, idx_t))
    pk_mismatches = 0
    max_diff_pk = 0.0
    with (b07 / "puncak-dan-korelasi-b07.csv").open(newline="") as f:
        pk_rows = list(csv.DictReader(f))
    for r in pk_rows:
        ver = r["versi"]
        qs, vals = versions[ver]
        if r["bagian"] == "korelasi_vs_tingkat":
            samp = r["sampel"]
            if samp == "penuh":
                sel = list(range(len(qs)))
            elif samp == "tanpa_1997Q3_1999Q4":
                sel = [i for i, q in enumerate(qs) if not ("1997Q3" <= q <= "1999Q4")]
            else:
                sel = [i for i, q in enumerate(qs) if q >= "2003Q1"]
            xs = [t_map[qs[i]] for i in sel]
            ys = [vals[i] for i in sel]
            sp_v, pe_v = spearman(xs, ys), pearson(xs, ys)
            d1, d2 = abs(float(r["spearman_vs_tingkat"]) - sp_v), abs(float(r["pearson_vs_tingkat"]) - pe_v)
            max_diff_pk = max(max_diff_pk, d1, d2)
            if int(r["n"]) != len(sel) or d1 > 1e-6 or d2 > 1e-6:
                pk_mismatches += 1
        elif r["bagian"] == "top10_sejak_2003":
            top_v = set(summaries[ver].top10)
            overlap = len(top_t & top_v)
            enter = ";".join(sorted(top_v - top_t))
            leave = ";".join(sorted(top_t - top_v))
            if int(r["irisan_top10_vs_tingkat"]) != overlap or r["triwulan_masuk_vs_tingkat"] != enter or r["triwulan_keluar_vs_tingkat"] != leave:
                pk_mismatches += 1
    print(f"puncak-dan-korelasi-b07.csv: rows={len(pk_rows)}, max_abs_diff={max_diff_pk:.9f}, mismatches={pk_mismatches}")

    # 4. Verify rerata-5tahun-b07.csv
    infl_map = {str(r["triwulan"]): float(r["infl"]) for r in data_rows}
    ver_full = {
        "tingkat": (q_t, idx_t, cb_t, rb_t),
        "selisih": (q_s, idx_s, cb_s, rb_s),
        "riil": (q_r, idx_r, cb_r, rb_r),
    }
    r5_mismatches = 0
    max_diff_r5 = 0.0
    with (b07 / "rerata-5tahun-b07.csv").open(newline="") as f:
        r5_rows = list(csv.DictReader(f))
    for r in r5_rows:
        qs, ivs, cbs, rbs = ver_full[r["versi"]]
        blk = int(r["blok_5tahun"])
        sel = [i for i, q in enumerate(qs) if (int(q[:4]) // 5) * 5 == blk]
        if int(r["n_triwulan"]) != len(sel):
            r5_mismatches += 1
        m_idx = mean([ivs[i] for i in sel])
        m_cb = mean([cbs[i] for i in sel])
        m_other = mean([ivs[i] - cbs[i] for i in sel])
        m_raw = mean([rbs[i] for i in sel])
        m_inf = mean([infl_map[qs[i]] for i in sel])
        for a, b in [
            (float(r["rerata_indeks"]), m_idx),
            (float(r["rerata_kontribusi_bunga"]), m_cb),
            (float(r["rerata_kontribusi_4_indikator_lain"]), m_other),
            (float(r["rerata_ukuran_bunga_mentah"]), m_raw),
            (float(r["rerata_infl"]), m_inf),
        ]:
            d = abs(a - b)
            max_diff_r5 = max(max_diff_r5, d)
            if d > 1e-6:
                r5_mismatches += 1
    print(f"rerata-5tahun-b07.csv: rows={len(r5_rows)}, max_abs_diff={max_diff_r5:.9f}, mismatches={r5_mismatches}")

    # 5. Verify sensitivitas-9versi-b07.csv
    g9_mismatches = 0
    max_diff_g9 = 0.0
    with (b07 / "sensitivitas-9versi-b07.csv").open(newline="") as f:
        g9_rows = list(csv.DictReader(f))
    for r in g9_rows:
        rm, cm = r["ukuran_bunga"], r["versi_kredit"]
        qs, vals, _, _ = build_index(data_rows, rm, cm)
        s = summarize_version(qs, vals)
        qs_f, vals_f, _, _ = build_index(data_rows, rm, cm, param_stats)
        s_f = summarize_version(qs_f, vals_f)
        p97_q, p97_v, m97, sp97, fr97 = s.p97.peak_q, s.p97.peak_val, s.p97.win_mean, s.p97.spells, s.p97.fragile
        p20_q, p20_v, m20, sp20, fr20 = s.p20.peak_q, s.p20.peak_val, s.p20.win_mean, s.p20.spells, s.p20.fragile
        kmap = s.conclusions
        p97_str = "/".join(fmt_dur(sp97[L][1], sp97[L][2], sp97[L][3]) for L in (4, 8, 12))
        p20_str = "/".join(fmt_dur(sp20[L][1], sp20[L][2], sp20[L][3]) for L in (4, 8, 12))
        sp_full = spearman([t_map[q] for q in qs], vals)
        ov = len(top_t & set(s.top10))
        k_diff = [k for k in ("K1", "K2", "K3a", "K3b", "K4", "K5", "K6") if s.conclusions[k] != s_f.conclusions[k]]
        k_diff_str = "tidak_ada" if not k_diff else ",".join(k_diff)
        for a, b in [
            (float(r["nilai_puncak_1997"]), p97_v),
            (float(r["rerata_1997"]), m97),
            (float(r["nilai_puncak_2020"]), p20_v),
            (float(r["rerata_2020"]), m20),
            (float(r["spearman_penuh_vs_tingkat_terkunci"]), sp_full),
        ]:
            d = abs(a - b)
            max_diff_g9 = max(max_diff_g9, d)
            if d > 1e-6:
                g9_mismatches += 1
        if (
            int(r["n_obs"]) != len(qs)
            or r["puncak_1997"] != p97_q
            or r["puncak_2020"] != p20_q
            or r["pulih_1997_4_8_12q"] != p97_str
            or r["pulih_2020_4_8_12q"] != p20_str
            or r["rapuh_1997"] != ("ya" if fr97 else "tidak")
            or r["rapuh_2020"] != ("ya" if fr20 else "tidak")
            or r["K1_hampir_pasti"] != kmap["K1"]
            or any(r[k] != kmap[k] for k in ("K2", "K3a", "K3b", "K4", "K5", "K6"))
            or int(r["irisan_top10_vs_tingkat_terkunci"]) != ov
            or r["k_berubah_jika_skala_terkunci"] != k_diff_str
        ):
            g9_mismatches += 1
    print(f"sensitivitas-9versi-b07.csv: rows={len(g9_rows)}, max_abs_diff={max_diff_g9:.9f}, mismatches={g9_mismatches}")

    # 6. Verify Rule H prose numbers
    sd_infl = std0([float(r["infl"]) for r in data_rows])
    sd_riil = std0([float(r["bunga"]) - float(r["infl"]) for r in data_rows])
    net_infl = 0.2 / sd_infl - 0.2 / sd_riil
    print(f"Rule H infl: sd_infl={sd_infl:.6f}, sd_riil={sd_riil:.6f}, direct={0.2/sd_infl:+.6f}, via_riil={-0.2/sd_riil:+.6f}, net={net_infl:+.6f}")

    bunga = [float(r["bunga"]) for r in data_rows]
    qs_all = [str(r["triwulan"]) for r in data_rows]
    rm20_all = [
        mean(bunga[max(0, i - 19) : i + 1]) if i >= 7 else None
        for i in range(len(bunga))
    ]
    pk_rm = max((v, qs_all[i]) for i, v in enumerate(rm20_all) if v is not None)
    neg_run = [q for q, g in zip(q_s, rb_s) if "1999Q3" <= q <= "2005Q3" and g < 0]
    gap_map = dict(zip(q_s, rb_s))
    print(
        f"Rule H selisih: peak_rm20={pk_rm[1]} ({pk_rm[0]:.4f}), "
        f"1999Q3={gap_map['1999Q3']:.4f}, 2000Q1={gap_map['2000Q1']:.4f}, "
        f"2005Q3={gap_map['2005Q3']:.4f}, 2005Q4={gap_map['2005Q4']:.4f}, "
        f"consec_neg_99Q3_05Q3={len(neg_run)}"
    )

    total_mismatches = mismatches + kes_mismatches + pk_mismatches + r5_mismatches + g9_mismatches
    print(f"TOTAL_MISMATCHES={total_mismatches}")
    if total_mismatches > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
