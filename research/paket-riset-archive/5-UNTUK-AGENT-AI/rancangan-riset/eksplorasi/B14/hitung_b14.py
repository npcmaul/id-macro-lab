"""Perhitungan B14: waktu pemulihan indikator setelah shock (1991Q1-2025Q4).

Hanya memakai pustaka standar Python 3.12 agar dapat dijalankan ulang secara
identik di Google Colab CPU maupun lingkungan lokal tanpa ketergantungan luar.
"""

from __future__ import annotations

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse
import csv
import hashlib
import json
import math
import tempfile
import zlib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TOL = 1e-12
BASELINES: tuple[int, ...] = (4, 8, 12)
EPS_WINDOWS: tuple[tuple[str, str, str], ...] = (
    ("1997-99", "1997Q3", "1999Q4"),
    ("2008-09", "2008Q3", "2009Q4"),
    ("2013-15", "2013Q3", "2015Q4"),
    ("2020-21", "2020Q1", "2021Q4"),
)
SHOCKS: tuple[str, ...] = ("1997Q3", "2008Q3", "2013Q3", "2020Q1")
NEXT_SHOCK: dict[str, str | None] = {
    "1997Q3": "2008Q3",
    "2008Q3": "2013Q3",
    "2013Q3": "2020Q1",
    "2020Q1": None,
}
EXPECTED_SIGNS: dict[str, float] = {
    "infl": 1.0,
    "pdb": -1.0,
    "kurs": 1.0,
    "kredit": -1.0,
    "bunga": 1.0,
}


@dataclass(frozen=True)
class SeriesSpec:
    seri: str
    sumber_kolom: str
    arah_memburuk: str
    tanda: float
    kelompok_transformasi: str
    tambahan: bool
    catatan: str


@dataclass(frozen=True)
class Spell:
    status: str
    baseline: float
    tw_idx: int | None
    tr_idx: int | None
    dur_shock: int | None
    dur_worse: int | None
    min_dur_shock: int | None
    min_dur_worse: int | None


@dataclass(frozen=True)
class KMResult:
    surv: dict[int, float]
    q50: int | None
    q90: int | None
    n_total: int
    n_worsened: int


SERIES_SPECS: tuple[SeriesSpec, ...] = (
    SeriesSpec(
        seri="infl",
        sumber_kolom="infl",
        arah_memburuk="naik",
        tanda=1.0,
        kelompok_transformasi="diff(4)",
        tambahan=False,
        catatan="perubahan 4 triwulan; efek basis 4 triwulan",
    ),
    SeriesSpec(
        seri="pdb",
        sumber_kolom="pdb",
        arah_memburuk="turun",
        tanda=-1.0,
        kelompok_transformasi="diff(4)",
        tambahan=False,
        catatan="pertumbuhan 4 triwulan; efek basis 4 triwulan",
    ),
    SeriesSpec(
        seri="kurs",
        sumber_kolom="kurs",
        arah_memburuk="naik",
        tanda=1.0,
        kelompok_transformasi="diff(1)",
        tambahan=False,
        catatan=(
            "PERINGATAN: perubahan log triwulanan; "
            "dapat pulih walau level rupiah tidak kembali"
        ),
    ),
    SeriesSpec(
        seri="kurs_kumulatif",
        sumber_kolom="kurs_kumulatif",
        arah_memburuk="naik",
        tanda=1.0,
        kelompok_transformasi="kumulatif_diff1",
        tambahan=True,
        catatan=(
            "BARIS TAMBAHAN: jumlah kumulatif kurs sejak 1991Q1 "
            "sebagai proksi level rupiah"
        ),
    ),
    SeriesSpec(
        seri="reer",
        sumber_kolom="reer",
        arah_memburuk="turun",
        tanda=-1.0,
        kelompok_transformasi="diff(1)",
        tambahan=False,
        catatan=(
            "PERINGATAN: perubahan log triwulanan (tanpa tanda terkunci); "
            "depresiasi riil = turun"
        ),
    ),
    SeriesSpec(
        seri="reer",
        sumber_kolom="reer",
        arah_memburuk="naik",
        tanda=1.0,
        kelompok_transformasi="diff(1)",
        tambahan=False,
        catatan=(
            "PERINGATAN: perubahan log triwulanan (tanpa tanda terkunci); "
            "apresiasi riil = naik"
        ),
    ),
    SeriesSpec(
        seri="kredit",
        sumber_kolom="kredit",
        arah_memburuk="turun",
        tanda=-1.0,
        kelompok_transformasi="diff(4)",
        tambahan=False,
        catatan="tanda parameter terkunci (diperdebatkan K07/A04); efek basis 4 triwulan",
    ),
    SeriesSpec(
        seri="kredit",
        sumber_kolom="kredit",
        arah_memburuk="naik",
        tanda=1.0,
        kelompok_transformasi="diff(4)",
        tambahan=False,
        catatan="arah sensitivitas (diperdebatkan K07/A04); efek basis 4 triwulan",
    ),
    SeriesSpec(
        seri="bunga",
        sumber_kolom="bunga",
        arah_memburuk="naik",
        tanda=1.0,
        kelompok_transformasi="level",
        tambahan=False,
        catatan="tingkat persen (bukan perubahan)",
    ),
    SeriesSpec(
        seri="index",
        sumber_kolom="index",
        arah_memburuk="naik",
        tanda=1.0,
        kelompok_transformasi="gabungan",
        tambahan=False,
        catatan="indeks kondisi makro 1.0 (bukan ukuran stres keuangan)",
    ),
)

CSV_COLUMNS: tuple[str, ...] = (
    "shock",
    "seri",
    "arah_memburuk",
    "kelompok_transformasi",
    "tambahan",
    "baseline_triwulan",
    "nilai_baseline",
    "status",
    "triwulan_pertama_memburuk",
    "triwulan_pulih",
    "durasi_dari_awal_shock",
    "durasi_dari_pertama_memburuk",
    "tersensor",
    "durasi_min_dari_awal",
    "durasi_min_dari_memburuk",
    "lewat_shock_berikutnya",
    "rapuh_antar_baseline",
    "alasan_rapuh",
    "plasebo_ketat_n",
    "plasebo_ketat_prop_memburuk",
    "plasebo_ketat_km_p50_tak_bersyarat",
    "plasebo_ketat_km_p90_tak_bersyarat",
    "plasebo_ketat_km_p50_bersyarat",
    "plasebo_ketat_km_p90_bersyarat",
    "plasebo_ketat_prop_lebih_cepat",
    "plasebo_bersih_n",
    "plasebo_bersih_km_p50_tak_bersyarat",
    "plasebo_bersih_km_p90_tak_bersyarat",
    "plasebo_literal_n",
    "plasebo_literal_km_p50_tak_bersyarat",
    "plasebo_literal_km_p90_tak_bersyarat",
    "putusan_ketat_8q",
    "putusan_bersih_8q",
    "putusan_literal_8q",
    "putusan_keseluruhan_8q",
    "catatan",
)


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def quarter_id(label: str) -> int:
    if len(label) != 6 or label[4] != "Q":
        raise ValueError(f"Format triwulan tidak sah: {label}")
    year = int(label[:4])
    qtr = int(label[5])
    if qtr < 1 or qtr > 4:
        raise ValueError(f"Nomor triwulan di luar 1..4: {label}")
    return year * 4 + (qtr - 1)


def load_inputs(
    kode_inti_dir: Path,
) -> tuple[list[str], dict[str, list[float]], dict[str, str]]:
    data_path = kode_inti_dir / "data-inti-1991-2025.csv"
    indeks_path = kode_inti_dir / "indeks-1.0.csv"
    param_path = kode_inti_dir / "parameter-indeks.json"

    data_bytes = data_path.read_bytes()
    indeks_bytes = indeks_path.read_bytes()
    param_bytes = param_path.read_bytes()

    params: dict[str, Any] = json.loads(param_bytes.decode("utf-8"))
    tanda_param: dict[str, float] = {k: float(v) for k, v in params["tanda"].items()}
    if tanda_param != EXPECTED_SIGNS:
        raise AssertionError(
            f"Tanda parameter berubah: {tanda_param} != {EXPECTED_SIGNS}"
        )

    triwulan: list[str] = []
    series: dict[str, list[float]] = {
        "infl": [],
        "pdb": [],
        "kurs": [],
        "reer": [],
        "kredit": [],
        "bunga": [],
    }
    with data_path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            triwulan.append(row["triwulan"])
            for col in series:
                series[col].append(float(row[col]))

    if len(triwulan) != 140:
        raise AssertionError(f"Jumlah baris bukan 140: {len(triwulan)}")
    if triwulan[0] != "1991Q1" or triwulan[-1] != "2025Q4":
        raise AssertionError(f"Rentang triwulan tidak sesuai: {triwulan[0]}..{triwulan[-1]}")
    base_qid = quarter_id(triwulan[0])
    for idx, label in enumerate(triwulan):
        if quarter_id(label) != base_qid + idx:
            raise AssertionError(f"Celah triwulan terdeteksi pada indeks {idx}: {label}")

    indeks_q: list[str] = []
    indeks_v: list[float] = []
    with indeks_path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            indeks_q.append(row["triwulan"])
            indeks_v.append(float(row["indeks"]))
    if indeks_q != triwulan:
        raise AssertionError("Daftar triwulan indeks-1.0.csv tidak cocok dengan data inti")

    series["index"] = indeks_v
    running = 0.0
    kurs_cum: list[float] = []
    for val in series["kurs"]:
        running += val
        kurs_cum.append(running)
    series["kurs_kumulatif"] = kurs_cum

    hashes = {
        "data": sha256_bytes(data_bytes),
        "indeks": sha256_bytes(indeks_bytes),
        "param": sha256_bytes(param_bytes),
    }
    return triwulan, series, hashes


def baseline_mean(vals: Sequence[float], t0: int, b_win: int) -> float:
    return math.fsum(vals[t0 - b_win : t0]) / float(b_win)


def verify_no_leakage(
    series: dict[str, list[float]],
    q_to_idx: dict[str, int],
) -> None:
    for shock in SHOCKS:
        t0 = q_to_idx[shock]
        for b_win in BASELINES:
            for vals in series.values():
                orig = baseline_mean(vals, t0, b_win)
                mutated = list(vals)
                for idx in range(t0, len(mutated)):
                    mutated[idx] = 9999999.0
                after = baseline_mean(mutated, t0, b_win)
                if orig != after:
                    raise AssertionError(
                        f"Kebocoran baseline terdeteksi pada {shock} B={b_win}"
                    )


def eval_spell(vals: Sequence[float], t0: int, b_win: int, tanda: float) -> Spell:
    n_obs = len(vals)
    base = baseline_mean(vals, t0, b_win)
    end_search = min(t0 + 4, n_obs - 1)

    tw_idx: int | None = None
    for idx in range(t0, end_search + 1):
        if tanda * (vals[idx] - base) > TOL:
            tw_idx = idx
            break

    if tw_idx is None:
        return Spell(
            status="tidak_memburuk",
            baseline=base,
            tw_idx=None,
            tr_idx=None,
            dur_shock=None,
            dur_worse=None,
            min_dur_shock=None,
            min_dur_worse=None,
        )

    tr_idx: int | None = None
    for idx in range(tw_idx + 1, n_obs - 1):
        cond_a = tanda * (vals[idx] - base) <= TOL
        cond_b = tanda * (vals[idx + 1] - base) <= TOL
        if cond_a and cond_b:
            tr_idx = idx
            break

    if tr_idx is not None:
        return Spell(
            status="pulih",
            baseline=base,
            tw_idx=tw_idx,
            tr_idx=tr_idx,
            dur_shock=tr_idx - t0,
            dur_worse=tr_idx - tw_idx,
            min_dur_shock=None,
            min_dur_worse=None,
        )

    if tw_idx < n_obs - 1 and tanda * (vals[n_obs - 1] - base) <= TOL:
        min_shock = (n_obs - 1) - t0
        min_worse = (n_obs - 1) - tw_idx
    else:
        min_shock = (n_obs - 1) - t0 + 1
        min_worse = (n_obs - 1) - tw_idx + 1

    return Spell(
        status="tersensor",
        baseline=base,
        tw_idx=tw_idx,
        tr_idx=None,
        dur_shock=None,
        dur_worse=None,
        min_dur_shock=min_shock,
        min_dur_worse=min_worse,
    )


def compute_km(spells: Sequence[Spell], conditional: bool) -> KMResult:
    worsened_count = sum(1 for sp in spells if sp.status != "tidak_memburuk")
    if conditional:
        chosen = [sp for sp in spells if sp.status != "tidak_memburuk"]
        k_start = 1
    else:
        chosen = list(spells)
        k_start = 0

    items: list[tuple[int, bool]] = []
    for sp in chosen:
        if sp.status == "tidak_memburuk":
            items.append((0, True))
        elif sp.status == "pulih":
            assert sp.dur_shock is not None
            items.append((sp.dur_shock, True))
        else:
            assert sp.min_dur_shock is not None
            items.append((sp.min_dur_shock - 1, False))

    if not items:
        return KMResult(
            surv={},
            q50=None,
            q90=None,
            n_total=len(spells),
            n_worsened=worsened_count,
        )

    k_max = max(t for t, _ in items)
    surv = 1.0
    s_map: dict[int, float] = {}
    for k in range(k_start, k_max + 1):
        n_k = sum(1 for t, _ in items if t >= k)
        if n_k == 0:
            break
        e_k = sum(1 for t, ev in items if ev and t == k)
        surv *= 1.0 - (float(e_k) / float(n_k))
        s_map[k] = surv

    q50: int | None = None
    q90: int | None = None
    for k in sorted(s_map):
        cdf = 1.0 - s_map[k]
        if q50 is None and cdf >= 0.50 - TOL:
            q50 = k
        if q90 is None and cdf >= 0.90 - TOL:
            q90 = k

    return KMResult(
        surv=s_map,
        q50=q50,
        q90=q90,
        n_total=len(spells),
        n_worsened=worsened_count,
    )


def format_quantile(val: int | None, empty_if_no_obs: bool, n_items: int) -> str:
    if empty_if_no_obs and n_items == 0:
        return ""
    if val is None:
        return "tersensor"
    if val == 0:
        return "tidak_memburuk"
    return str(val)


def share_faster_than(spell: Spell, km_uncond: KMResult) -> str:
    if spell.status == "tidak_memburuk":
        return "0.0000"
    if not km_uncond.surv:
        return ""

    if spell.status == "pulih":
        assert spell.dur_shock is not None
        dur = spell.dur_shock
        prefix = ""
    else:
        assert spell.min_dur_shock is not None
        dur = spell.min_dur_shock
        prefix = ">="

    target = dur - 1
    keys = sorted(km_uncond.surv)
    if target < keys[0]:
        return f"{prefix}0.0000"
    if target in km_uncond.surv:
        return f"{prefix}{1.0 - km_uncond.surv[target]:.4f}"
    tail_surv = km_uncond.surv[keys[-1]]
    if tail_surv <= TOL:
        return "1.0000"
    return f">={1.0 - tail_surv:.4f}"


def verdict_for_pool(spell: Spell, q90: int | None) -> str:
    if spell.status == "tidak_memburuk":
        return "biasa"
    if q90 is None:
        return "belum_dapat_diputuskan"
    if spell.status == "pulih":
        assert spell.dur_shock is not None
        return "biasa" if spell.dur_shock <= q90 else "tidak_biasa"
    assert spell.min_dur_shock is not None
    return "tidak_biasa" if spell.min_dur_shock > q90 else "belum_dapat_diputuskan"


def build_pools(
    triwulan: Sequence[str],
    q_to_idx: dict[str, int],
) -> tuple[list[int], list[int], dict[int, list[int]], dict[str, Any]]:
    eps_indices: set[int] = set()
    for _, start_q, end_q in EPS_WINDOWS:
        s_idx = q_to_idx[start_q]
        e_idx = q_to_idx[end_q]
        eps_indices.update(range(s_idx, e_idx + 1))

    shock_indices = [q_to_idx[s] for s in SHOCKS]
    n_obs = len(triwulan)

    pool_literal = [i for i in range(12, n_obs) if i not in eps_indices]
    lead_in = {
        i for i in pool_literal if any(t0 - 4 <= i <= t0 - 1 for t0 in shock_indices)
    }
    late_trunc = {i for i in pool_literal if i + 6 >= n_obs}
    pool_clean = [
        i for i in pool_literal if i not in lead_in and i not in late_trunc
    ]
    pool_strict: dict[int, list[int]] = {}
    for b_win in BASELINES:
        pool_strict[b_win] = [
            i
            for i in pool_clean
            if all(j not in eps_indices for j in range(i - b_win, i))
        ]

    assert len(pool_literal) == 94, f"pool_literal={len(pool_literal)} != 94"
    assert len(lead_in) == 16, f"lead_in={len(lead_in)} != 16"
    assert len(late_trunc) == 6, f"late_trunc={len(late_trunc)} != 6"
    assert len(pool_clean) == 72, f"pool_clean={len(pool_clean)} != 72"
    assert len(pool_strict[4]) == 56, f"pool_strict[4]={len(pool_strict[4])} != 56"
    assert len(pool_strict[8]) == 40, f"pool_strict[8]={len(pool_strict[8])} != 40"
    assert len(pool_strict[12]) == 28, f"pool_strict[12]={len(pool_strict[12])} != 28"

    pool_meta: dict[str, Any] = {
        "literal": len(pool_literal),
        "lead_in_excluded": len(lead_in),
        "late_trunc_excluded": len(late_trunc),
        "clean": len(pool_clean),
        "strict_4": len(pool_strict[4]),
        "strict_8": len(pool_strict[8]),
        "strict_12": len(pool_strict[12]),
        "lead_in_quarters": [triwulan[i] for i in sorted(lead_in)],
        "late_trunc_quarters": [triwulan[i] for i in sorted(late_trunc)],
    }
    return pool_literal, pool_clean, pool_strict, pool_meta


def fragility_flag(spells_by_b: dict[int, Spell]) -> tuple[str, str]:
    statuses = {spells_by_b[b].status for b in BASELINES}
    if len(statuses) > 1:
        return "ya", "beda_status"
    if statuses == {"pulih"}:
        d_shock: list[int] = []
        d_worse: list[int] = []
        for b_win in BASELINES:
            sp = spells_by_b[b_win]
            ds = sp.dur_shock
            dw = sp.dur_worse
            if ds is not None:
                d_shock.append(ds)
            if dw is not None:
                d_worse.append(dw)
        span_shock = max(d_shock) - min(d_shock)
        span_worse = max(d_worse) - min(d_worse)
        if span_shock > 4 or span_worse > 4:
            return "ya", "selisih_durasi>4"
    return "tidak", ""


def overlap_flag(
    shock: str,
    spell: Spell,
    triwulan: Sequence[str],
    q_to_idx: dict[str, int],
) -> str:
    next_q = NEXT_SHOCK[shock]
    if next_q is None:
        return "tidak_berlaku"
    if spell.status == "tidak_memburuk":
        return "tidak_berlaku"
    next_idx = q_to_idx[next_q]
    if spell.status == "pulih":
        assert spell.tr_idx is not None
        return "ya" if spell.tr_idx >= next_idx else "tidak"
    return "ya" if (len(triwulan) - 1) >= next_idx else "tidak"


def run_analysis(kode_inti_dir: Path, out_csv: Path) -> tuple[str, dict[str, Any]]:
    triwulan, series, input_hashes = load_inputs(kode_inti_dir)
    q_to_idx = {q: idx for idx, q in enumerate(triwulan)}
    verify_no_leakage(series, q_to_idx)
    pool_literal, pool_clean, pool_strict, pool_meta = build_pools(triwulan, q_to_idx)

    # Pra-hitung semua kurva Kaplan-Meier untuk tiap seri-arah, baseline, dan kolam
    km_cache: dict[tuple[str, str, int, str], tuple[KMResult, KMResult]] = {}
    for spec in SERIES_SPECS:
        vals = series[spec.sumber_kolom]
        for b_win in BASELINES:
            for pool_name, indices in (
                ("ketat", pool_strict[b_win]),
                ("bersih", pool_clean),
                ("literal", pool_literal),
            ):
                p_spells = [eval_spell(vals, i, b_win, spec.tanda) for i in indices]
                km_u = compute_km(p_spells, conditional=False)
                km_c = compute_km(p_spells, conditional=True)
                km_cache[(spec.seri, spec.arah_memburuk, b_win, pool_name)] = (km_u, km_c)

    rows: list[dict[str, str]] = []
    for shock in SHOCKS:
        t0 = q_to_idx[shock]
        for spec in SERIES_SPECS:
            vals = series[spec.sumber_kolom]
            spells_by_b = {
                b_win: eval_spell(vals, t0, b_win, spec.tanda) for b_win in BASELINES
            }
            rapuh, alasan_rapuh = fragility_flag(spells_by_b)
            for b_win in BASELINES:
                sp = spells_by_b[b_win]
                km_ketat_u, km_ketat_c = km_cache[
                    (spec.seri, spec.arah_memburuk, b_win, "ketat")
                ]
                km_bersih_u, _ = km_cache[
                    (spec.seri, spec.arah_memburuk, b_win, "bersih")
                ]
                km_lit_u, _ = km_cache[
                    (spec.seri, spec.arah_memburuk, b_win, "literal")
                ]

                v_ketat = ""
                v_bersih = ""
                v_lit = ""
                v_all = ""
                if b_win == 8:
                    v_ketat = verdict_for_pool(sp, km_ketat_u.q90)
                    v_bersih = verdict_for_pool(sp, km_bersih_u.q90)
                    v_lit = verdict_for_pool(sp, km_lit_u.q90)
                    v_all = (
                        v_ketat
                        if v_ketat == v_bersih == v_lit
                        else "belum_dapat_diputuskan"
                    )

                prop_memburuk = float(km_ketat_u.n_worsened) / float(km_ketat_u.n_total)
                rows.append(
                    {
                        "shock": shock,
                        "seri": spec.seri,
                        "arah_memburuk": spec.arah_memburuk,
                        "kelompok_transformasi": spec.kelompok_transformasi,
                        "tambahan": "ya" if spec.tambahan else "tidak",
                        "baseline_triwulan": str(b_win),
                        "nilai_baseline": f"{sp.baseline:.6f}",
                        "status": sp.status,
                        "triwulan_pertama_memburuk": (
                            triwulan[sp.tw_idx] if sp.tw_idx is not None else ""
                        ),
                        "triwulan_pulih": (
                            triwulan[sp.tr_idx] if sp.tr_idx is not None else ""
                        ),
                        "durasi_dari_awal_shock": (
                            str(sp.dur_shock) if sp.dur_shock is not None else ""
                        ),
                        "durasi_dari_pertama_memburuk": (
                            str(sp.dur_worse) if sp.dur_worse is not None else ""
                        ),
                        "tersensor": "ya" if sp.status == "tersensor" else "tidak",
                        "durasi_min_dari_awal": (
                            str(sp.min_dur_shock)
                            if sp.min_dur_shock is not None
                            else ""
                        ),
                        "durasi_min_dari_memburuk": (
                            str(sp.min_dur_worse)
                            if sp.min_dur_worse is not None
                            else ""
                        ),
                        "lewat_shock_berikutnya": overlap_flag(
                            shock, sp, triwulan, q_to_idx
                        ),
                        "rapuh_antar_baseline": rapuh,
                        "alasan_rapuh": alasan_rapuh,
                        "plasebo_ketat_n": str(km_ketat_u.n_total),
                        "plasebo_ketat_prop_memburuk": f"{prop_memburuk:.4f}",
                        "plasebo_ketat_km_p50_tak_bersyarat": format_quantile(
                            km_ketat_u.q50, False, km_ketat_u.n_total
                        ),
                        "plasebo_ketat_km_p90_tak_bersyarat": format_quantile(
                            km_ketat_u.q90, False, km_ketat_u.n_total
                        ),
                        "plasebo_ketat_km_p50_bersyarat": format_quantile(
                            km_ketat_c.q50, True, km_ketat_c.n_worsened
                        ),
                        "plasebo_ketat_km_p90_bersyarat": format_quantile(
                            km_ketat_c.q90, True, km_ketat_c.n_worsened
                        ),
                        "plasebo_ketat_prop_lebih_cepat": share_faster_than(
                            sp, km_ketat_u
                        ),
                        "plasebo_bersih_n": str(km_bersih_u.n_total),
                        "plasebo_bersih_km_p50_tak_bersyarat": format_quantile(
                            km_bersih_u.q50, False, km_bersih_u.n_total
                        ),
                        "plasebo_bersih_km_p90_tak_bersyarat": format_quantile(
                            km_bersih_u.q90, False, km_bersih_u.n_total
                        ),
                        "plasebo_literal_n": str(km_lit_u.n_total),
                        "plasebo_literal_km_p50_tak_bersyarat": format_quantile(
                            km_lit_u.q50, False, km_lit_u.n_total
                        ),
                        "plasebo_literal_km_p90_tak_bersyarat": format_quantile(
                            km_lit_u.q90, False, km_lit_u.n_total
                        ),
                        "putusan_ketat_8q": v_ketat,
                        "putusan_bersih_8q": v_bersih,
                        "putusan_literal_8q": v_lit,
                        "putusan_keseluruhan_8q": v_all,
                        "catatan": spec.catatan,
                    }
                )

    for spec in SERIES_SPECS:
        for b_win in BASELINES:
            km_ketat_u, _ = km_cache[(spec.seri, spec.arah_memburuk, b_win, "ketat")]
            km_bersih_u, _ = km_cache[
                (spec.seri, spec.arah_memburuk, b_win, "bersih")
            ]
            km_lit_u, _ = km_cache[(spec.seri, spec.arah_memburuk, b_win, "literal")]
            prop_memburuk = float(km_ketat_u.n_worsened) / float(km_ketat_u.n_total)
            rows.append(
                {
                    "shock": "2026",
                    "seri": spec.seri,
                    "arah_memburuk": spec.arah_memburuk,
                    "kelompok_transformasi": spec.kelompok_transformasi,
                    "tambahan": "ya" if spec.tambahan else "tidak",
                    "baseline_triwulan": str(b_win),
                    "nilai_baseline": "",
                    "status": "tidak_dapat_dihitung",
                    "triwulan_pertama_memburuk": "",
                    "triwulan_pulih": "",
                    "durasi_dari_awal_shock": "",
                    "durasi_dari_pertama_memburuk": "",
                    "tersensor": "tidak_berlaku",
                    "durasi_min_dari_awal": "",
                    "durasi_min_dari_memburuk": "",
                    "lewat_shock_berikutnya": "tidak_berlaku",
                    "rapuh_antar_baseline": "tidak_berlaku",
                    "alasan_rapuh": "",
                    "plasebo_ketat_n": str(km_ketat_u.n_total),
                    "plasebo_ketat_prop_memburuk": f"{prop_memburuk:.4f}",
                    "plasebo_ketat_km_p50_tak_bersyarat": format_quantile(
                        km_ketat_u.q50, False, km_ketat_u.n_total
                    ),
                    "plasebo_ketat_km_p90_tak_bersyarat": format_quantile(
                        km_ketat_u.q90, False, km_ketat_u.n_total
                    ),
                    "plasebo_ketat_km_p50_bersyarat": "",
                    "plasebo_ketat_km_p90_bersyarat": "",
                    "plasebo_ketat_prop_lebih_cepat": "",
                    "plasebo_bersih_n": str(km_bersih_u.n_total),
                    "plasebo_bersih_km_p50_tak_bersyarat": format_quantile(
                        km_bersih_u.q50, False, km_bersih_u.n_total
                    ),
                    "plasebo_bersih_km_p90_tak_bersyarat": format_quantile(
                        km_bersih_u.q90, False, km_bersih_u.n_total
                    ),
                    "plasebo_literal_n": str(km_lit_u.n_total),
                    "plasebo_literal_km_p50_tak_bersyarat": format_quantile(
                        km_lit_u.q50, False, km_lit_u.n_total
                    ),
                    "plasebo_literal_km_p90_tak_bersyarat": format_quantile(
                        km_lit_u.q90, False, km_lit_u.n_total
                    ),
                    "putusan_ketat_8q": (
                        "tidak_dapat_dihitung" if b_win == 8 else ""
                    ),
                    "putusan_bersih_8q": (
                        "tidak_dapat_dihitung" if b_win == 8 else ""
                    ),
                    "putusan_literal_8q": (
                        "tidak_dapat_dihitung" if b_win == 8 else ""
                    ),
                    "putusan_keseluruhan_8q": (
                        "tidak_dapat_dihitung" if b_win == 8 else ""
                    ),
                    "catatan": "data inti berhenti di 2025Q4 dan arsip 2026 tertutup",
                }
            )

    assert len(rows) == 150, f"Jumlah baris hasil bukan 150: {len(rows)}"

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    csv_text = out_csv.read_text(encoding="utf-8")
    csv_sha = sha256_bytes(out_csv.read_bytes())

    placebo_8q: list[dict[str, Any]] = []
    for spec in SERIES_SPECS:
        k_u, k_c = km_cache[(spec.seri, spec.arah_memburuk, 8, "ketat")]
        b_u, b_c = km_cache[(spec.seri, spec.arah_memburuk, 8, "bersih")]
        l_u, l_c = km_cache[(spec.seri, spec.arah_memburuk, 8, "literal")]
        placebo_8q.append(
            {
                "seri": spec.seri,
                "arah": spec.arah_memburuk,
                "kelompok": spec.kelompok_transformasi,
                "ketat_n": k_u.n_total,
                "ketat_memburuk": k_u.n_worsened,
                "ketat_prop_memburuk": round(k_u.n_worsened / k_u.n_total, 4),
                "ketat_p50_u": format_quantile(k_u.q50, False, k_u.n_total),
                "ketat_p90_u": format_quantile(k_u.q90, False, k_u.n_total),
                "ketat_p50_c": format_quantile(k_c.q50, True, k_c.n_worsened),
                "ketat_p90_c": format_quantile(k_c.q90, True, k_c.n_worsened),
                "bersih_n": b_u.n_total,
                "bersih_memburuk": b_u.n_worsened,
                "bersih_p50_u": format_quantile(b_u.q50, False, b_u.n_total),
                "bersih_p90_u": format_quantile(b_u.q90, False, b_u.n_total),
                "bersih_p50_c": format_quantile(b_c.q50, True, b_c.n_worsened),
                "bersih_p90_c": format_quantile(b_c.q90, True, b_c.n_worsened),
                "literal_n": l_u.n_total,
                "literal_memburuk": l_u.n_worsened,
                "literal_p50_u": format_quantile(l_u.q50, False, l_u.n_total),
                "literal_p90_u": format_quantile(l_u.q90, False, l_u.n_total),
                "literal_p50_c": format_quantile(l_c.q50, True, l_c.n_worsened),
                "literal_p90_c": format_quantile(l_c.q90, True, l_c.n_worsened),
            }
        )

    summary: dict[str, Any] = {
        "input_hashes": input_hashes,
        "output_rows": len(rows),
        "csv_sha256": csv_sha,
        "pool_counts": pool_meta,
        "leakage_guard": "PASS",
        "placebo_8q": placebo_8q,
    }
    return csv_text, summary


def unpack_bundle_to_dir(paket_hex: str, root_dir: Path) -> Path:
    raw = zlib.decompress(bytes.fromhex(paket_hex.strip()))
    bundle: dict[str, str] = json.loads(raw.decode("utf-8"))
    kode_inti = root_dir / "kode-inti"
    kode_inti.mkdir(parents=True, exist_ok=True)
    for name in ("data-inti-1991-2025.csv", "indeks-1.0.csv", "parameter-indeks.json"):
        if name not in bundle:
            raise ValueError(f"Berkas hilang di paket input: {name}")
        (kode_inti / name).write_text(bundle[name], encoding="utf-8")
    return kode_inti


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Hitung tabel waktu pemulihan B14 secara deterministik."
    )
    parser.add_argument(
        "--akar",
        type=Path,
        default=None,
        help="Folder akar rancangan-riset (bawaan: dua tingkat di atas skrip).",
    )
    parser.add_argument(
        "--keluar",
        type=Path,
        default=None,
        help="Lokasi CSV keluaran (bawaan: pemulihan-b14.csv di folder skrip).",
    )
    parser.add_argument(
        "--paket-hex",
        type=str,
        default="",
        help="Paket input terkompresi (zlib+hex) untuk eksekusi Colab mandiri.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.paket_hex:
        with tempfile.TemporaryDirectory() as tmp:
            kode_inti_dir = unpack_bundle_to_dir(args.paket_hex, Path(tmp))
            colab_content = Path("/content")
            out_csv = (
                colab_content / "pemulihan-b14.csv"
                if colab_content.is_dir()
                else Path(tmp) / "pemulihan-b14.csv"
            )
            csv_text, summary = run_analysis(kode_inti_dir, out_csv)
    else:
        script_dir = Path(__file__).resolve().parent
        akar_dir = args.akar if args.akar is not None else script_dir.parents[1]
        kode_inti_dir = akar_dir / "kode-inti"
        out_csv = (
            args.keluar
            if args.keluar is not None
            else script_dir / "pemulihan-b14.csv"
        )
        csv_text, summary = run_analysis(kode_inti_dir, out_csv)

    print("===MULAI_CSV===")
    print(csv_text, end="")
    print("===AKHIR_CSV===")
    print("===MULAI_RINGKASAN===")
    print(json.dumps(summary, sort_keys=True, indent=2))
    print("===AKHIR_RINGKASAN===")
    print(f"INPUT_SHA256_DATA={summary['input_hashes']['data']}")
    print(f"INPUT_SHA256_INDEKS={summary['input_hashes']['indeks']}")
    print(f"INPUT_SHA256_PARAM={summary['input_hashes']['param']}")
    print(f"OUTPUT_ROWS={summary['output_rows']}")
    print(f"SHA256_CSV={summary['csv_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
