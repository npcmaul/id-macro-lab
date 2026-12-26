"""Perhitungan B05: pemisahan konsep tanda kredit dan celah kredit-PDB (1976Q1-2025Q4).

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
import statistics
import tempfile
import urllib.request
import zlib
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

TOL = 1e-12
RESIDUAL_TOL = 1e-7
DECOMP_TOL = 1e-9
HP_LAMBDA = 400000.0
BASELINES: tuple[int, ...] = (4, 8, 12)
REF_LOW = 2.0
REF_HIGH = 10.0

FRED_URLS: dict[str, str] = {
    "QIDPAM770A": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=QIDPAM770A&coed=2025-12-31",
    "CRDQIDAPABIS": (
        "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CRDQIDAPABIS&coed=2025-12-31"
    ),
}

EXPECTED_SIGNS: dict[str, float] = {
    "infl": 1.0,
    "pdb": -1.0,
    "kurs": 1.0,
    "kredit": -1.0,
    "bunga": 1.0,
}

SHOCK_STARTS: tuple[str, ...] = ("1997Q3", "2008Q3", "2013Q3", "2020Q1")
CRISIS_1997_WINDOW: tuple[str, str] = ("1997Q3", "1999Q4")
CRISIS_2020_WINDOW: tuple[str, str] = ("2020Q1", "2021Q4")
CASE_WINDOWS: tuple[tuple[str, str, str, str], ...] = (
    ("1997Q3-1999Q4", "1997Q2", "1997Q3", "1999Q4"),
    ("2020Q1-2021Q4", "2019Q4", "2020Q1", "2021Q4"),
)

OUT_FILENAMES: tuple[str, ...] = (
    "celah-kredit-b05.csv",
    "korelasi-dan-ambang-b05.csv",
    "tiga-versi-indeks-b05.csv",
    "dekomposisi-penyebut-b05.csv",
    "revisi-lompatan-b05.csv",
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
class Decomposition:
    delta_r: float
    lmdi_credit: float
    lmdi_gdp: float
    lmdi_resid: float
    shapley_credit: float
    shapley_gdp: float
    shapley_resid: float
    pct_credit_change: float
    pct_gdp_change: float


@dataclass(frozen=True)
class CaseStats:
    version: str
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


def date_to_quarter(date_str: str) -> str:
    parts = date_str.strip().split("-")
    if len(parts) != 3:
        raise ValueError(f"Format tanggal FRED tidak sah: {date_str}")
    year = int(parts[0])
    month = int(parts[1])
    day = int(parts[2])
    if year >= 2026:
        raise AssertionError(f"Ditemukan baris tahun >= 2026 pada data FRED: {date_str}")
    month_to_q = {1: "Q1", 4: "Q2", 7: "Q3", 10: "Q4"}
    if month not in month_to_q or day != 1:
        raise ValueError(f"Tanggal bukan awal triwulan standar FRED: {date_str}")
    return f"{year:04d}{month_to_q[month]}"


def build_expected_quarters(start_q: str, end_q: str) -> list[str]:
    start_id = quarter_id(start_q)
    end_id = quarter_id(end_q)
    out: list[str] = []
    for qid in range(start_id, end_id + 1):
        yr = qid // 4
        qr = (qid % 4) + 1
        out.append(f"{yr:04d}Q{qr}")
    return out


def fetch_fred_bytes(series_id: str) -> tuple[bytes, str]:
    url = FRED_URLS[series_id]
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    accessed_utc = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    with urllib.request.urlopen(req, timeout=30) as resp:
        status = getattr(resp, "status", 200)
        if status != 200:
            raise RuntimeError(f"Unduhan FRED {series_id} gagal: HTTP {status}")
        data: bytes = resp.read()
    return data, accessed_utc


def parse_fred_csv(series_id: str, raw: bytes) -> tuple[list[str], list[float]]:
    text = raw.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if header is None or len(header) < 2:
        raise ValueError(f"Header CSV FRED {series_id} tidak lengkap: {header}")

    quarters: list[str] = []
    values: list[float] = []
    for row in reader:
        if not row or not row[0].strip():
            continue
        q_label = date_to_quarter(row[0])
        val_str = row[1].strip() if len(row) > 1 else ""
        if val_str in ("", ".", "NA", "NaN", "nan"):
            raise AssertionError(f"Nilai kosong pada {series_id} triwulan {q_label}: {val_str!r}")
        val = float(val_str)
        if not math.isfinite(val) or val <= 0.0:
            raise AssertionError(f"Nilai tidak valid (<=0/non-finite) pada {series_id} {q_label}")
        quarters.append(q_label)
        values.append(val)

    expected = build_expected_quarters("1976Q1", "2025Q4")
    if len(quarters) != 200:
        raise AssertionError(f"{series_id}: jumlah observasi {len(quarters)} != 200")
    if quarters != expected:
        raise AssertionError(
            f"{series_id}: cakupan triwulan tidak tepat 1976Q1..2025Q4 "
            f"(awal={quarters[0]}, akhir={quarters[-1]})"
        )
    if series_id == "QIDPAM770A":
        med = statistics.median(values)
        if not (10.0 <= med <= 200.0):
            raise AssertionError(
                f"Satuan QIDPAM770A di luar rentang poin persentase 10..200: median={med}"
            )
    return quarters, values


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
        for row in csv.DictReader(handle):
            triwulan.append(row["triwulan"])
            for col in series:
                series[col].append(float(row[col]))

    expected_core = build_expected_quarters("1991Q1", "2025Q4")
    if triwulan != expected_core:
        raise AssertionError(f"Cakupan data inti bukan 1991Q1..2025Q4 (n={len(triwulan)})")

    indeks_q: list[str] = []
    indeks_v: list[float] = []
    with indeks_path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            indeks_q.append(row["triwulan"])
            indeks_v.append(float(row["indeks"]))
    if indeks_q != triwulan:
        raise AssertionError("Daftar triwulan indeks-1.0.csv tidak cocok dengan data inti")

    series["index_locked_csv"] = indeks_v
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
    return triwulan, series, params, hashes


def hp_filter_series(y: Sequence[float], lam: float) -> tuple[list[float], float]:
    """Solve (I + lam * K^T K) tau = y via exact banded LDL^T (bandwidth 2)."""
    m = len(y)
    if m < 3:
        raise ValueError(f"HP filter memerlukan minimal 3 observasi, diterima {m}")

    d0: list[float] = [1.0] * m
    d1: list[float] = [0.0] * m
    d2: list[float] = [0.0] * m
    for j in range(m - 2):
        d0[j] += lam
        d0[j + 1] += 4.0 * lam
        d0[j + 2] += lam
        d1[j] += -2.0 * lam
        d1[j + 1] += -2.0 * lam
        d2[j] += lam

    l1: list[float] = [0.0] * m
    l2: list[float] = [0.0] * m
    diag: list[float] = [0.0] * m
    for i in range(m):
        if i >= 2:
            l2[i] = d2[i - 2] / diag[i - 2]
        if i >= 1:
            s1 = d1[i - 1]
            if i >= 2:
                s1 -= l2[i] * l1[i - 1] * diag[i - 2]
            l1[i] = s1 / diag[i - 1]
        val_d = d0[i]
        if i >= 1:
            val_d -= l1[i] * l1[i] * diag[i - 1]
        if i >= 2:
            val_d -= l2[i] * l2[i] * diag[i - 2]
        if val_d <= 0.0:
            raise AssertionError(f"Pivot LDL^T tidak positif pada i={i}: {val_d}")
        diag[i] = val_d

    # Forward solve L z = y
    z: list[float] = [0.0] * m
    for i in range(m):
        s = y[i]
        if i >= 1:
            s -= l1[i] * z[i - 1]
        if i >= 2:
            s -= l2[i] * z[i - 2]
        z[i] = s

    # Diagonal solve D w = z
    w: list[float] = [z[i] / diag[i] for i in range(m)]

    # Back solve L^T tau = w
    tau: list[float] = [0.0] * m
    for i in range(m - 1, -1, -1):
        s = w[i]
        if i + 1 < m:
            s -= l1[i + 1] * tau[i + 1]
        if i + 2 < m:
            s -= l2[i + 2] * tau[i + 2]
        tau[i] = s

    # Linear system residual check: max_i |(A tau)_i - y_i|
    max_resid = 0.0
    for i in range(m):
        at = d0[i] * tau[i]
        if i >= 1:
            at += d1[i - 1] * tau[i - 1]
        if i + 1 < m:
            at += d1[i] * tau[i + 1]
        if i >= 2:
            at += d2[i - 2] * tau[i - 2]
        if i + 2 < m:
            at += d2[i] * tau[i + 2]
        resid = abs(at - y[i])
        if resid > max_resid:
            max_resid = resid
    if max_resid >= RESIDUAL_TOL:
        raise AssertionError(f"Residu HP terlalu besar (m={m}): {max_resid:.3e}")

    return tau, max_resid


def one_sided_hp_at(
    y: Sequence[float],
    end_idx: int,
    lam: float = HP_LAMBDA,
) -> tuple[float, float, float]:
    prefix = y[: end_idx + 1]
    tau, max_resid = hp_filter_series(prefix, lam)
    trend_t = tau[-1]
    gap_t = y[end_idx] - trend_t
    return trend_t, gap_t, max_resid


def verify_no_lookahead(
    ratio: Sequence[float],
    start_idx: int,
    gaps_orig: Sequence[float],
) -> None:
    """Prove changing values after t (or appending 2026 rows) leaves gap(t) bit-identical."""
    n_obs = len(ratio)
    for offset, expected_gap in enumerate(gaps_orig):
        t_idx = start_idx + offset
        if t_idx < n_obs - 1:
            for sentinel in (9999999.0, -9999999.0):
                mut = list(ratio)
                for j in range(t_idx + 1, n_obs):
                    mut[j] = sentinel
                _, mut_gap, _ = one_sided_hp_at(mut, t_idx, HP_LAMBDA)
                if mut_gap != expected_gap:
                    raise AssertionError(
                        f"Kebocoran HP satu sisi pada idx={t_idx} sentinel={sentinel}: "
                        f"{mut_gap} != {expected_gap}"
                    )
        else:
            mut_ext = [*ratio, 9999999.0, -9999999.0, 9999999.0, 0.0]
            _, mut_gap, _ = one_sided_hp_at(mut_ext, t_idx, HP_LAMBDA)
            if mut_gap != expected_gap:
                raise AssertionError(
                    f"Kebocoran HP satu sisi saat 2026 palsu ditambah: {mut_gap} != {expected_gap}"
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


def build_index_variants(
    core_series: dict[str, list[float]],
    params: dict[str, Any],
) -> tuple[dict[str, list[float]], float]:
    indicators: list[str] = list(params["indikator"])
    means: dict[str, float] = {k: float(v) for k, v in params["rata_rata"].items()}
    stds: dict[str, float] = {k: float(v) for k, v in params["simpangan_baku"].items()}
    signs: dict[str, float] = {k: float(v) for k, v in params["tanda"].items()}
    n_obs = len(core_series["infl"])

    def compute_weighted(cols: Sequence[str], sign_override: dict[str, float]) -> list[float]:
        w = 1.0 / float(len(cols))
        out: list[float] = []
        for i in range(n_obs):
            acc = 0.0
            for col in cols:
                z = (core_series[col][i] - means[col]) / stds[col]
                acc += z * sign_override[col] * w
            out.append(acc)
        return out

    locked_unrounded = compute_weighted(indicators, signs)
    locked_csv = list(core_series["index_locked_csv"])
    max_round_diff = max(
        abs(a - b) for a, b in zip(locked_csv, locked_unrounded, strict=True)
    )

    flipped_signs = dict(signs)
    flipped_signs["kredit"] = 1.0
    flipped = compute_weighted(indicators, flipped_signs)

    no_credit_cols = [c for c in indicators if c != "kredit"]
    without_credit = compute_weighted(no_credit_cols, signs)

    variants = {
        "terkunci": locked_csv,
        "terkunci_tak_dibulatkan": locked_unrounded,
        "tanda_kredit_dibalik": flipped,
        "tanpa_kredit": without_credit,
    }
    return variants, max_round_diff


def format_spell_short(sp: Spell) -> str:
    if sp.status == "tidak_memburuk":
        return "tidak_memburuk"
    if sp.status == "pulih":
        assert sp.dur_shock is not None
        return str(sp.dur_shock)
    assert sp.min_dur_shock is not None
    return f">={sp.min_dur_shock}"


def spell_definitely_longer(a: Spell, b: Spell) -> str:
    """Return 'ya' if dur(a) strictly exceeds dur(b), 'tidak', or 'tidak_pasti'."""
    if a.status == "tidak_memburuk":
        return "tidak"
    if b.status == "tidak_memburuk":
        return "ya"
    if a.status == "pulih" and b.status == "pulih":
        assert a.dur_shock is not None and b.dur_shock is not None
        return "ya" if a.dur_shock > b.dur_shock else "tidak"
    if a.status == "tersensor" and b.status == "pulih":
        assert a.min_dur_shock is not None and b.dur_shock is not None
        return "ya" if a.min_dur_shock > b.dur_shock else "tidak_pasti"
    if a.status == "pulih" and b.status == "tersensor":
        assert a.dur_shock is not None and b.min_dur_shock is not None
        return "tidak" if a.dur_shock <= b.min_dur_shock else "tidak_pasti"
    return "tidak_pasti"


def lmdi_log_mean(a: float, b: float) -> float:
    if a <= 0.0 or b <= 0.0:
        raise ValueError("LMDI memerlukan nilai positif")
    if abs(a - b) <= 1e-12:
        return 0.5 * (a + b)
    return (a - b) / (math.log(a) - math.log(b))


def decompose_ratio_change(
    c_a: float,
    y_a: float,
    r_a: float,
    c_b: float,
    y_b: float,
    r_b: float,
) -> Decomposition:
    delta_r = r_b - r_a
    lm = lmdi_log_mean(r_b, r_a)
    lmdi_c = lm * math.log(c_b / c_a)
    lmdi_y = -lm * math.log(y_b / y_a)
    lmdi_res = (lmdi_c + lmdi_y) - delta_r
    if abs(lmdi_res) >= DECOMP_TOL:
        raise AssertionError(f"Residu LMDI terlalu besar: {lmdi_res:.3e}")

    shap_c = 100.0 * (c_b - c_a) * 0.5 * ((1.0 / y_a) + (1.0 / y_b))
    shap_y = 100.0 * 0.5 * (c_a + c_b) * ((1.0 / y_b) - (1.0 / y_a))
    shap_res = (shap_c + shap_y) - delta_r
    if abs(shap_res) >= DECOMP_TOL:
        raise AssertionError(f"Residu Shapley terlalu besar: {shap_res:.3e}")

    pct_c = ((c_b / c_a) - 1.0) * 100.0
    pct_y = ((y_b / y_a) - 1.0) * 100.0
    return Decomposition(
        delta_r=delta_r,
        lmdi_credit=lmdi_c,
        lmdi_gdp=lmdi_y,
        lmdi_resid=lmdi_res,
        shapley_credit=shap_c,
        shapley_gdp=shap_y,
        shapley_resid=shap_res,
        pct_credit_change=pct_c,
        pct_gdp_change=pct_y,
    )


def mad_stats(vals: Sequence[float]) -> tuple[float, float]:
    med = statistics.median(vals)
    abs_dev = [abs(v - med) for v in vals]
    mad = statistics.median(abs_dev)
    return med, 1.4826 * mad


def sign_label(val: float) -> int:
    if abs(val) <= TOL:
        return 0
    return 1 if val > 0.0 else -1


def write_csv_string(fieldnames: Sequence[str], rows: Sequence[dict[str, str]]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def run_analysis(
    kode_inti_dir: Path,
    q_ratio_bytes: bytes,
    cr_nom_bytes: bytes,
    fetch_meta: dict[str, Any],
    out_dir: Path,
) -> tuple[dict[str, str], dict[str, Any]]:
    core_q, core_series, params, core_hashes = load_core_inputs(kode_inti_dir)
    q_all, ratio_all = parse_fred_csv("QIDPAM770A", q_ratio_bytes)
    q_cr, credit_nom_all = parse_fred_csv("CRDQIDAPABIS", cr_nom_bytes)
    if q_all != q_cr:
        raise AssertionError("Daftar triwulan QIDPAM770A dan CRDQIDAPABIS tidak identik")

    all_pos = {q: i for i, q in enumerate(q_all)}
    core_pos = {q: i for i, q in enumerate(core_q)}
    rep_start = all_pos["1991Q1"]
    rep_indices = list(range(rep_start, len(q_all)))
    assert [q_all[i] for i in rep_indices] == core_q

    # Implied annual nominal GDP in billion rupiah: Y_t = 100 * C_t / R_t
    gdp_imp_all: list[float] = [
        100.0 * c_val / r_val for c_val, r_val in zip(credit_nom_all, ratio_all, strict=True)
    ]

    # B. One-sided HP gap (lambda=400,000), estimated recursively from 1976Q1..t
    trends_rep: list[float] = []
    gaps_rep: list[float] = []
    max_hp_resid = 0.0
    for idx in rep_indices:
        tr, gp, resid = one_sided_hp_at(ratio_all, idx, HP_LAMBDA)
        trends_rep.append(tr)
        gaps_rep.append(gp)
        if resid > max_hp_resid:
            max_hp_resid = resid
    verify_no_lookahead(ratio_all, rep_start, gaps_rep)

    # C. 20-quarter change robustness measure
    delta20_rep: list[float] = [ratio_all[idx] - ratio_all[idx - 20] for idx in rep_indices]

    # 1. Build celah-kredit-b05.csv
    eps97_start, eps97_end = core_pos["1997Q3"], core_pos["1999Q4"]
    pre_shock_sets: dict[str, set[int]] = {}
    all_pre_shock: set[int] = set()
    for st_q in SHOCK_STARTS:
        s_i = core_pos[st_q]
        win = set(range(s_i - 12, s_i))
        pre_shock_sets[st_q] = win
        all_pre_shock.update(win)

    celah_fields = (
        "triwulan",
        "rasio_kredit_pdb_pct",
        "kredit_nominal_miliar_idr",
        "pdb_nominal_tersirat_miliar_idr",
        "tren_hp_1sisi",
        "celah_hp_pp",
        "perubahan_20q_pp",
        "kredit_riil_yoy_data_inti",
        "kurs_kumulatif_data_inti",
        "di_atas_2pp",
        "di_atas_10pp",
        "beda_tanda_gap_vs_delta20",
        "beda_gerak_1q_gap_vs_delta20",
        "dalam_12q_pra_shock",
        "dalam_1997q3_1999q4",
    )
    celah_rows: list[dict[str, str]] = []
    disagree_sign_quarters: list[str] = []
    disagree_move_quarters: list[str] = []

    for i, q in enumerate(core_q):
        idx_all = rep_indices[i]
        gp = gaps_rep[i]
        d20 = delta20_rep[i]
        sg_gp = sign_label(gp)
        sg_d20 = sign_label(d20)
        beda_tanda = sg_gp != sg_d20
        if beda_tanda:
            disagree_sign_quarters.append(q)

        beda_gerak_str = ""
        if i >= 1:
            dg = gaps_rep[i] - gaps_rep[i - 1]
            dd = delta20_rep[i] - delta20_rep[i - 1]
            beda_gerak = (dg * dd) < 0.0
            beda_gerak_str = "ya" if beda_gerak else "tidak"
            if beda_gerak:
                disagree_move_quarters.append(q)

        pre_tags = [st for st in SHOCK_STARTS if i in pre_shock_sets[st]]
        celah_rows.append(
            {
                "triwulan": q,
                "rasio_kredit_pdb_pct": f"{ratio_all[idx_all]:.6f}",
                "kredit_nominal_miliar_idr": f"{credit_nom_all[idx_all]:.6f}",
                "pdb_nominal_tersirat_miliar_idr": f"{gdp_imp_all[idx_all]:.6f}",
                "tren_hp_1sisi": f"{trends_rep[i]:.6f}",
                "celah_hp_pp": f"{gp:.6f}",
                "perubahan_20q_pp": f"{d20:.6f}",
                "kredit_riil_yoy_data_inti": f"{core_series['kredit'][i]:.6f}",
                "kurs_kumulatif_data_inti": f"{core_series['kurs_kumulatif'][i]:.6f}",
                "di_atas_2pp": "ya" if gp > REF_LOW else "tidak",
                "di_atas_10pp": "ya" if gp > REF_HIGH else "tidak",
                "beda_tanda_gap_vs_delta20": "ya" if beda_tanda else "tidak",
                "beda_gerak_1q_gap_vs_delta20": beda_gerak_str,
                "dalam_12q_pra_shock": ";".join(pre_tags),
                "dalam_1997q3_1999q4": "ya" if eps97_start <= i <= eps97_end else "tidak",
            }
        )

    # 2. Scan jumps (Rule G) BEFORE building sensitivity rows in korelasi & revisi CSVs
    dln_c: list[float] = []
    dr_vals: list[float] = []
    dln_y: list[float] = []
    scan_q: list[str] = []
    for i in range(1, len(q_all)):
        scan_q.append(q_all[i])
        dln_c.append(math.log(credit_nom_all[i] / credit_nom_all[i - 1]) * 100.0)
        dr_vals.append(ratio_all[i] - ratio_all[i - 1])
        dln_y.append(math.log(gdp_imp_all[i] / gdp_imp_all[i - 1]) * 100.0)

    eps97_all_start = all_pos["1997Q3"]
    eps97_all_end = all_pos["1999Q4"]
    med_c, scale_c = mad_stats(dln_c)
    med_r, scale_r = mad_stats(dr_vals)
    med_y, scale_y = mad_stats(dln_y)

    revisi_fields = (
        "bagian",
        "seri_atau_uji",
        "triwulan",
        "nilai",
        "median_seri",
        "skala_mad",
        "batas_3mad_bawah",
        "batas_3mad_atas",
        "dalam_1997q3_1999q4",
        "outlier_di_luar_1997_1999",
        "peringkat_abs",
        "catatan",
    )
    revisi_rows: list[dict[str, str]] = []

    # 2025Q4 vintage check vs June->Dec 2026 note
    c_2025q4_tril = credit_nom_all[-1] / 1000.0
    revisi_rows.append(
        {
            "bagian": "ringkasan_2025q4",
            "seri_atau_uji": "CRDQIDAPABIS_2025Q4_triliun_idr",
            "triwulan": "2025Q4",
            "nilai": f"{c_2025q4_tril:.6f}",
            "median_seri": "",
            "skala_mad": "",
            "batas_3mad_bawah": "",
            "batas_3mad_atas": "",
            "dalam_1997q3_1999q4": "tidak",
            "outlier_di_luar_1997_1999": "tidak_berlaku",
            "peringkat_abs": "",
            "catatan": (
                "catatan paket: revisi 2025Q4 dari 9665 menjadi 12117 triliun rupiah "
                "antara rilis Juni dan Desember 2026"
            ),
        }
    )

    jump_series_specs = (
        ("diff1_ln_kredit_pct", dln_c, med_c, scale_c),
        ("diff1_rasio_pp", dr_vals, med_r, scale_r),
        ("diff1_ln_pdb_tersirat_pct", dln_y, med_y, scale_y),
    )
    non97_jump_indices_by_series: dict[str, set[int]] = {}
    all_non97_credit_jumps: set[int] = set()
    all_non97_ratio_jumps: set[int] = set()

    for label, vals, med, scl in jump_series_specs:
        lo = med - 3.0 * scl
        hi = med + 3.0 * scl
        ranked = sorted(range(len(vals)), key=lambda k: abs(vals[k]), reverse=True)
        rank_map = {k: r + 1 for r, k in enumerate(ranked)}
        flagged_non97: set[int] = set()

        for k, v in enumerate(vals):
            all_idx = k + 1
            in_97 = eps97_all_start <= all_idx <= eps97_all_end
            is_out = abs(v - med) > 3.0 * scl
            out_non97 = is_out and not in_97
            if out_non97:
                flagged_non97.add(all_idx)
                if label == "diff1_ln_kredit_pct":
                    all_non97_credit_jumps.add(all_idx)
                if label == "diff1_rasio_pp":
                    all_non97_ratio_jumps.add(all_idx)
            if out_non97 or rank_map[k] <= 10:
                revisi_rows.append(
                    {
                        "bagian": "lompatan_1q",
                        "seri_atau_uji": label,
                        "triwulan": scan_q[k],
                        "nilai": f"{v:.6f}",
                        "median_seri": f"{med:.6f}",
                        "skala_mad": f"{scl:.6f}",
                        "batas_3mad_bawah": f"{lo:.6f}",
                        "batas_3mad_atas": f"{hi:.6f}",
                        "dalam_1997q3_1999q4": "ya" if in_97 else "tidak",
                        "outlier_di_luar_1997_1999": "ya" if out_non97 else "tidak",
                        "peringkat_abs": str(rank_map[k]),
                        "catatan": "top10_abs" if rank_map[k] <= 10 else "outlier_3mad_non97",
                    }
                )
        non97_jump_indices_by_series[label] = flagged_non97

    # Vintage algebraic check: |(kredit + infl) - diff4(ln C_t)*100|
    vintage_diffs: list[tuple[str, float, float, float]] = []
    max_vintage_diff = 0.0
    max_vintage_q = ""
    for i, q in enumerate(core_q):
        idx_all = rep_indices[i]
        d4_ln_c = math.log(credit_nom_all[idx_all] / credit_nom_all[idx_all - 4]) * 100.0
        implied_d4 = core_series["kredit"][i] + core_series["infl"][i]
        diff_v = abs(implied_d4 - d4_ln_c)
        if diff_v > max_vintage_diff:
            max_vintage_diff = diff_v
            max_vintage_q = q
        vintage_diffs.append((q, implied_d4, d4_ln_c, diff_v))

    for q, implied_d4, d4_ln_c, diff_v in sorted(
        vintage_diffs, key=lambda item: item[3], reverse=True
    )[:10]:
        revisi_rows.append(
            {
                "bagian": "cek_vintage",
                "seri_atau_uji": "kredit_plus_infl_vs_diff4_ln_CRDQIDAPABIS",
                "triwulan": q,
                "nilai": f"{diff_v:.6f}",
                "median_seri": f"{implied_d4:.6f}",
                "skala_mad": f"{d4_ln_c:.6f}",
                "batas_3mad_bawah": "",
                "batas_3mad_atas": "",
                "dalam_1997q3_1999q4": (
                    "ya" if eps97_start <= core_pos[q] <= eps97_end else "tidak"
                ),
                "outlier_di_luar_1997_1999": "tidak_berlaku",
                "peringkat_abs": "",
                "catatan": "selisih_absolut_poin_persen_data_inti_vs_fred",
            }
        )

    # Sensitivity: splice-adjust discrete non-1997-99 jump outliers in ratio and log credit
    non97_rep_credit_affected: set[int] = set()
    for j_all in all_non97_credit_jumps:
        for t_all in range(j_all, min(j_all + 4, len(q_all))):
            if t_all >= rep_start:
                non97_rep_credit_affected.add(t_all - rep_start)

    non97_rep_delta20_affected: set[int] = set()
    for j_all in all_non97_ratio_jumps:
        for t_all in range(j_all, min(j_all + 20, len(q_all))):
            if t_all >= rep_start:
                non97_rep_delta20_affected.add(t_all - rep_start)

    non97_rep_ratio_jump_only: set[int] = {
        j_all - rep_start for j_all in all_non97_ratio_jumps if j_all >= rep_start
    }
    non97_rep_any_jump_window: set[int] = non97_rep_credit_affected | non97_rep_delta20_affected

    # Splice-adjusted ratio (replace flagged non-1997-99 1Q jumps with median dR)
    ratio_spliced = list(ratio_all)
    if all_non97_ratio_jumps:
        cum_adj = 0.0
        for i in range(1, len(q_all)):
            if i in all_non97_ratio_jumps:
                jump = (ratio_all[i] - ratio_all[i - 1]) - med_r
                cum_adj += jump
            ratio_spliced[i] = ratio_all[i] - cum_adj
    gaps_spliced: list[float] = []
    for idx in rep_indices:
        _, gp_sp, _ = one_sided_hp_at(ratio_spliced, idx, HP_LAMBDA)
        gaps_spliced.append(gp_sp)

    # 3. Build korelasi-dan-ambang-b05.csv (E.1, E.2, C summary, G sensitivity)
    korelasi_fields = (
        "bagian",
        "ukuran_atau_jendela",
        "sampel",
        "n",
        "pearson",
        "spearman",
        "nilai_awal",
        "nilai_akhir",
        "min",
        "maks",
        "jumlah_di_atas_2pp",
        "pangsa_di_atas_2pp",
        "jumlah_di_atas_10pp",
        "pangsa_di_atas_10pp",
        "catatan",
    )
    korelasi_rows: list[dict[str, str]] = []

    no97_idx = [i for i in range(len(core_q)) if not (eps97_start <= i <= eps97_end)]
    clean_no_jump_idx = [i for i in range(len(core_q)) if i not in non97_rep_any_jump_window]
    clean_no97_no_jump_idx = [
        i for i in no97_idx if i not in non97_rep_any_jump_window
    ]

    kredit_vals = core_series["kredit"]
    corr_specs = (
        (
            "kredit_riil_vs_celah_hp",
            kredit_vals,
            gaps_rep,
            "penuh_1991Q1_2025Q4",
            list(range(len(core_q))),
            "deskriptif_tanpa_nilai_p",
        ),
        (
            "kredit_riil_vs_celah_hp",
            kredit_vals,
            gaps_rep,
            "tanpa_1997Q3_1999Q4",
            no97_idx,
            "deskriptif_tanpa_nilai_p",
        ),
        (
            "kredit_riil_vs_delta20",
            kredit_vals,
            delta20_rep,
            "penuh_1991Q1_2025Q4",
            list(range(len(core_q))),
            "ketahanan_perubahan_20q",
        ),
        (
            "kredit_riil_vs_delta20",
            kredit_vals,
            delta20_rep,
            "tanpa_1997Q3_1999Q4",
            no97_idx,
            "ketahanan_perubahan_20q",
        ),
        (
            "kredit_riil_vs_celah_hp",
            kredit_vals,
            gaps_rep,
            "sensitivitas_buang_jendela_lompatan_non97",
            clean_no_jump_idx,
            "cek_aturan_G",
        ),
        (
            "kredit_riil_vs_celah_hp",
            kredit_vals,
            gaps_rep,
            "sensitivitas_tanpa_97_dan_lompatan_non97",
            clean_no97_no_jump_idx,
            "cek_aturan_G",
        ),
        (
            "kredit_riil_vs_celah_hp_sambung",
            kredit_vals,
            gaps_spliced,
            "penuh_rasio_disambung_lompatan_non97",
            list(range(len(core_q))),
            "cek_aturan_G_sambung_diskret",
        ),
        (
            "kredit_riil_vs_celah_hp_sambung",
            kredit_vals,
            gaps_spliced,
            "tanpa_97_rasio_disambung_lompatan_non97",
            no97_idx,
            "cek_aturan_G_sambung_diskret",
        ),
    )
    corr_summary: dict[str, dict[str, float | int]] = {}
    for pair_name, xs_all, ys_all, s_name, idxs, note in corr_specs:
        xs = [xs_all[i] for i in idxs]
        ys = [ys_all[i] for i in idxs]
        pr = pearson_corr(xs, ys)
        sr = spearman_corr(xs, ys)
        corr_summary[f"{pair_name}|{s_name}"] = {
            "n": len(idxs),
            "pearson": round(pr, 4),
            "spearman": round(sr, 4),
        }
        korelasi_rows.append(
            {
                "bagian": "korelasi_e1",
                "ukuran_atau_jendela": pair_name,
                "sampel": s_name,
                "n": str(len(idxs)),
                "pearson": f"{pr:.6f}",
                "spearman": f"{sr:.6f}",
                "nilai_awal": "",
                "nilai_akhir": "",
                "min": "",
                "maks": "",
                "jumlah_di_atas_2pp": "",
                "pangsa_di_atas_2pp": "",
                "jumlah_di_atas_10pp": "",
                "pangsa_di_atas_10pp": "",
                "catatan": note,
            }
        )

    def add_threshold_row(
        part: str,
        label: str,
        sampel: str,
        idxs: Sequence[int],
        vals: Sequence[float],
        note: str,
    ) -> dict[str, Any]:
        sub = [vals[i] for i in idxs]
        cnt2 = sum(1 for v in sub if v > REF_LOW)
        cnt10 = sum(1 for v in sub if v > REF_HIGH)
        sh2 = float(cnt2) / float(len(sub))
        sh10 = float(cnt10) / float(len(sub))
        korelasi_rows.append(
            {
                "bagian": part,
                "ukuran_atau_jendela": label,
                "sampel": sampel,
                "n": str(len(sub)),
                "pearson": "",
                "spearman": "",
                "nilai_awal": f"{sub[0]:.6f}",
                "nilai_akhir": f"{sub[-1]:.6f}",
                "min": f"{min(sub):.6f}",
                "maks": f"{max(sub):.6f}",
                "jumlah_di_atas_2pp": str(cnt2),
                "pangsa_di_atas_2pp": f"{sh2:.6f}",
                "jumlah_di_atas_10pp": str(cnt10),
                "pangsa_di_atas_10pp": f"{sh10:.6f}",
                "catatan": note,
            }
        )
        return {
            "n": len(sub),
            "start": round(sub[0], 4),
            "end": round(sub[-1], 4),
            "min": round(min(sub), 4),
            "max": round(max(sub), 4),
            "cnt2": cnt2,
            "share2": round(sh2, 4),
            "cnt10": cnt10,
            "share10": round(sh10, 4),
        }

    thresh_summary: dict[str, Any] = {}
    for st_q in SHOCK_STARTS:
        s_idxs = sorted(pre_shock_sets[st_q])
        rng_label = f"{core_q[s_idxs[0]]}-{core_q[s_idxs[-1]]}"
        thresh_summary[f"pra_{st_q}"] = add_threshold_row(
            "pra_shock_12q_e2",
            f"12q_sebelum_{st_q}",
            rng_label,
            s_idxs,
            gaps_rep,
            "jendela_[t0-12,t0-1]",
        )

    all_rep_idx = list(range(len(core_q)))
    pre_all_idx = sorted(all_pre_shock)
    non_pre_idx = [i for i in all_rep_idx if i not in all_pre_shock]
    thresh_summary["semua_triwulan"] = add_threshold_row(
        "alarm_palsu_e2",
        "semua_triwulan",
        "1991Q1-2025Q4",
        all_rep_idx,
        gaps_rep,
        "acuan_pangsa_total_basel_2pp_10pp",
    )
    thresh_summary["semua_12q_pra_shock"] = add_threshold_row(
        "alarm_palsu_e2",
        "gabungan_12q_pra_shock",
        "4x12_triwulan",
        pre_all_idx,
        gaps_rep,
        "total_triwulan_sebelum_4_shock",
    )
    thresh_summary["di_luar_12q_pra_shock"] = add_threshold_row(
        "alarm_palsu_e2",
        "di_luar_12q_pra_shock",
        "bukan_pra_shock",
        non_pre_idx,
        gaps_rep,
        "memperlihatkan_alarm_palsu",
    )
    thresh_summary["sambung_semua_triwulan"] = add_threshold_row(
        "sensitivitas_aturan_G",
        "celah_hp_sambung_semua",
        "1991Q1-2025Q4",
        all_rep_idx,
        gaps_spliced,
        "setelah_penyesuaian_lompatan_non97",
    )
    thresh_summary["sambung_di_luar_pra_shock"] = add_threshold_row(
        "sensitivitas_aturan_G",
        "celah_hp_sambung_non_pra",
        "bukan_pra_shock",
        non_pre_idx,
        gaps_spliced,
        "setelah_penyesuaian_lompatan_non97",
    )
    korelasi_rows.append(
        {
            "bagian": "ketahanan_delta20_c",
            "ukuran_atau_jendela": "beda_tanda_gap_vs_delta20",
            "sampel": "1991Q1-2025Q4",
            "n": str(len(disagree_sign_quarters)),
            "pearson": "",
            "spearman": "",
            "nilai_awal": disagree_sign_quarters[0] if disagree_sign_quarters else "",
            "nilai_akhir": disagree_sign_quarters[-1] if disagree_sign_quarters else "",
            "min": "",
            "maks": "",
            "jumlah_di_atas_2pp": "",
            "pangsa_di_atas_2pp": f"{len(disagree_sign_quarters) / 140.0:.6f}",
            "jumlah_di_atas_10pp": "",
            "pangsa_di_atas_10pp": "",
            "catatan": ";".join(disagree_sign_quarters),
        }
    )
    korelasi_rows.append(
        {
            "bagian": "ketahanan_delta20_c",
            "ukuran_atau_jendela": "beda_gerak_1q_gap_vs_delta20",
            "sampel": "1991Q2-2025Q4",
            "n": str(len(disagree_move_quarters)),
            "pearson": "",
            "spearman": "",
            "nilai_awal": disagree_move_quarters[0] if disagree_move_quarters else "",
            "nilai_akhir": disagree_move_quarters[-1] if disagree_move_quarters else "",
            "min": "",
            "maks": "",
            "jumlah_di_atas_2pp": "",
            "pangsa_di_atas_2pp": f"{len(disagree_move_quarters) / 139.0:.6f}",
            "jumlah_di_atas_10pp": "",
            "pangsa_di_atas_10pp": "",
            "catatan": ";".join(disagree_move_quarters),
        }
    )

    # 4. Build tiga-versi-indeks-b05.csv (E.3, E.4)
    variants, max_round_diff = build_index_variants(core_series, params)
    version_order = ("terkunci", "tanda_kredit_dibalik", "tanpa_kredit")
    late_start = core_pos["2003Q1"]
    top10_by_version: dict[str, list[tuple[str, float]]] = {}
    for v_name in (*version_order, "terkunci_tak_dibulatkan"):
        vals = variants[v_name]
        ranked = sorted(range(late_start, len(core_q)), key=lambda i: (-vals[i], i))[:10]
        top10_by_version[v_name] = [(core_q[i], vals[i]) for i in ranked]
    locked_top10_set = {q for q, _ in top10_by_version["terkunci"]}

    case_by_ver: dict[tuple[str, str], CaseStats] = {}
    for v_name in (*version_order, "terkunci_tak_dibulatkan"):
        vals = variants[v_name]
        for win_label, _, start_q, end_q in CASE_WINDOWS:
            s_i, e_i = core_pos[start_q], core_pos[end_q]
            peak_i = max(range(s_i, e_i + 1), key=lambda i: (vals[i], -i))
            win_mean = math.fsum(vals[s_i : e_i + 1]) / float(e_i - s_i + 1)
            sp_map = {b: eval_spell(vals, s_i, b, 1.0) for b in BASELINES}
            rapuh, alasan = fragility_flag(sp_map)
            case_by_ver[(v_name, win_label)] = CaseStats(
                version=v_name,
                window=win_label,
                anchor_shock=start_q,
                peak_q=core_q[peak_i],
                peak_val=vals[peak_i],
                win_mean=win_mean,
                spells=sp_map,
                fragile=rapuh,
                fragile_reason=alasan,
            )

    # Assert locked matches B14 known exact recovery times (29/29/28 and 18/>=24/18)
    lk97 = case_by_ver[("terkunci", "1997Q3-1999Q4")].spells
    lk20 = case_by_ver[("terkunci", "2020Q1-2021Q4")].spells
    assert [format_spell_short(lk97[b]) for b in BASELINES] == ["29", "29", "28"], (
        f"Ketidakcocokan B14 1997Q3: {[format_spell_short(lk97[b]) for b in BASELINES]}"
    )
    assert [format_spell_short(lk20[b]) for b in BASELINES] == ["18", ">=24", "18"], (
        f"Ketidakcocokan B14 2020Q1: {[format_spell_short(lk20[b]) for b in BASELINES]}"
    )

    ind3_fields = (
        "bagian",
        "versi_indeks",
        "jendela_atau_id",
        "triwulan_puncak",
        "nilai_puncak",
        "rata_rata_jendela",
        "pulih_4q",
        "pulih_8q",
        "pulih_12q",
        "rapuh_antar_baseline",
        "alasan_rapuh",
        "irisan_top10_2003_vs_terkunci",
        "bertahan_semua_versi",
        "detail",
    )
    ind3_rows: list[dict[str, str]] = []

    for v_name in (*version_order, "terkunci_tak_dibulatkan"):
        top_set = {q for q, _ in top10_by_version[v_name]}
        overlap = len(locked_top10_set & top_set)
        for win_label, _, _, _ in CASE_WINDOWS:
            cs = case_by_ver[(v_name, win_label)]
            ind3_rows.append(
                {
                    "bagian": "studi_kasus_e3",
                    "versi_indeks": v_name,
                    "jendela_atau_id": win_label,
                    "triwulan_puncak": cs.peak_q,
                    "nilai_puncak": f"{cs.peak_val:.6f}",
                    "rata_rata_jendela": f"{cs.win_mean:.6f}",
                    "pulih_4q": format_spell_short(cs.spells[4]),
                    "pulih_8q": format_spell_short(cs.spells[8]),
                    "pulih_12q": format_spell_short(cs.spells[12]),
                    "rapuh_antar_baseline": cs.fragile,
                    "alasan_rapuh": cs.fragile_reason,
                    "irisan_top10_2003_vs_terkunci": str(overlap),
                    "bertahan_semua_versi": "",
                    "detail": (
                        f"korelasi_spearman_vs_terkunci="
                        f"{spearman_corr(variants['terkunci'], variants[v_name]):.4f}"
                    ),
                }
            )
        top_list_str = ";".join(f"{q}:{val:.4f}" for q, val in top10_by_version[v_name])
        ind3_rows.append(
            {
                "bagian": "top10_sejak_2003_e3",
                "versi_indeks": v_name,
                "jendela_atau_id": "2003Q1-2025Q4",
                "triwulan_puncak": top10_by_version[v_name][0][0],
                "nilai_puncak": f"{top10_by_version[v_name][0][1]:.6f}",
                "rata_rata_jendela": "",
                "pulih_4q": "",
                "pulih_8q": "",
                "pulih_12q": "",
                "rapuh_antar_baseline": "",
                "alasan_rapuh": "",
                "irisan_top10_2003_vs_terkunci": str(overlap),
                "bertahan_semua_versi": "",
                "detail": top_list_str,
            }
        )

    # E.4 Pre-registered conclusions C1..C8 evaluated strictly on the 3 versions
    conclusions_eval: dict[str, dict[str, str]] = {}
    lk_peak97 = case_by_ver[("terkunci", "1997Q3-1999Q4")].peak_q
    lk_peak20 = case_by_ver[("terkunci", "2020Q1-2021Q4")].peak_q

    def eval_c_for_version(cid: str, v_name: str) -> tuple[str, str]:
        c97 = case_by_ver[(v_name, "1997Q3-1999Q4")]
        c20 = case_by_ver[(v_name, "2020Q1-2021Q4")]
        top_set = {q for q, _ in top10_by_version[v_name]}
        ov = len(locked_top10_set & top_set)
        if cid == "C1":
            ok = c97.peak_val > c20.peak_val
            return ("ya" if ok else "tidak"), f"{c97.peak_val:.4f}_vs_{c20.peak_val:.4f}"
        if cid == "C2":
            ok = c97.win_mean > c20.win_mean
            return ("ya" if ok else "tidak"), f"{c97.win_mean:.4f}_vs_{c20.win_mean:.4f}"
        if cid == "C3a":
            ok = c97.peak_q == lk_peak97
            return ("ya" if ok else "tidak"), f"{c97.peak_q}_vs_{lk_peak97}"
        if cid == "C3b":
            ok = c20.peak_q == lk_peak20
            return ("ya" if ok else "tidak"), f"{c20.peak_q}_vs_{lk_peak20}"
        if cid == "C4":
            sp = c97.spells[8]
            if sp.status == "pulih":
                assert sp.dur_shock is not None
                return ("ya" if sp.dur_shock > 12 else "tidak"), f"8q={sp.dur_shock}"
            if sp.status == "tersensor":
                assert sp.min_dur_shock is not None
                res = "ya" if sp.min_dur_shock > 12 else "tidak_pasti"
                return res, f"8q>={sp.min_dur_shock}"
            return "tidak", "8q=tidak_memburuk"
        if cid == "C5":
            sp = c20.spells[8]
            return ("ya" if sp.status == "tersensor" else "tidak"), f"8q={format_spell_short(sp)}"
        if cid == "C6":
            checks = [
                spell_definitely_longer(c97.spells[b], c20.spells[b]) for b in BASELINES
            ]
            if all(ch == "ya" for ch in checks):
                res = "ya"
            elif any(ch == "tidak" for ch in checks):
                res = "tidak"
            else:
                res = "tidak_pasti"
            return res, f"4/8/12={','.join(checks)}"
        if cid == "C7":
            ok = c97.fragile == "tidak" and c20.fragile == "tidak"
            return (
                ("ya" if ok else "tidak"),
                f"1997={c97.fragile}({c97.fragile_reason});2020={c20.fragile}({c20.fragile_reason})",
            )
        if cid == "C8":
            return ("ya" if ov >= 8 else "tidak"), f"irisan={ov}/10"
        raise ValueError(f"ID kesimpulan tidak dikenal: {cid}")

    c_ids = ("C1", "C2", "C3a", "C3b", "C4", "C5", "C6", "C7", "C8")
    c_desc = {
        "C1": "puncak_1997_lebih_tinggi_dari_2020",
        "C2": "rerata_jendela_1997_lebih_tinggi_dari_2020",
        "C3a": "triwulan_puncak_1997_sama_dengan_terkunci",
        "C3b": "triwulan_puncak_2020_sama_dengan_terkunci",
        "C4": "lama_pulih_1997_baseline_8q_lebih_dari_12q",
        "C5": "2020_baseline_8q_tersensor_sampai_2025q4",
        "C6": "1997_pasti_lebih_lama_dari_2020_pada_4_8_12q",
        "C7": "tidak_rapuh_antar_baseline_pada_1997_dan_2020",
        "C8": "irisan_top10_2003_minimal_8_dari_10",
    }
    for cid in c_ids:
        ver_results: dict[str, str] = {}
        ver_details: dict[str, str] = {}
        for v_name in version_order:
            res, det = eval_c_for_version(cid, v_name)
            ver_results[v_name] = res
            ver_details[v_name] = det
        holds_all = "ya" if all(ver_results[v] == "ya" for v in version_order) else "tidak"
        conclusions_eval[cid] = {**ver_results, "bertahan_semua_versi": holds_all}
        for v_name in version_order:
            ind3_rows.append(
                {
                    "bagian": "kesimpulan_e4",
                    "versi_indeks": v_name,
                    "jendela_atau_id": f"{cid}:{c_desc[cid]}",
                    "triwulan_puncak": "",
                    "nilai_puncak": "",
                    "rata_rata_jendela": "",
                    "pulih_4q": "",
                    "pulih_8q": "",
                    "pulih_12q": "",
                    "rapuh_antar_baseline": "",
                    "alasan_rapuh": "",
                    "irisan_top10_2003_vs_terkunci": "",
                    "bertahan_semua_versi": holds_all,
                    "detail": f"hasil={ver_results[v_name]} ({ver_details[v_name]})",
                }
            )

    # 5. Build dekomposisi-penyebut-b05.csv (Rule F)
    penyebut_fields = (
        "jendela_krisis",
        "tipe_baris",
        "dari_triwulan",
        "ke_triwulan",
        "rasio_awal_pct",
        "rasio_akhir_pct",
        "delta_rasio_pp",
        "lmdi_bagian_kredit_pp",
        "lmdi_bagian_pdb_pp",
        "lmdi_residu_pp",
        "shapley_bagian_kredit_pp",
        "shapley_bagian_pdb_pp",
        "shapley_residu_pp",
        "perubahan_kredit_nominal_pct",
        "perubahan_pdb_tersirat_pct",
        "kurs_kumulatif_awal",
        "kurs_kumulatif_akhir",
        "delta_kurs_kumulatif_log_pct",
        "infl_akhir_yoy",
        "pdb_akhir_yoy",
        "kredit_riil_akhir_yoy",
        "lompatan_non97_pada_rentang",
    )
    penyebut_rows: list[dict[str, str]] = []
    denom_summary: dict[str, Any] = {}

    def add_decomp(win_label: str, row_type: str, q_a: str, q_b: str) -> dict[str, Any]:
        ia, ib = all_pos[q_a], all_pos[q_b]
        dc = decompose_ratio_change(
            credit_nom_all[ia],
            gdp_imp_all[ia],
            ratio_all[ia],
            credit_nom_all[ib],
            gdp_imp_all[ib],
            ratio_all[ib],
        )
        ca, cb = core_pos[q_a], core_pos[q_b]
        kc_a = core_series["kurs_kumulatif"][ca]
        kc_b = core_series["kurs_kumulatif"][cb]
        has_jump = any(ia < j <= ib for j in (all_non97_credit_jumps | all_non97_ratio_jumps))
        penyebut_rows.append(
            {
                "jendela_krisis": win_label,
                "tipe_baris": row_type,
                "dari_triwulan": q_a,
                "ke_triwulan": q_b,
                "rasio_awal_pct": f"{ratio_all[ia]:.6f}",
                "rasio_akhir_pct": f"{ratio_all[ib]:.6f}",
                "delta_rasio_pp": f"{dc.delta_r:.6f}",
                "lmdi_bagian_kredit_pp": f"{dc.lmdi_credit:.6f}",
                "lmdi_bagian_pdb_pp": f"{dc.lmdi_gdp:.6f}",
                "lmdi_residu_pp": f"{dc.lmdi_resid:.3e}",
                "shapley_bagian_kredit_pp": f"{dc.shapley_credit:.6f}",
                "shapley_bagian_pdb_pp": f"{dc.shapley_gdp:.6f}",
                "shapley_residu_pp": f"{dc.shapley_resid:.3e}",
                "perubahan_kredit_nominal_pct": f"{dc.pct_credit_change:.6f}",
                "perubahan_pdb_tersirat_pct": f"{dc.pct_gdp_change:.6f}",
                "kurs_kumulatif_awal": f"{kc_a:.6f}",
                "kurs_kumulatif_akhir": f"{kc_b:.6f}",
                "delta_kurs_kumulatif_log_pct": f"{kc_b - kc_a:.6f}",
                "infl_akhir_yoy": f"{core_series['infl'][cb]:.6f}",
                "pdb_akhir_yoy": f"{core_series['pdb'][cb]:.6f}",
                "kredit_riil_akhir_yoy": f"{core_series['kredit'][cb]:.6f}",
                "lompatan_non97_pada_rentang": "ya" if has_jump else "tidak",
            }
        )
        return {
            "from": q_a,
            "to": q_b,
            "r_start": round(ratio_all[ia], 2),
            "r_end": round(ratio_all[ib], 2),
            "delta_r": round(dc.delta_r, 2),
            "lmdi_credit": round(dc.lmdi_credit, 2),
            "lmdi_gdp": round(dc.lmdi_gdp, 2),
            "shapley_credit": round(dc.shapley_credit, 2),
            "shapley_gdp": round(dc.shapley_gdp, 2),
            "pct_credit": round(dc.pct_credit_change, 2),
            "pct_gdp": round(dc.pct_gdp_change, 2),
            "delta_kurs_log_pct": round(kc_b - kc_a, 2),
        }

    for win_label, pre_q, start_q, end_q in CASE_WINDOWS:
        s_all, e_all = all_pos[start_q], all_pos[end_q]
        peak_all = max(range(s_all, e_all + 1), key=lambda idx: (ratio_all[idx], -idx))
        peak_q = q_all[peak_all]
        denom_summary[win_label] = {
            "pra_ke_puncak": add_decomp(win_label, "pra_ke_puncak_rasio", pre_q, peak_q),
            "puncak_ke_akhir": add_decomp(win_label, "puncak_rasio_ke_akhir", peak_q, end_q),
            "pra_ke_akhir": add_decomp(win_label, "pra_ke_akhir", pre_q, end_q),
            "awal_ke_akhir": add_decomp(win_label, "awal_ke_akhir", start_q, end_q),
        }
        p_all = all_pos[pre_q]
        for idx in range(p_all + 1, e_all + 1):
            add_decomp(win_label, "per_triwulan", q_all[idx - 1], q_all[idx])

    # Add sensitivity summary row on vintage/jump impact on B05 outputs
    ind_jumps_in_97 = sorted(
        q_all[i] for i in (all_non97_credit_jumps | all_non97_ratio_jumps)
        if eps97_all_start <= i <= eps97_all_end
    )
    ind_jumps_non97 = sorted(
        q_all[i] for i in (all_non97_credit_jumps | all_non97_ratio_jumps)
    )
    revisi_rows.append(
        {
            "bagian": "ringkasan_dampak_aturan_G",
            "seri_atau_uji": "dampak_lompatan_non97_pada_korelasi_dan_indeks",
            "triwulan": ";".join(ind_jumps_non97),
            "nilai": str(len(non97_rep_any_jump_window)),
            "median_seri": str(len(non97_rep_ratio_jump_only)),
            "skala_mad": str(len(ind_jumps_in_97)),
            "batas_3mad_bawah": "",
            "batas_3mad_atas": "",
            "dalam_1997q3_1999q4": "tidak",
            "outlier_di_luar_1997_1999": "ya" if ind_jumps_non97 else "tidak",
            "peringkat_abs": "",
            "catatan": (
                f"triwulan_terdampak_kredit_3q={len(non97_rep_credit_affected)};"
                f"delta20_20q={len(non97_rep_delta20_affected)};"
                f"vintage_max_diff={max_vintage_diff:.6f}_pada_{max_vintage_q}"
            ),
        }
    )

    csv_contents: dict[str, str] = {
        "celah-kredit-b05.csv": write_csv_string(celah_fields, celah_rows),
        "korelasi-dan-ambang-b05.csv": write_csv_string(korelasi_fields, korelasi_rows),
        "tiga-versi-indeks-b05.csv": write_csv_string(ind3_fields, ind3_rows),
        "dekomposisi-penyebut-b05.csv": write_csv_string(penyebut_fields, penyebut_rows),
        "revisi-lompatan-b05.csv": write_csv_string(revisi_fields, revisi_rows),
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

    q_sha = sha256_bytes(q_ratio_bytes)
    cr_sha = sha256_bytes(cr_nom_bytes)

    case_summary: dict[str, Any] = {}
    for v_name in version_order:
        top_set = {q for q, _ in top10_by_version[v_name]}
        case_summary[v_name] = {
            "overlap_top10_2003": len(locked_top10_set & top_set),
            "spearman_vs_locked": round(
                spearman_corr(variants["terkunci"], variants[v_name]), 4
            ),
            "top10_2003": [q for q, _ in top10_by_version[v_name]],
            "windows": {
                w_label: {
                    "peak_q": case_by_ver[(v_name, w_label)].peak_q,
                    "peak_val": round(case_by_ver[(v_name, w_label)].peak_val, 4),
                    "win_mean": round(case_by_ver[(v_name, w_label)].win_mean, 4),
                    "rec_4_8_12": [
                        format_spell_short(case_by_ver[(v_name, w_label)].spells[b])
                        for b in BASELINES
                    ],
                    "fragile": case_by_ver[(v_name, w_label)].fragile,
                }
                for w_label, _, _, _ in CASE_WINDOWS
            },
        }

    summary: dict[str, Any] = {
        "input_hashes": {
            **core_hashes,
            "QIDPAM770A": q_sha,
            "CRDQIDAPABIS": cr_sha,
        },
        "fetch_meta": fetch_meta,
        "output_hashes": out_hashes,
        "bundle_sha256": bundle_sha,
        "no_lookahead_guard": "PASS",
        "max_hp_linear_residual": max_hp_resid,
        "max_locked_rounding_diff": round(max_round_diff, 6),
        "disagree_sign_count": len(disagree_sign_quarters),
        "disagree_sign_quarters": disagree_sign_quarters,
        "disagree_move_count": len(disagree_move_quarters),
        "corr_summary": corr_summary,
        "thresh_summary": thresh_summary,
        "case_summary": case_summary,
        "conclusions_e4": conclusions_eval,
        "denom_summary": denom_summary,
        "revision_summary": {
            "crdqidapabis_2025q4_trillion_idr": round(c_2025q4_tril, 4),
            "vintage_max_abs_diff": round(max_vintage_diff, 6),
            "vintage_max_diff_quarter": max_vintage_q,
            "non97_jump_quarters_credit_ln": sorted(
                q_all[i] for i in non97_jump_indices_by_series["diff1_ln_kredit_pct"]
            ),
            "non97_jump_quarters_ratio_pp": sorted(
                q_all[i] for i in non97_jump_indices_by_series["diff1_rasio_pp"]
            ),
            "non97_jump_quarters_gdp_ln": sorted(
                q_all[i] for i in non97_jump_indices_by_series["diff1_ln_pdb_tersirat_pct"]
            ),
            "n_rep_affected_credit_3q": len(non97_rep_credit_affected),
            "n_rep_affected_delta20_20q": len(non97_rep_delta20_affected),
            "n_rep_affected_union": len(non97_rep_any_jump_window),
        },
    }
    return csv_contents, summary


def unpack_bundle(paket_hex: str, root_dir: Path) -> tuple[Path, bytes | None, bytes | None]:
    raw = zlib.decompress(bytes.fromhex(paket_hex.strip()))
    bundle: dict[str, str] = json.loads(raw.decode("utf-8"))
    kode_inti = root_dir / "kode-inti"
    kode_inti.mkdir(parents=True, exist_ok=True)
    for name in ("data-inti-1991-2025.csv", "indeks-1.0.csv", "parameter-indeks.json"):
        if name not in bundle:
            raise ValueError(f"Berkas hilang di paket input: {name}")
        (kode_inti / name).write_text(bundle[name], encoding="utf-8")
    q_bytes = bundle["QIDPAM770A.csv"].encode("utf-8") if "QIDPAM770A.csv" in bundle else None
    cr_bytes = bundle["CRDQIDAPABIS.csv"].encode("utf-8") if "CRDQIDAPABIS.csv" in bundle else None
    return kode_inti, q_bytes, cr_bytes


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Hitung B05 (pemisahan konsep tanda kredit dan celah kredit-PDB)."
    )
    parser.add_argument("--akar", type=Path, default=None, help="Folder akar rancangan-riset.")
    parser.add_argument("--keluar-dir", type=Path, default=None, help="Folder keluaran CSV.")
    parser.add_argument(
        "--unduh-fred",
        action="store_true",
        help="Unduh QIDPAM770A dan CRDQIDAPABIS berbatas coed=2025-12-31 dari FRED.",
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
    fetch_meta: dict[str, Any] = {}
    emitted_raw: dict[str, bytes] = {}

    if args.paket_hex:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            kode_inti_dir, q_bytes, cr_bytes = unpack_bundle(args.paket_hex, tmp_path)
            if args.unduh_fred:
                q_bytes, q_ts = fetch_fred_bytes("QIDPAM770A")
                cr_bytes, cr_ts = fetch_fred_bytes("CRDQIDAPABIS")
                emitted_raw["QIDPAM770A.csv"] = q_bytes
                emitted_raw["CRDQIDAPABIS.csv"] = cr_bytes
                fetch_meta = {
                    "mode": "live_fred_colab",
                    "QIDPAM770A": {"url": FRED_URLS["QIDPAM770A"], "accessed_utc": q_ts},
                    "CRDQIDAPABIS": {"url": FRED_URLS["CRDQIDAPABIS"], "accessed_utc": cr_ts},
                }
            else:
                if q_bytes is None or cr_bytes is None:
                    raise ValueError(
                        "Mode --paket-hex tanpa --unduh-fred membutuhkan "
                        "QIDPAM770A.csv dan CRDQIDAPABIS.csv"
                    )
                fetch_meta = {"mode": "bundled_saved_fred"}
            colab_content = Path("/content")
            out_dir = (
                colab_content / "b05_out"
                if colab_content.is_dir()
                else tmp_path / "b05_out"
            )
            csv_contents, summary = run_analysis(
                kode_inti_dir, q_bytes, cr_bytes, fetch_meta, out_dir
            )
    else:
        script_dir = Path(__file__).resolve().parent
        akar_dir = args.akar if args.akar is not None else script_dir.parents[1]
        kode_inti_dir = akar_dir / "kode-inti"
        out_dir = args.keluar_dir if args.keluar_dir is not None else script_dir
        if args.unduh_fred:
            q_bytes, q_ts = fetch_fred_bytes("QIDPAM770A")
            cr_bytes, cr_ts = fetch_fred_bytes("CRDQIDAPABIS")
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / "QIDPAM770A.csv").write_bytes(q_bytes)
            (out_dir / "CRDQIDAPABIS.csv").write_bytes(cr_bytes)
            fetch_meta = {
                "mode": "live_fred_direct",
                "QIDPAM770A": {"url": FRED_URLS["QIDPAM770A"], "accessed_utc": q_ts},
                "CRDQIDAPABIS": {"url": FRED_URLS["CRDQIDAPABIS"], "accessed_utc": cr_ts},
            }
        else:
            q_bytes = (script_dir / "QIDPAM770A.csv").read_bytes()
            cr_bytes = (script_dir / "CRDQIDAPABIS.csv").read_bytes()
            fetch_meta = {"mode": "local_saved_fred"}
        csv_contents, summary = run_analysis(kode_inti_dir, q_bytes, cr_bytes, fetch_meta, out_dir)

    for raw_name, raw_bytes in emitted_raw.items():
        compressed = zlib.compress(raw_bytes, level=9).hex()
        print(f"===MULAI_RAW_HEX:{raw_name}===")
        print(compressed)
        print(f"===AKHIR_RAW_HEX:{raw_name}===")

    for fname in OUT_FILENAMES:
        print(f"===MULAI_CSV:{fname}===")
        print(csv_contents[fname], end="")
        print(f"===AKHIR_CSV:{fname}===")

    print("===MULAI_RINGKASAN===")
    print(json.dumps(summary, sort_keys=True, indent=2))
    print("===AKHIR_RINGKASAN===")

    # Final <= 15 lines land inside run_on_colab.sh log_tail (last 20 lines)
    print(f"INPUT_SHA256_DATA={summary['input_hashes']['data']}")
    print(f"INPUT_SHA256_INDEKS={summary['input_hashes']['indeks']}")
    print(f"INPUT_SHA256_PARAM={summary['input_hashes']['param']}")
    print(f"INPUT_SHA256_QIDPAM770A={summary['input_hashes']['QIDPAM770A']}")
    print(f"INPUT_SHA256_CRDQIDAPABIS={summary['input_hashes']['CRDQIDAPABIS']}")
    print(f"OUT_SHA256_CELAH={summary['output_hashes']['celah-kredit-b05.csv']}")
    print(f"OUT_SHA256_KORELASI={summary['output_hashes']['korelasi-dan-ambang-b05.csv']}")
    print(f"OUT_SHA256_IND3={summary['output_hashes']['tiga-versi-indeks-b05.csv']}")
    print(f"OUT_SHA256_PENYEBUT={summary['output_hashes']['dekomposisi-penyebut-b05.csv']}")
    print(f"OUT_SHA256_REVISI={summary['output_hashes']['revisi-lompatan-b05.csv']}")
    print(f"OUT_SHA256_BUNDLE={summary['bundle_sha256']}")
    print(f"NO_LOOKAHEAD_GUARD={summary['no_lookahead_guard']}")
    print(f"VINTAGE_MAX_DIFF={summary['revision_summary']['vintage_max_abs_diff']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
