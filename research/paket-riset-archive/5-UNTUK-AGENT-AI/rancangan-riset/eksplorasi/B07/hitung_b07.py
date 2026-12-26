"""Perhitungan B07: ketahanan kesimpulan studi kasus terhadap tiga ukuran suku bunga.

Hanya memakai pustaka standar Python 3.12 agar dapat dijalankan ulang secara
bit-identik di Google Colab CPU maupun lingkungan lokal tanpa ketergantungan luar.
"""

from __future__ import annotations

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse
import csv
import hashlib
import io
import json
import math
import tempfile
import zlib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TOL = 1e-12
ROUNDING_TOL = 0.00005 + 1e-12
BASELINES: tuple[int, ...] = (4, 8, 12)
ROLLING_WINDOW = 20
ROLLING_MIN_PERIODS = 8
INDICATORS: tuple[str, ...] = ("infl", "pdb", "kurs", "kredit", "bunga")
NON_RATE_INDICATORS: tuple[str, ...] = ("infl", "pdb", "kurs", "kredit")
EXPECTED_SIGNS: dict[str, float] = {
    "infl": 1.0,
    "pdb": -1.0,
    "kurs": 1.0,
    "kredit": -1.0,
    "bunga": 1.0,
}
RATE_ORDER: tuple[str, ...] = ("tingkat", "selisih", "riil")
CREDIT_ORDER: tuple[str, ...] = ("terkunci", "tanda_kredit_dibalik", "tanpa_kredit")
VERDICT_IDS: tuple[str, ...] = ("K2", "K3a", "K3b", "K4", "K5", "K6")
ALL_K_IDS: tuple[str, ...] = ("K1", "K2", "K3a", "K3b", "K4", "K5", "K6")
K_DESC: dict[str, str] = {
    "K1": "nilai_puncak_1997_lebih_tinggi_dari_2020_hampir_pasti",
    "K2": "rerata_jendela_1997_lebih_tinggi_dari_2020",
    "K3a": "triwulan_puncak_1997_adalah_1998Q3",
    "K3b": "triwulan_puncak_2020_adalah_2020Q2",
    "K4": "pulih_1997Q3_baseline_8q_lebih_dari_12q",
    "K5": "2020Q1_baseline_8q_tersensor_sampai_2025Q4",
    "K6": "pulih_1997Q3_lebih_lama_dari_2020Q1_pada_4_8_12q",
}
CASE_WINDOWS: tuple[tuple[str, str, str], ...] = (
    ("1997Q3-1999Q4", "1997Q3", "1999Q4"),
    ("2020Q1-2021Q4", "2020Q1", "2021Q4"),
)
C7_REF_5YR: dict[int, float] = {
    1990: -0.09,
    1995: 0.84,
    2000: 0.12,
    2005: -0.13,
    2010: -0.30,
    2015: -0.24,
    2020: -0.17,
    2025: -0.28,
}
OUT_FILENAMES: tuple[str, ...] = (
    "seri-indeks-b07.csv",
    "kesimpulan-dan-pemulihan-b07.csv",
    "puncak-dan-korelasi-b07.csv",
    "rerata-5tahun-b07.csv",
    "sensitivitas-9versi-b07.csv",
)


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
class IndexBuild:
    name: str
    rate_type: str
    scaling_mode: str
    credit_mode: str
    quarters: tuple[str, ...]
    q_to_idx: dict[str, int]
    values: tuple[float, ...]
    rate_contrib: tuple[float, ...]
    other_contrib: tuple[float, ...]
    raw_rate: tuple[float, ...]
    means: dict[str, float]
    stds: dict[str, float]


@dataclass(frozen=True)
class CaseStats:
    name: str
    window: str
    anchor_shock: str
    peak_q: str
    peak_val: float
    win_mean: float
    spells: dict[int, Spell]
    fragile: str
    fragile_reason: str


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


def build_expected_quarters(start_q: str, end_q: str) -> list[str]:
    start_id = quarter_id(start_q)
    end_id = quarter_id(end_q)
    return [f"{qid // 4:04d}Q{(qid % 4) + 1}" for qid in range(start_id, end_id + 1)]


def load_core_inputs(
    kode_inti_dir: Path,
) -> tuple[list[str], dict[str, list[float]], dict[str, Any], dict[str, str]]:
    data_path = kode_inti_dir / "data-inti-1991-2025.csv"
    indeks_path = kode_inti_dir / "indeks-1.0.csv"
    param_path = kode_inti_dir / "parameter-indeks.json"

    data_bytes = data_path.read_bytes()
    indeks_bytes = indeks_path.read_bytes()
    param_bytes = param_path.read_bytes()

    params: dict[str, Any] = json.loads(param_bytes.decode("utf-8"))
    tanda_param: dict[str, float] = {k: float(v) for k, v in params["tanda"].items()}
    if tanda_param != EXPECTED_SIGNS:
        raise AssertionError(f"Tanda parameter berubah: {tanda_param} != {EXPECTED_SIGNS}")
    if tuple(params["indikator"]) != INDICATORS:
        raise AssertionError(f"Daftar indikator berubah: {params['indikator']}")

    triwulan: list[str] = []
    series: dict[str, list[float]] = {c: [] for c in (*INDICATORS, "reer")}
    with data_path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            q_label = row["triwulan"].strip()
            if int(q_label[:4]) >= 2026:
                raise AssertionError(f"Ditemukan baris tahun >= 2026: {q_label}")
            triwulan.append(q_label)
            for col in series:
                raw_v = row[col].strip()
                if raw_v == "":
                    raise AssertionError(f"Nilai kosong pada {col} {q_label}")
                val = float(raw_v)
                if not math.isfinite(val):
                    raise AssertionError(f"Nilai tidak berhingga pada {col} {q_label}")
                series[col].append(val)

    expected_core = build_expected_quarters("1991Q1", "2025Q4")
    if triwulan != expected_core:
        raise AssertionError(f"Cakupan data inti bukan 1991Q1..2025Q4 (n={len(triwulan)})")

    indeks_q: list[str] = []
    indeks_v: list[float] = []
    with indeks_path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            indeks_q.append(row["triwulan"].strip())
            indeks_v.append(float(row["indeks"]))
    if indeks_q != triwulan:
        raise AssertionError("Daftar triwulan indeks-1.0.csv tidak cocok dengan data inti")

    series["indeks_1_0_csv"] = indeks_v
    hashes = {
        "data": sha256_bytes(data_bytes),
        "indeks": sha256_bytes(indeks_bytes),
        "param": sha256_bytes(param_bytes),
    }
    return triwulan, series, params, hashes


def mean_and_pop_std(vals: Sequence[float]) -> tuple[float, float]:
    n = len(vals)
    if n < 2:
        raise ValueError("Statistik pembakuan memerlukan minimal 2 observasi")
    mu = math.fsum(vals) / float(n)
    var = math.fsum((v - mu) * (v - mu) for v in vals) / float(n)
    return mu, math.sqrt(var)


def rolling_mean_trailing(
    vals: Sequence[float],
    window: int,
    min_periods: int,
) -> list[float | None]:
    out: list[float | None] = []
    for i in range(len(vals)):
        start = max(0, i - window + 1)
        chunk = vals[start : i + 1]
        if len(chunk) < min_periods:
            out.append(None)
        else:
            out.append(math.fsum(chunk) / float(len(chunk)))
    return out


def compute_rate_gap_series(
    bunga: Sequence[float],
) -> tuple[list[float | None], list[float | None]]:
    roll_means = rolling_mean_trailing(bunga, ROLLING_WINDOW, ROLLING_MIN_PERIODS)
    gaps: list[float | None] = [
        None if rm is None else b_val - rm
        for b_val, rm in zip(bunga, roll_means, strict=True)
    ]
    return roll_means, gaps


def verify_no_lookahead(
    bunga: Sequence[float],
    gaps_orig: Sequence[float | None],
    index_builds: Sequence[IndexBuild],
) -> None:
    """Prove trailing 20Q gap and pre-shock baselines ignore future values."""
    n_obs = len(bunga)
    for t_idx in range(n_obs):
        expected_gap = gaps_orig[t_idx]
        if expected_gap is None:
            continue
        if t_idx < n_obs - 1:
            for sentinel in (9999999.0, -9999999.0):
                mut = list(bunga)
                for j in range(t_idx + 1, n_obs):
                    mut[j] = sentinel
                _, mut_gaps = compute_rate_gap_series(mut)
                if mut_gaps[t_idx] != expected_gap:
                    raise AssertionError(
                        f"Kebocoran bunga selisih pada idx={t_idx} sentinel={sentinel}"
                    )
        else:
            mut_ext = [*bunga, 9999999.0, -9999999.0, 9999999.0, 0.0]
            _, mut_gaps = compute_rate_gap_series(mut_ext)
            if mut_gaps[t_idx] != expected_gap:
                raise AssertionError("Kebocoran bunga selisih saat 2026 palsu ditambah")

    for build in index_builds:
        for _, start_q, _ in CASE_WINDOWS:
            t0 = build.q_to_idx[start_q]
            for b_win in BASELINES:
                orig_base = baseline_mean(build.values, t0, b_win)
                mut_vals = list(build.values)
                for j in range(t0, len(mut_vals)):
                    mut_vals[j] = 9999999.0
                if baseline_mean(mut_vals, t0, b_win) != orig_base:
                    raise AssertionError(
                        f"Kebocoran baseline pada {build.name} {start_q} B={b_win}"
                    )


def pearson_corr(xs: Sequence[float], ys: Sequence[float]) -> float:
    n = len(xs)
    if n != len(ys) or n < 2:
        raise ValueError("Panjang seri Pearson tidak sah")
    mx = math.fsum(xs) / float(n)
    my = math.fsum(ys) / float(n)
    num = math.fsum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    dx = math.fsum((x - mx) * (x - mx) for x in xs)
    dy = math.fsum((y - my) * (y - my) for y in ys)
    denom = math.sqrt(dx * dy)
    if denom == 0.0:
        return 0.0
    return num / denom


def average_ranks(vals: Sequence[float]) -> list[float]:
    n = len(vals)
    indexed = sorted(enumerate(vals), key=lambda pair: pair[1])
    ranks: list[float] = [0.0] * n
    pos = 0
    while pos < n:
        end = pos + 1
        while end < n and indexed[end][1] == indexed[pos][1]:
            end += 1
        avg_rank = 0.5 * float(pos + 1 + end)
        for k in range(pos, end):
            ranks[indexed[k][0]] = avg_rank
        pos = end
    return ranks


def spearman_corr(xs: Sequence[float], ys: Sequence[float]) -> float:
    return pearson_corr(average_ranks(xs), average_ranks(ys))


def baseline_mean(vals: Sequence[float], t0: int, b_win: int) -> float:
    if t0 < b_win:
        raise AssertionError(f"Baseline tidak cukup: t0={t0}, b_win={b_win}")
    return math.fsum(vals[t0 - b_win : t0]) / float(b_win)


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
        return Spell("tidak_memburuk", base, None, None, None, None, None, None)

    tr_idx: int | None = None
    for idx in range(tw_idx + 1, n_obs - 1):
        if tanda * (vals[idx] - base) <= TOL and tanda * (vals[idx + 1] - base) <= TOL:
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


def format_spell_short(sp: Spell) -> str:
    if sp.status == "tidak_memburuk":
        return "tidak_memburuk"
    if sp.status == "pulih":
        assert sp.dur_shock is not None
        return str(sp.dur_shock)
    assert sp.min_dur_shock is not None
    return f">={sp.min_dur_shock}"


def spell_definitely_longer(a: Spell, b: Spell) -> str:
    """Return 'ya' if dur(a) strictly exceeds dur(b), 'tidak', or 'belum_dapat_diputuskan'."""
    if a.status == "tidak_memburuk":
        return "tidak"
    if b.status == "tidak_memburuk":
        return "ya"
    if a.status == "pulih" and b.status == "pulih":
        assert a.dur_shock is not None and b.dur_shock is not None
        return "ya" if a.dur_shock > b.dur_shock else "tidak"
    if a.status == "tersensor" and b.status == "pulih":
        assert a.min_dur_shock is not None and b.dur_shock is not None
        return "ya" if a.min_dur_shock > b.dur_shock else "belum_dapat_diputuskan"
    if a.status == "pulih" and b.status == "tersensor":
        assert a.dur_shock is not None and b.min_dur_shock is not None
        return "tidak" if a.dur_shock <= b.min_dur_shock else "belum_dapat_diputuskan"
    return "belum_dapat_diputuskan"


def fragility_flag(spells_by_b: dict[int, Spell]) -> tuple[str, str]:
    statuses = {spells_by_b[b].status for b in BASELINES}
    if len(statuses) > 1:
        return "ya", "beda_status"
    if statuses == {"pulih"}:
        d_shock: list[int] = []
        d_worse: list[int] = []
        for b_win in BASELINES:
            sp = spells_by_b[b_win]
            if sp.dur_shock is not None:
                d_shock.append(sp.dur_shock)
            if sp.dur_worse is not None:
                d_worse.append(sp.dur_worse)
        if (max(d_shock) - min(d_shock) > 4) or (max(d_worse) - min(d_worse) > 4):
            return "ya", "selisih_durasi>4"
    return "tidak", ""


def build_index_variant(
    name: str,
    rate_type: str,
    scaling_mode: str,
    credit_mode: str,
    core_q: Sequence[str],
    core_series: dict[str, list[float]],
    rate_raw_all: Sequence[float | None],
    locked_means: dict[str, float],
    locked_stds: dict[str, float],
) -> IndexBuild:
    keep_idx = [i for i, rv in enumerate(rate_raw_all) if rv is not None]
    quarters = tuple(core_q[i] for i in keep_idx)
    q_to_idx = {q: pos for pos, q in enumerate(quarters)}
    raw_rate: list[float] = []
    for i in keep_idx:
        rv = rate_raw_all[i]
        assert rv is not None
        raw_rate.append(rv)

    active_cols: tuple[str, ...] = (
        ("infl", "pdb", "kurs", "bunga") if credit_mode == "tanpa_kredit" else INDICATORS
    )
    signs = dict(EXPECTED_SIGNS)
    if credit_mode == "tanda_kredit_dibalik":
        signs["kredit"] = 1.0

    means: dict[str, float] = {}
    stds: dict[str, float] = {}
    for col in active_cols:
        if col == "bunga":
            mu_b, sd_b = mean_and_pop_std(raw_rate)
            means[col] = mu_b
            stds[col] = sd_b
        elif scaling_mode == "skala_sendiri":
            col_vals = [core_series[col][i] for i in keep_idx]
            mu_c, sd_c = mean_and_pop_std(col_vals)
            means[col] = mu_c
            stds[col] = sd_c
        elif scaling_mode == "skala_terkunci_param":
            means[col] = locked_means[col]
            stds[col] = locked_stds[col]
        elif scaling_mode == "skala_terkunci_tak_dibulatkan":
            mu_f, sd_f = mean_and_pop_std(core_series[col])
            means[col] = mu_f
            stds[col] = sd_f
        else:
            raise ValueError(f"Mode pembakuan tidak dikenal: {scaling_mode}")

    weight = 1.0 / float(len(active_cols))
    vals: list[float] = []
    r_contrib: list[float] = []
    o_contrib: list[float] = []
    for pos, src_i in enumerate(keep_idx):
        zc_b = ((raw_rate[pos] - means["bunga"]) / stds["bunga"]) * signs["bunga"] * weight
        other = 0.0
        for col in active_cols:
            if col == "bunga":
                continue
            other += (
                ((core_series[col][src_i] - means[col]) / stds[col]) * signs[col] * weight
            )
        r_contrib.append(zc_b)
        o_contrib.append(other)
        vals.append(zc_b + other)

    return IndexBuild(
        name=name,
        rate_type=rate_type,
        scaling_mode=scaling_mode,
        credit_mode=credit_mode,
        quarters=quarters,
        q_to_idx=q_to_idx,
        values=tuple(vals),
        rate_contrib=tuple(r_contrib),
        other_contrib=tuple(o_contrib),
        raw_rate=tuple(raw_rate),
        means=means,
        stds=stds,
    )


def evaluate_case_pair(build: IndexBuild) -> tuple[CaseStats, CaseStats]:
    out: list[CaseStats] = []
    for win_label, start_q, end_q in CASE_WINDOWS:
        s_i = build.q_to_idx[start_q]
        e_i = build.q_to_idx[end_q]
        # Verify exact pre-shock window alignment even on selisih (N=133)
        expected_pre = build_expected_quarters(
            f"{int(start_q[:4]) - 3:04d}Q{start_q[5]}",
            build.quarters[s_i - 1],
        )
        assert list(build.quarters[s_i - 12 : s_i]) == expected_pre, (
            f"Jendela pra-shock bergeser pada {build.name} {start_q}"
        )
        peak_i = max(range(s_i, e_i + 1), key=lambda idx: (build.values[idx], -idx))
        win_mean = math.fsum(build.values[s_i : e_i + 1]) / float(e_i - s_i + 1)
        spells = {b: eval_spell(build.values, s_i, b, 1.0) for b in BASELINES}
        frag, reason = fragility_flag(spells)
        out.append(
            CaseStats(
                name=build.name,
                window=win_label,
                anchor_shock=start_q,
                peak_q=build.quarters[peak_i],
                peak_val=build.values[peak_i],
                win_mean=win_mean,
                spells=spells,
                fragile=frag,
                fragile_reason=reason,
            )
        )
    return out[0], out[1]


def eval_conclusions(c97: CaseStats, c20: CaseStats) -> tuple[dict[str, str], dict[str, str]]:
    res: dict[str, str] = {}
    det: dict[str, str] = {}

    res["K1"] = "ya" if c97.peak_val > c20.peak_val else "tidak"
    det["K1"] = f"{c97.peak_val:.4f}_vs_{c20.peak_val:.4f} (hampir_pasti_A25)"

    res["K2"] = "ya" if c97.win_mean > c20.win_mean else "tidak"
    det["K2"] = f"{c97.win_mean:.4f}_vs_{c20.win_mean:.4f}"

    res["K3a"] = "ya" if c97.peak_q == "1998Q3" else "tidak"
    det["K3a"] = f"{c97.peak_q}_vs_1998Q3"

    res["K3b"] = "ya" if c20.peak_q == "2020Q2" else "tidak"
    det["K3b"] = f"{c20.peak_q}_vs_2020Q2"

    sp97_8 = c97.spells[8]
    if sp97_8.status == "pulih":
        assert sp97_8.dur_shock is not None
        res["K4"] = "ya" if sp97_8.dur_shock > 12 else "tidak"
        det["K4"] = f"8q={sp97_8.dur_shock}"
    elif sp97_8.status == "tersensor":
        assert sp97_8.min_dur_shock is not None
        res["K4"] = "ya" if sp97_8.min_dur_shock > 12 else "belum_dapat_diputuskan"
        det["K4"] = f"8q>={sp97_8.min_dur_shock}"
    else:
        res["K4"] = "tidak"
        det["K4"] = "8q=tidak_memburuk"

    sp20_8 = c20.spells[8]
    res["K5"] = "ya" if sp20_8.status == "tersensor" else "tidak"
    det["K5"] = f"8q={format_spell_short(sp20_8)}"

    checks = [spell_definitely_longer(c97.spells[b], c20.spells[b]) for b in BASELINES]
    if all(ch == "ya" for ch in checks):
        res["K6"] = "ya"
    elif any(ch == "tidak" for ch in checks):
        res["K6"] = "tidak"
    else:
        res["K6"] = "belum_dapat_diputuskan"
    det["K6"] = f"4/8/12={','.join(checks)}"
    return res, det


def top10_since_2003(build: IndexBuild) -> list[tuple[str, float]]:
    late_start = build.q_to_idx["2003Q1"]
    ranked = sorted(
        range(late_start, len(build.quarters)),
        key=lambda i: (-build.values[i], i),
    )[:10]
    return [(build.quarters[i], build.values[i]) for i in ranked]


def align_and_corr(
    base_build: IndexBuild,
    comp_build: IndexBuild,
    sample_filter: str,
) -> tuple[int, float, float]:
    xs: list[float] = []
    ys: list[float] = []
    for pos, q in enumerate(comp_build.quarters):
        if sample_filter == "tanpa_1997Q3_1999Q4" and "1997Q3" <= q <= "1999Q4":
            continue
        if sample_filter == "sejak_2003Q1" and q < "2003Q1":
            continue
        base_pos = base_build.q_to_idx[q]
        xs.append(base_build.values[base_pos])
        ys.append(comp_build.values[pos])
    return len(xs), spearman_corr(xs, ys), pearson_corr(xs, ys)


def write_csv_string(fieldnames: Sequence[str], rows: Sequence[dict[str, str]]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def run_analysis(kode_inti_dir: Path, out_dir: Path) -> tuple[dict[str, str], dict[str, Any]]:
    core_q, core_series, params, core_hashes = load_core_inputs(kode_inti_dir)
    locked_means: dict[str, float] = {k: float(v) for k, v in params["rata_rata"].items()}
    locked_stds: dict[str, float] = {k: float(v) for k, v in params["simpangan_baku"].items()}

    bunga_raw = core_series["bunga"]
    infl_raw = core_series["infl"]
    roll_means, gap_raw = compute_rate_gap_series(bunga_raw)
    real_raw: list[float | None] = [b - inf for b, inf in zip(bunga_raw, infl_raw, strict=True)]
    rate_raw_map: dict[str, list[float | None]] = {
        "tingkat": [float(v) for v in bunga_raw],
        "selisih": gap_raw,
        "riil": real_raw,
    }

    # Main 3 rate versions (Rule B: own mean and std(ddof=0) on available rows, matching c7.py)
    main_builds: dict[str, IndexBuild] = {
        r: build_index_variant(
            r, r, "skala_sendiri", "terkunci", core_q, core_series,
            rate_raw_map[r], locked_means, locked_stds,
        )
        for r in RATE_ORDER
    }
    # Rule C fixed-scaling side checks (param JSON locked means/stds + unrounded cross-check)
    scaled_param_builds: dict[str, IndexBuild] = {
        r: build_index_variant(
            f"{r}_skala_terkunci", r, "skala_terkunci_param", "terkunci", core_q, core_series,
            rate_raw_map[r], locked_means, locked_stds,
        )
        for r in ("selisih", "riil")
    }
    scaled_unround_builds: dict[str, IndexBuild] = {
        r: build_index_variant(
            f"{r}_skala_terkunci_tak_dibulatkan", r, "skala_terkunci_tak_dibulatkan",
            "terkunci", core_q, core_series, rate_raw_map[r], locked_means, locked_stds,
        )
        for r in ("selisih", "riil")
    }
    # Rule G 9-version sensitivity grid (3 rates x 3 credit versions, outside verdict)
    grid9_own: dict[tuple[str, str], IndexBuild] = {}
    grid9_locked: dict[tuple[str, str], IndexBuild] = {}
    for r in RATE_ORDER:
        for c_mode in CREDIT_ORDER:
            grid9_own[(r, c_mode)] = build_index_variant(
                f"{r}__{c_mode}", r, "skala_sendiri", c_mode, core_q, core_series,
                rate_raw_map[r], locked_means, locked_stds,
            )
            grid9_locked[(r, c_mode)] = build_index_variant(
                f"{r}__{c_mode}__skala_terkunci", r, "skala_terkunci_param", c_mode,
                core_q, core_series, rate_raw_map[r], locked_means, locked_stds,
            )

    # Indeks 1.0 CSV reference object for rounding cross-check
    csv_ref_build = IndexBuild(
        name="indeks_1_0_csv",
        rate_type="tingkat",
        scaling_mode="csv_terkunci",
        credit_mode="terkunci",
        quarters=tuple(core_q),
        q_to_idx={q: i for i, q in enumerate(core_q)},
        values=tuple(core_series["indeks_1_0_csv"]),
        rate_contrib=main_builds["tingkat"].rate_contrib,
        other_contrib=main_builds["tingkat"].other_contrib,
        raw_rate=main_builds["tingkat"].raw_rate,
        means=main_builds["tingkat"].means,
        stds=main_builds["tingkat"].stds,
    )

    # Guard: no look-ahead in trailing 20Q mean or pre-shock baselines
    verify_no_lookahead(
        bunga_raw,
        gap_raw,
        (*main_builds.values(), *scaled_param_builds.values()),
    )

    # Rule B reproduction check vs indeks-1.0.csv
    tingkat_build = main_builds["tingkat"]
    max_round_diff = max(
        abs(a - b)
        for a, b in zip(tingkat_build.values, csv_ref_build.values, strict=True)
    )
    assert max_round_diff <= ROUNDING_TOL, (
        f"Selisih tingkat vs indeks-1.0.csv melampaui pembulatan: {max_round_diff}"
    )

    # Case evaluations & top-10 checks
    all_check_builds: list[IndexBuild] = [
        main_builds["tingkat"],
        csv_ref_build,
        main_builds["selisih"],
        main_builds["riil"],
        scaled_param_builds["selisih"],
        scaled_param_builds["riil"],
        scaled_unround_builds["selisih"],
        scaled_unround_builds["riil"],
    ]
    cases_map: dict[str, tuple[CaseStats, CaseStats]] = {}
    concl_map: dict[str, tuple[dict[str, str], dict[str, str]]] = {}
    top10_map: dict[str, list[tuple[str, float]]] = {}
    for bld in all_check_builds:
        c97, c20 = evaluate_case_pair(bld)
        cases_map[bld.name] = (c97, c20)
        concl_map[bld.name] = eval_conclusions(c97, c20)
        top10_map[bld.name] = top10_since_2003(bld)

    # Assert exact match between unrounded tingkat and indeks-1.0.csv
    lk97_t = [format_spell_short(cases_map["tingkat"][0].spells[b]) for b in BASELINES]
    lk20_t = [format_spell_short(cases_map["tingkat"][1].spells[b]) for b in BASELINES]
    lk97_c = [format_spell_short(cases_map["indeks_1_0_csv"][0].spells[b]) for b in BASELINES]
    lk20_c = [format_spell_short(cases_map["indeks_1_0_csv"][1].spells[b]) for b in BASELINES]
    assert lk97_t == ["29", "29", "28"] and lk97_c == lk97_t, (
        f"B14/tingkat 1997Q3 tidak cocok: {lk97_t} vs {lk97_c}"
    )
    assert lk20_t == ["18", ">=24", "18"] and lk20_c == lk20_t, (
        f"B14/tingkat 2020Q1 tidak cocok: {lk20_t} vs {lk20_c}"
    )
    assert concl_map["tingkat"][0] == concl_map["indeks_1_0_csv"][0]
    assert [q for q, _ in top10_map["tingkat"]] == [q for q, _ in top10_map["indeks_1_0_csv"]]

    # Verify exact reproduction of c7.py reference numbers
    base_top_set = {q for q, _ in top10_map["tingkat"]}
    gap_sp_full = align_and_corr(tingkat_build, main_builds["selisih"], "penuh")[1]
    gap_sp_no97 = align_and_corr(tingkat_build, main_builds["selisih"], "tanpa_1997Q3_1999Q4")[1]
    gap_sp_2003 = align_and_corr(tingkat_build, main_builds["selisih"], "sejak_2003Q1")[1]
    gap_ov = len(base_top_set & {q for q, _ in top10_map["selisih"]})
    assert round(gap_sp_full, 2) == 0.76, f"c7 selisih penuh={gap_sp_full}"
    assert round(gap_sp_no97, 2) == 0.70, f"c7 selisih tanpa 97-99={gap_sp_no97}"
    assert round(gap_sp_2003, 2) == 0.75, f"c7 selisih 2003+={gap_sp_2003}"
    assert gap_ov == 9, f"c7 selisih overlap={gap_ov}"

    real_sp_full = align_and_corr(tingkat_build, main_builds["riil"], "penuh")[1]
    real_sp_no97 = align_and_corr(tingkat_build, main_builds["riil"], "tanpa_1997Q3_1999Q4")[1]
    real_sp_2003 = align_and_corr(tingkat_build, main_builds["riil"], "sejak_2003Q1")[1]
    real_ov = len(base_top_set & {q for q, _ in top10_map["riil"]})
    assert round(real_sp_full, 2) == 0.84, f"c7 riil penuh={real_sp_full}"
    assert round(real_sp_no97, 2) == 0.80, f"c7 riil tanpa 97-99={real_sp_no97}"
    assert round(real_sp_2003, 2) == 0.72, f"c7 riil 2003+={real_sp_2003}"
    assert real_ov == 6, f"c7 riil overlap={real_ov}"

    # Verify Rule C verdict (strict stop rule over K2, K3a, K3b, K4, K5, K6)
    changed_k: list[str] = []
    for kid in VERDICT_IDS:
        vals_across_3 = {concl_map[r][0][kid] for r in RATE_ORDER}
        if len(vals_across_3) > 1:
            changed_k.append(kid)
    verdict = "sama" if not changed_k else "berubah"

    # Check whether Rule C fixed scaling changes any conclusion, recovery, or top-10 set
    scaling_diffs: dict[str, dict[str, Any]] = {}
    for r in ("selisih", "riil"):
        own_name = r
        lk_name = f"{r}_skala_terkunci"
        unr_name = f"{r}_skala_terkunci_tak_dibulatkan"
        k_diff = [
            kid for kid in ALL_K_IDS if concl_map[own_name][0][kid] != concl_map[lk_name][0][kid]
        ]
        k_diff_unr = [
            kid for kid in ALL_K_IDS if concl_map[lk_name][0][kid] != concl_map[unr_name][0][kid]
        ]
        rec_diff: list[str] = []
        for idx_w, w_lbl in ((0, "1997Q3"), (1, "2020Q1")):
            for b in BASELINES:
                s_own = format_spell_short(cases_map[own_name][idx_w].spells[b])
                s_lk = format_spell_short(cases_map[lk_name][idx_w].spells[b])
                if s_own != s_lk:
                    rec_diff.append(f"{w_lbl}_{b}q:{s_own}->{s_lk}")
        top_own_set = {q for q, _ in top10_map[own_name]}
        top_lk_set = {q for q, _ in top10_map[lk_name]}
        top_unr_set = {q for q, _ in top10_map[unr_name]}
        scaling_diffs[r] = {
            "k_changed": k_diff,
            "k_param_vs_unrounded_changed": k_diff_unr,
            "recovery_changed": rec_diff,
            "top10_enter_vs_own": sorted(top_lk_set - top_own_set),
            "top10_leave_vs_own": sorted(top_own_set - top_lk_set),
            "top10_param_vs_unrounded_same": top_lk_set == top_unr_set,
        }

    # 1. Build seri-indeks-b07.csv (140 rows)
    def build_lookup(bld: IndexBuild) -> tuple[dict[str, float], dict[str, float]]:
        v_map = {q: bld.values[i] for i, q in enumerate(bld.quarters)}
        c_map = {q: bld.rate_contrib[i] for i, q in enumerate(bld.quarters)}
        return v_map, c_map

    v_t, c_t = build_lookup(main_builds["tingkat"])
    v_s, c_s = build_lookup(main_builds["selisih"])
    v_r, c_r = build_lookup(main_builds["riil"])
    v_sp, _ = build_lookup(scaled_param_builds["selisih"])
    v_rp, _ = build_lookup(scaled_param_builds["riil"])

    seri_fields = (
        "triwulan",
        "bunga_tingkat",
        "rerata_bergulir_20q_min8",
        "bunga_selisih",
        "infl",
        "bunga_riil",
        "indeks_1_0_csv",
        "indeks_tingkat",
        "indeks_selisih",
        "indeks_riil",
        "kontribusi_bunga_tingkat",
        "kontribusi_bunga_selisih",
        "kontribusi_bunga_riil",
        "indeks_selisih_skala_terkunci",
        "indeks_riil_skala_terkunci",
    )
    seri_rows: list[dict[str, str]] = []
    for i, q in enumerate(core_q):
        rm = roll_means[i]
        gp = gap_raw[i]
        rl = real_raw[i]
        assert rl is not None
        seri_rows.append(
            {
                "triwulan": q,
                "bunga_tingkat": f"{bunga_raw[i]:.6f}",
                "rerata_bergulir_20q_min8": "" if rm is None else f"{rm:.6f}",
                "bunga_selisih": "" if gp is None else f"{gp:.6f}",
                "infl": f"{infl_raw[i]:.6f}",
                "bunga_riil": f"{rl:.6f}",
                "indeks_1_0_csv": f"{core_series['indeks_1_0_csv'][i]:.6f}",
                "indeks_tingkat": f"{v_t[q]:.6f}",
                "indeks_selisih": "" if q not in v_s else f"{v_s[q]:.6f}",
                "indeks_riil": f"{v_r[q]:.6f}",
                "kontribusi_bunga_tingkat": f"{c_t[q]:.6f}",
                "kontribusi_bunga_selisih": "" if q not in c_s else f"{c_s[q]:.6f}",
                "kontribusi_bunga_riil": f"{c_r[q]:.6f}",
                "indeks_selisih_skala_terkunci": "" if q not in v_sp else f"{v_sp[q]:.6f}",
                "indeks_riil_skala_terkunci": f"{v_rp[q]:.6f}",
            }
        )

    # 2. Build kesimpulan-dan-pemulihan-b07.csv
    kes_fields = (
        "bagian",
        "versi",
        "skala",
        "jendela_atau_id",
        "n_obs",
        "triwulan_puncak",
        "nilai_puncak",
        "rata_rata_jendela",
        "baseline_4q",
        "baseline_8q",
        "baseline_12q",
        "pulih_4q",
        "pulih_8q",
        "pulih_12q",
        "tw_8q",
        "tr_8q",
        "rapuh_antar_baseline",
        "alasan_rapuh",
        "nilai_kesimpulan",
        "sama_tiga_versi",
        "detail",
    )
    kes_rows: list[dict[str, str]] = []
    build_by_name = {b.name: b for b in all_check_builds}

    for bld in all_check_builds:
        c97, c20 = cases_map[bld.name]
        for cs in (c97, c20):
            sp4, sp8, sp12 = cs.spells[4], cs.spells[8], cs.spells[12]
            tw4 = "" if sp4.tw_idx is None else bld.quarters[sp4.tw_idx]
            tw8 = "" if sp8.tw_idx is None else bld.quarters[sp8.tw_idx]
            tw12 = "" if sp12.tw_idx is None else bld.quarters[sp12.tw_idx]
            tr4 = "" if sp4.tr_idx is None else bld.quarters[sp4.tr_idx]
            tr8 = "" if sp8.tr_idx is None else bld.quarters[sp8.tr_idx]
            tr12 = "" if sp12.tr_idx is None else bld.quarters[sp12.tr_idx]
            kes_rows.append(
                {
                    "bagian": "studi_kasus_dan_pemulihan",
                    "versi": bld.name,
                    "skala": bld.scaling_mode,
                    "jendela_atau_id": cs.window,
                    "n_obs": str(len(bld.quarters)),
                    "triwulan_puncak": cs.peak_q,
                    "nilai_puncak": f"{cs.peak_val:.6f}",
                    "rata_rata_jendela": f"{cs.win_mean:.6f}",
                    "baseline_4q": f"{sp4.baseline:.6f}",
                    "baseline_8q": f"{sp8.baseline:.6f}",
                    "baseline_12q": f"{sp12.baseline:.6f}",
                    "pulih_4q": format_spell_short(sp4),
                    "pulih_8q": format_spell_short(sp8),
                    "pulih_12q": format_spell_short(sp12),
                    "tw_8q": tw8,
                    "tr_8q": tr8,
                    "rapuh_antar_baseline": cs.fragile,
                    "alasan_rapuh": cs.fragile_reason,
                    "nilai_kesimpulan": "",
                    "sama_tiga_versi": "",
                    "detail": (
                        f"rentang={bld.quarters[0]}-{bld.quarters[-1]};"
                        f"tw_4q={tw4};tw_12q={tw12};tr_4q={tr4};tr_12q={tr12}"
                    ),
                }
            )

    for kid in ALL_K_IDS:
        sama_flag = (
            "tidak_masuk_putusan_hampir_pasti"
            if kid == "K1"
            else ("ya" if kid not in changed_k else "tidak")
        )
        for v_name in (
            "tingkat", "selisih", "riil", "selisih_skala_terkunci", "riil_skala_terkunci",
            "indeks_1_0_csv",
        ):
            res_map, det_map = concl_map[v_name]
            kes_rows.append(
                {
                    "bagian": "kesimpulan_K",
                    "versi": v_name,
                    "skala": build_by_name[v_name].scaling_mode,
                    "jendela_atau_id": f"{kid}:{K_DESC[kid]}",
                    "n_obs": str(len(build_by_name[v_name].quarters)),
                    "triwulan_puncak": "",
                    "nilai_puncak": "",
                    "rata_rata_jendela": "",
                    "baseline_4q": "",
                    "baseline_8q": "",
                    "baseline_12q": "",
                    "pulih_4q": "",
                    "pulih_8q": "",
                    "pulih_12q": "",
                    "tw_8q": "",
                    "tr_8q": "",
                    "rapuh_antar_baseline": "",
                    "alasan_rapuh": "",
                    "nilai_kesimpulan": res_map[kid],
                    "sama_tiga_versi": sama_flag if v_name in RATE_ORDER else "",
                    "detail": det_map[kid],
                }
            )

    kes_rows.append(
        {
            "bagian": "putusan_utama",
            "versi": "tingkat_selisih_riil",
            "skala": "skala_sendiri_c7",
            "jendela_atau_id": "K2_K3a_K3b_K4_K5_K6",
            "n_obs": "140/133/140",
            "triwulan_puncak": "",
            "nilai_puncak": "",
            "rata_rata_jendela": "",
            "baseline_4q": "",
            "baseline_8q": "",
            "baseline_12q": "",
            "pulih_4q": "",
            "pulih_8q": "",
            "pulih_12q": "",
            "tw_8q": "",
            "tr_8q": "",
            "rapuh_antar_baseline": "",
            "alasan_rapuh": "",
            "nilai_kesimpulan": verdict,
            "sama_tiga_versi": "ya" if verdict == "sama" else "tidak",
            "detail": (
                f"berubah={','.join(changed_k) if changed_k else 'tidak_ada'};"
                f"selisih_pembulatan_maks_tingkat_vs_csv={max_round_diff:.6f}"
            ),
        }
    )

    # 3. Build puncak-dan-korelasi-b07.csv (Rule E)
    pk_fields = (
        "bagian",
        "versi",
        "skala",
        "sampel",
        "n",
        "spearman_vs_tingkat",
        "pearson_vs_tingkat",
        "irisan_top10_vs_tingkat",
        "triwulan_masuk_vs_tingkat",
        "triwulan_keluar_vs_tingkat",
        "detail",
    )
    pk_rows: list[dict[str, str]] = []
    peak_summary: dict[str, Any] = {}
    corr_summary: dict[str, dict[str, Any]] = {}

    for bld in all_check_builds:
        corr_summary[bld.name] = {}
        for s_name in ("penuh", "tanpa_1997Q3_1999Q4", "sejak_2003Q1"):
            n_c, sp_c, pr_c = align_and_corr(tingkat_build, bld, s_name)
            corr_summary[bld.name][s_name] = {
                "n": n_c,
                "spearman": round(sp_c, 6),
                "pearson": round(pr_c, 6),
            }
            pk_rows.append(
                {
                    "bagian": "korelasi_vs_tingkat",
                    "versi": bld.name,
                    "skala": bld.scaling_mode,
                    "sampel": s_name,
                    "n": str(n_c),
                    "spearman_vs_tingkat": f"{sp_c:.6f}",
                    "pearson_vs_tingkat": f"{pr_c:.6f}",
                    "irisan_top10_vs_tingkat": "",
                    "triwulan_masuk_vs_tingkat": "",
                    "triwulan_keluar_vs_tingkat": "",
                    "detail": "deskriptif_tanpa_nilai_p",
                }
            )
        t10 = top10_map[bld.name]
        t_set = {q for q, _ in t10}
        entering = sorted(t_set - base_top_set)
        leaving = sorted(base_top_set - t_set)
        overlap = len(t_set & base_top_set)
        peak_summary[bld.name] = {
            "overlap": overlap,
            "entering": entering,
            "leaving": leaving,
            "top10": [{"q": q, "val": round(v, 4)} for q, v in t10],
        }
        pk_rows.append(
            {
                "bagian": "top10_sejak_2003",
                "versi": bld.name,
                "skala": bld.scaling_mode,
                "sampel": "2003Q1-2025Q4",
                "n": "92",
                "spearman_vs_tingkat": "",
                "pearson_vs_tingkat": "",
                "irisan_top10_vs_tingkat": str(overlap),
                "triwulan_masuk_vs_tingkat": ";".join(entering),
                "triwulan_keluar_vs_tingkat": ";".join(leaving),
                "detail": ";".join(f"{q}:{v:.4f}" for q, v in t10),
            }
        )

    # 4. Build rerata-5tahun-b07.csv (Rule F)
    r5_fields = (
        "versi",
        "blok_5tahun",
        "rentang_triwulan",
        "n_triwulan",
        "rerata_indeks",
        "rerata_kontribusi_bunga",
        "rerata_kontribusi_4_indikator_lain",
        "rerata_ukuran_bunga_mentah",
        "rerata_infl",
    )
    r5_rows: list[dict[str, str]] = []
    five_yr_summary: dict[str, dict[int, dict[str, Any]]] = {}
    infl_by_q = {q: infl_raw[i] for i, q in enumerate(core_q)}

    for r in RATE_ORDER:
        bld = main_builds[r]
        buckets: dict[int, list[int]] = {}
        for pos, q in enumerate(bld.quarters):
            blk = (int(q[:4]) // 5) * 5
            buckets.setdefault(blk, []).append(pos)
        five_yr_summary[r] = {}
        for blk in sorted(buckets):
            idxs = buckets[blk]
            q_list = [bld.quarters[p] for p in idxs]
            m_ind = math.fsum(bld.values[p] for p in idxs) / float(len(idxs))
            m_rb = math.fsum(bld.rate_contrib[p] for p in idxs) / float(len(idxs))
            m_oth = math.fsum(bld.other_contrib[p] for p in idxs) / float(len(idxs))
            m_raw = math.fsum(bld.raw_rate[p] for p in idxs) / float(len(idxs))
            m_inf = math.fsum(infl_by_q[q] for q in q_list) / float(len(idxs))
            five_yr_summary[r][blk] = {
                "range": f"{q_list[0]}-{q_list[-1]}",
                "n": len(idxs),
                "indeks": round(m_ind, 4),
                "kontribusi_bunga": round(m_rb, 4),
                "kontribusi_lain": round(m_oth, 4),
                "bunga_mentah": round(m_raw, 4),
                "infl": round(m_inf, 4),
            }
            r5_rows.append(
                {
                    "versi": r,
                    "blok_5tahun": str(blk),
                    "rentang_triwulan": f"{q_list[0]}-{q_list[-1]}",
                    "n_triwulan": str(len(idxs)),
                    "rerata_indeks": f"{m_ind:.6f}",
                    "rerata_kontribusi_bunga": f"{m_rb:.6f}",
                    "rerata_kontribusi_4_indikator_lain": f"{m_oth:.6f}",
                    "rerata_ukuran_bunga_mentah": f"{m_raw:.6f}",
                    "rerata_infl": f"{m_inf:.6f}",
                }
            )

    # Verify exact reproduction of c7.py 5-year rounded means for tingkat
    for blk, expected_val in C7_REF_5YR.items():
        got_val = round(five_yr_summary["tingkat"][blk]["indeks"], 2)
        assert got_val == expected_val, f"c7 5yr {blk}: {got_val} != {expected_val}"

    # 5. Build sensitivitas-9versi-b07.csv (Rule G, outside verdict)
    g9_fields = (
        "ukuran_bunga",
        "versi_kredit",
        "skala",
        "n_obs",
        "puncak_1997",
        "nilai_puncak_1997",
        "rerata_1997",
        "pulih_1997_4_8_12q",
        "rapuh_1997",
        "puncak_2020",
        "nilai_puncak_2020",
        "rerata_2020",
        "pulih_2020_4_8_12q",
        "rapuh_2020",
        "K1_hampir_pasti",
        "K2",
        "K3a",
        "K3b",
        "K4",
        "K5",
        "K6",
        "irisan_top10_vs_tingkat_terkunci",
        "spearman_penuh_vs_tingkat_terkunci",
        "k_berubah_jika_skala_terkunci",
    )
    g9_rows: list[dict[str, str]] = []
    g9_summary: list[dict[str, Any]] = []

    for r in RATE_ORDER:
        for c_mode in CREDIT_ORDER:
            bld = grid9_own[(r, c_mode)]
            bld_lk = grid9_locked[(r, c_mode)]
            c97, c20 = evaluate_case_pair(bld)
            k_res, _ = eval_conclusions(c97, c20)
            c97_lk, c20_lk = evaluate_case_pair(bld_lk)
            k_res_lk, _ = eval_conclusions(c97_lk, c20_lk)
            diff_lk = [kid for kid in ALL_K_IDS if k_res[kid] != k_res_lk[kid]]
            ov = len(base_top_set & {q for q, _ in top10_since_2003(bld)})
            _, sp_full, _ = align_and_corr(tingkat_build, bld, "penuh")
            r97 = "/".join(format_spell_short(c97.spells[b]) for b in BASELINES)
            r20 = "/".join(format_spell_short(c20.spells[b]) for b in BASELINES)
            row_dict = {
                "ukuran_bunga": r,
                "versi_kredit": c_mode,
                "skala": "skala_sendiri_c7",
                "n_obs": str(len(bld.quarters)),
                "puncak_1997": c97.peak_q,
                "nilai_puncak_1997": f"{c97.peak_val:.6f}",
                "rerata_1997": f"{c97.win_mean:.6f}",
                "pulih_1997_4_8_12q": r97,
                "rapuh_1997": c97.fragile,
                "puncak_2020": c20.peak_q,
                "nilai_puncak_2020": f"{c20.peak_val:.6f}",
                "rerata_2020": f"{c20.win_mean:.6f}",
                "pulih_2020_4_8_12q": r20,
                "rapuh_2020": c20.fragile,
                "K1_hampir_pasti": k_res["K1"],
                "K2": k_res["K2"],
                "K3a": k_res["K3a"],
                "K3b": k_res["K3b"],
                "K4": k_res["K4"],
                "K5": k_res["K5"],
                "K6": k_res["K6"],
                "irisan_top10_vs_tingkat_terkunci": str(ov),
                "spearman_penuh_vs_tingkat_terkunci": f"{sp_full:.6f}",
                "k_berubah_jika_skala_terkunci": (
                    "tidak_ada" if not diff_lk else ";".join(diff_lk)
                ),
            }
            g9_rows.append(row_dict)
            g9_summary.append(
                {
                    "rate": r,
                    "credit": c_mode,
                    "rec_1997": r97,
                    "rec_2020": r20,
                    "K": k_res,
                    "overlap": ov,
                    "spearman": round(sp_full, 4),
                    "k_changed_if_locked_scaling": diff_lk,
                }
            )

    # Rule H exact diagnostics (real rate double inflation weight + 20Q crisis echo)
    mu_infl, sd_infl = main_builds["riil"].means["infl"], main_builds["riil"].stds["infl"]
    mu_riil, sd_riil = main_builds["riil"].means["bunga"], main_builds["riil"].stds["bunga"]
    net_infl_coef = (0.2 / sd_infl) - (0.2 / sd_riil)
    gap_neg_span: list[str] = []
    first_nonneg_after_1998 = ""
    for i in range(core_q.index("1999Q1"), len(core_q)):
        g_val = gap_raw[i]
        if g_val is None:
            continue
        if g_val < 0.0:
            gap_neg_span.append(core_q[i])
        elif not first_nonneg_after_1998:
            first_nonneg_after_1998 = core_q[i]

    def _rm_sort_key(idx: int) -> float:
        val = roll_means[idx]
        return -1e9 if val is None else val

    peak_roll_idx = max(range(len(core_q)), key=_rm_sort_key)
    max_rm_val = roll_means[peak_roll_idx]
    assert max_rm_val is not None
    idx_1998q3 = core_q.index("1998Q3")
    last_window_with_1998q3 = core_q[idx_1998q3 + ROLLING_WINDOW - 1]
    idx_1999q2 = core_q.index("1999Q2")
    last_window_with_1999q2 = core_q[idx_1999q2 + ROLLING_WINDOW - 1]

    csv_contents: dict[str, str] = {
        "seri-indeks-b07.csv": write_csv_string(seri_fields, seri_rows),
        "kesimpulan-dan-pemulihan-b07.csv": write_csv_string(kes_fields, kes_rows),
        "puncak-dan-korelasi-b07.csv": write_csv_string(pk_fields, pk_rows),
        "rerata-5tahun-b07.csv": write_csv_string(r5_fields, r5_rows),
        "sensitivitas-9versi-b07.csv": write_csv_string(g9_fields, g9_rows),
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    out_hashes: dict[str, str] = {}
    bundle_hasher = hashlib.sha256()
    for fname in OUT_FILENAMES:
        raw_out = csv_contents[fname].encode("utf-8")
        (out_dir / fname).write_bytes(raw_out)
        out_hashes[fname] = sha256_bytes(raw_out)
        bundle_hasher.update(raw_out)
    bundle_sha = bundle_hasher.hexdigest()

    main_case_summary: dict[str, Any] = {}
    for bld in all_check_builds:
        c97, c20 = cases_map[bld.name]
        main_case_summary[bld.name] = {
            "n": len(bld.quarters),
            "conclusions": concl_map[bld.name][0],
            "details": concl_map[bld.name][1],
            "1997Q3-1999Q4": {
                "peak_q": c97.peak_q,
                "peak_val": round(c97.peak_val, 4),
                "win_mean": round(c97.win_mean, 4),
                "rec_4_8_12": [format_spell_short(c97.spells[b]) for b in BASELINES],
                "fragile": c97.fragile,
                "fragile_reason": c97.fragile_reason,
                "base_8q": round(c97.spells[8].baseline, 4),
                "tr_8q": "" if c97.spells[8].tr_idx is None else bld.quarters[c97.spells[8].tr_idx],
            },
            "2020Q1-2021Q4": {
                "peak_q": c20.peak_q,
                "peak_val": round(c20.peak_val, 4),
                "win_mean": round(c20.win_mean, 4),
                "rec_4_8_12": [format_spell_short(c20.spells[b]) for b in BASELINES],
                "fragile": c20.fragile,
                "fragile_reason": c20.fragile_reason,
                "base_8q": round(c20.spells[8].baseline, 4),
                "tr_8q": "" if c20.spells[8].tr_idx is None else bld.quarters[c20.spells[8].tr_idx],
            },
        }

    summary: dict[str, Any] = {
        "input_hashes": core_hashes,
        "output_hashes": out_hashes,
        "bundle_sha256": bundle_sha,
        "no_lookahead_guard": "PASS",
        "max_rounding_diff_vs_indeks_1_0_csv": round(max_round_diff, 6),
        "verdict": verdict,
        "changed_conclusions_in_verdict": changed_k,
        "scaling_side_check": scaling_diffs,
        "case_summary": main_case_summary,
        "corr_summary": corr_summary,
        "peak_summary": peak_summary,
        "five_year_summary": five_yr_summary,
        "grid9_summary": g9_summary,
        "diagnostics_rule_h": {
            "mu_infl": round(mu_infl, 6),
            "sd_infl": round(sd_infl, 6),
            "mu_riil": round(mu_riil, 6),
            "sd_riil": round(sd_riil, 6),
            "direct_infl_coef": round(0.2 / sd_infl, 6),
            "via_riil_infl_coef": round(-0.2 / sd_riil, 6),
            "net_infl_coef_per_1pp": round(net_infl_coef, 6),
            "rolling_mean_peak_q": core_q[peak_roll_idx],
            "rolling_mean_peak_val": round(max_rm_val, 4),
            "last_window_with_1998q3": last_window_with_1998q3,
            "last_window_with_1999q2": last_window_with_1999q2,
            "first_nonneg_gap_after_1998": first_nonneg_after_1998,
            "count_neg_gap_1999_2025": len(gap_neg_span),
            "gap_1999q3": round(gap_raw[core_q.index("1999Q3")] or 0.0, 4),
            "gap_2000q1": round(gap_raw[core_q.index("2000Q1")] or 0.0, 4),
            "gap_2003q1": round(gap_raw[core_q.index("2003Q1")] or 0.0, 4),
            "gap_2003q2": round(gap_raw[core_q.index("2003Q2")] or 0.0, 4),
            "gap_2003q3": round(gap_raw[core_q.index("2003Q3")] or 0.0, 4),
            "rm_2003q2": round(roll_means[core_q.index("2003Q2")] or 0.0, 4),
            "rm_2003q3": round(roll_means[core_q.index("2003Q3")] or 0.0, 4),
        },
    }
    return csv_contents, summary


def unpack_bundle(paket_hex: str, root_dir: Path) -> Path:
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
        description="Hitung B07 (ketahanan studi kasus terhadap tiga ukuran suku bunga)."
    )
    parser.add_argument("--akar", type=Path, default=None, help="Folder akar rancangan-riset.")
    parser.add_argument("--keluar-dir", type=Path, default=None, help="Folder keluaran CSV.")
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
            tmp_path = Path(tmp)
            kode_inti_dir = unpack_bundle(args.paket_hex, tmp_path)
            colab_content = Path("/content")
            out_dir = (
                colab_content / "b07_out"
                if colab_content.is_dir()
                else tmp_path / "b07_out"
            )
            csv_contents, summary = run_analysis(kode_inti_dir, out_dir)
    else:
        script_dir = Path(__file__).resolve().parent
        akar_dir = args.akar if args.akar is not None else script_dir.parents[1]
        kode_inti_dir = akar_dir / "kode-inti"
        out_dir = args.keluar_dir if args.keluar_dir is not None else script_dir
        csv_contents, summary = run_analysis(kode_inti_dir, out_dir)

    for fname in OUT_FILENAMES:
        print(f"===MULAI_CSV:{fname}===")
        print(csv_contents[fname], end="")
        print(f"===AKHIR_CSV:{fname}===")

    print("===MULAI_RINGKASAN===")
    print(json.dumps(summary, sort_keys=True, indent=2))
    print("===AKHIR_RINGKASAN===")

    # Final <= 13 lines land inside run_on_colab.sh log_tail (last 20 lines)
    print(f"INPUT_SHA256_DATA={summary['input_hashes']['data']}")
    print(f"INPUT_SHA256_INDEKS={summary['input_hashes']['indeks']}")
    print(f"INPUT_SHA256_PARAM={summary['input_hashes']['param']}")
    print(f"OUT_SHA256_SERI={summary['output_hashes']['seri-indeks-b07.csv']}")
    print(f"OUT_SHA256_KESIMPULAN={summary['output_hashes']['kesimpulan-dan-pemulihan-b07.csv']}")
    print(f"OUT_SHA256_PUNCAK={summary['output_hashes']['puncak-dan-korelasi-b07.csv']}")
    print(f"OUT_SHA256_RERATA5={summary['output_hashes']['rerata-5tahun-b07.csv']}")
    print(f"OUT_SHA256_GRID9={summary['output_hashes']['sensitivitas-9versi-b07.csv']}")
    print(f"OUT_SHA256_BUNDLE={summary['bundle_sha256']}")
    print(f"NO_LOOKAHEAD_GUARD={summary['no_lookahead_guard']}")
    print(f"VERDICT_B07={summary['verdict']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
