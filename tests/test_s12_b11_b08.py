"""Deterministic synthetic-only tests for S1.2a fetch/quarantine + B11/B08 compute."""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import io
import json
import math
import re
import sys
from collections.abc import Sequence
from functools import lru_cache
from itertools import permutations
from pathlib import Path
from types import ModuleType
from typing import Any, cast

REPO_ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = REPO_ROOT / "data" / "processed"
RAW_DIR = REPO_ROOT / "data" / "raw"
VDIR = "data/vintages/v1_2026_12"
GF_PATH = "data/raw/global_factors_1991_2025.csv"
FROZEN_SUMS = (
    "research/paket-riset-archive/5-UNTUK-AGENT-AI/rancangan-riset/kode-inti/"
    "SHA256SUMS-25des2026"
)
QS = tuple(f"{y}Q{q}" for y in range(1991, 2026) for q in range(1, 5))
QI = {q: i for i, q in enumerate(QS)}
FACTORS = ("us_10y_rate", "vix_level", "global_comm_yoy", "partner_gdp_yoy")
IDX = tuple(
    f"{r}__{c}"
    for r in ("level", "gap", "real")
    for c in ("locked", "flipped", "no_credit")
)
DEPS = (*IDX, "infl", "pdb", "kurs", "kredit", "bunga")
SPECS = ("primary", "imf_commodity", "us_growth")
SAMPLES = ("full", "ex_1997_99")
OUT_FILES = (
    "b11_global_variance_share.csv",
    "b11_rolling_40q_variance.csv",
    "b08_vintage_revision_ledger.csv",
    "s12_b11_b08_summary.json",
)
VINT_FRED = (
    "CCUSMA02IDM618N",
    "IDNCPIALLMINMEI",
    "CCRETT01IDM661N",
    "RBIDBIS",
    "CRDQIDAPABIS",
    "IRSTCB01IDM156N",
    "IR3TIB01IDM156N",
    "IDNGDPRQPSMEI",
    "NAEXKP01IDQ661S",
    "NGDPRSAXDCIDQ",
    "QIDN628BIS",
    "TRESEGIDM052N",
    "SPASTT01IDM661N",
    "QIDPAM770A",
)
VINT_WB = (
    "FP.CPI.TOTL.ZG",
    "NY.GDP.MKTP.KD.ZG",
    "FI.RES.TOTL.CD",
    "FB.AST.NPER.ZS",
    "FB.BNK.CAPA.ZS",
)
DROPPED = ("CHNGDPNQDSMEI", "NGDPRXDCCNA", "NAEXKP01JPQ661S")
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"
WB_URL = "https://api.worldbank.org/v2/country/{}/indicator/{}?format=json&per_page=100"
IMF_URL = (
    "https://api.imf.org/external/sdmx/2.1/data/CPI/IDN.CPI._T.IX.M?startPeriod=2024-01"
)


def _load_module(name: str, filename: str) -> ModuleType:
    path = REPO_ROOT / "scripts" / filename
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


FM: Any = _load_module("fetch_s12_inputs", "fetch_s12_inputs.py")
B11: Any = _load_module("run_s12_b11_b08", "run_s12_b11_b08.py")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _months(y0: int, m0: int, y1: int, m1: int) -> list[str]:
    out: list[str] = []
    y, m = y0, m0
    while (y, m) <= (y1, m1):
        out.append(f"{y:04d}-{m:02d}-01")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def _quarters(y0: int, y1: int) -> list[str]:
    return [f"{y:04d}-{m:02d}-01" for y in range(y0, y1 + 1) for m in (1, 4, 7, 10)]


def _fred_raw(sid: str, rows: Sequence[tuple[str, float]]) -> bytes:
    body = "\n".join([f"observation_date,{sid}", *(f"{d},{v!r}" for d, v in rows)])
    return (body + "\n").encode("utf-8")


def _wb_raw(rows: Sequence[tuple[str, float]]) -> bytes:
    payload = [
        {"page": 1, "pages": 1, "per_page": 100, "total": len(rows)},
        [{"date": d, "value": v} for d, v in rows],
    ]
    return json.dumps(payload).encode("utf-8")


def _imf_raw(rows: Sequence[tuple[str, float]]) -> bytes:
    obs = "".join(
        f'<Obs TIME_PERIOD="{d[:4]}-M{d[5:7]}" OBS_VALUE="{v!r}"/>' for d, v in rows
    )
    return f"<Root>{obs}</Root>\n".encode()


@lru_cache(maxsize=1)
def _mock_responses() -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    m89 = _months(1989, 1, 2025, 12)
    m89_04 = _months(1989, 1, 2025, 4)

    out[FRED_URL.format("GS10")] = _fred_raw(
        "GS10", [(d, 5.0 + 1.5 * math.sin(i / 9) + 0.001 * i) for i, d in enumerate(m89)]
    )
    out[FRED_URL.format("DGS10")] = _fred_raw(
        "DGS10", [(d, 4.8 + 1.4 * math.cos(i / 10) + 0.001 * i) for i, d in enumerate(m89)]
    )
    out[FRED_URL.format("VIXCLS")] = _fred_raw(
        "VIXCLS", [(d, 19.0 + 7.0 * math.cos(i / 8) + 0.01 * i) for i, d in enumerate(m89)]
    )
    out[FRED_URL.format("PPIACO")] = _fred_raw(
        "PPIACO", [(d, 100.0 + 0.1 * i + 4.0 * math.sin(i / 7)) for i, d in enumerate(m89)]
    )
    q92 = _quarters(1992, 2025)
    out[FRED_URL.format("PALLFNFINDEXQ")] = _fred_raw(
        "PALLFNFINDEXQ",
        [(d, 105.0 + 0.25 * i + 5.0 * math.sin(i / 6) + 2.0 * math.cos(i / 11))
         for i, d in enumerate(q92)],
    )
    q90 = _quarters(1990, 2025)
    out[FRED_URL.format("GDPC1")] = _fred_raw(
        "GDPC1",
        [(d, 120.0 * math.exp(0.006 * i + 0.02 * math.sin(i / 5)))
         for i, d in enumerate(q90)],
    )
    q94 = _quarters(1994, 2025)
    out[FRED_URL.format("JPNRGDPEXP")] = _fred_raw(
        "JPNRGDPEXP",
        [(d, 500.0 * math.exp(0.002 * i + 0.01 * math.sin(i / 4)))
         for i, d in enumerate(q94)],
    )

    q76 = _quarters(1976, 2025)
    fred_vintage: dict[str, bytes] = {
        "CCUSMA02IDM618N": _fred_raw(
            "CCUSMA02IDM618N",
            [(d, 9000.0 * math.exp(0.003 * i + 0.03 * math.sin(i / 6)))
             for i, d in enumerate(m89)],
        ),
        "IDNCPIALLMINMEI": _fred_raw(
            "IDNCPIALLMINMEI",
            [(d, 100.0 * math.exp(0.001 * i + 0.015 * math.sin(i / 5)))
             for i, d in enumerate(m89_04)],
        ),
        "CCRETT01IDM661N": _fred_raw(
            "CCRETT01IDM661N",
            [(d, 100.0 * math.exp(0.001 * i + 0.02 * math.sin(i / 5)))
             for i, d in enumerate(m89)],
        ),
        "RBIDBIS": _fred_raw(
            "RBIDBIS",
            [(d, 5.0 + 2.0 * math.sin(i / 8) + 0.001 * i) for i, d in enumerate(m89)],
        ),
        "CRDQIDAPABIS": _fred_raw(
            "CRDQIDAPABIS",
            [(d, 5000.0 * math.exp(0.012 * i + 0.04 * math.sin(i / 7)))
             for i, d in enumerate(q76)],
        ),
        "IRSTCB01IDM156N": _fred_raw(
            "IRSTCB01IDM156N",
            [(d, 12.0 - 0.01 * i + 1.5 * math.sin(i / 10))
             for i, d in enumerate(_months(1990, 1, 2023, 12))],
        ),
        "IR3TIB01IDM156N": _fred_raw(
            "IR3TIB01IDM156N",
            [(d, 9.0 - 0.005 * i + 1.2 * math.cos(i / 9))
             for i, d in enumerate(_months(1998, 1, 2025, 12))],
        ),
        "IDNGDPRQPSMEI": _fred_raw(
            "IDNGDPRQPSMEI",
            [(d, 6.0 + 2.0 * math.sin(i / 8) + 0.02 * i) for i, d in enumerate(q76)],
        ),
        "NAEXKP01IDQ661S": _fred_raw(
            "NAEXKP01IDQ661S",
            [(d, 100.0 * math.exp(0.004 * i + 0.02 * math.sin(i / 6)))
             for i, d in enumerate(q76)],
        ),
        "NGDPRSAXDCIDQ": _fred_raw(
            "NGDPRSAXDCIDQ",
            [(d, 1000.0 * math.exp(0.01 * i + 0.02 * math.cos(i / 7)))
             for i, d in enumerate(q76)],
        ),
        "QIDN628BIS": _fred_raw(
            "QIDN628BIS",
            [(d, 40.0 + 10.0 * math.sin(i / 6) + 0.05 * i) for i, d in enumerate(q76)],
        ),
        "TRESEGIDM052N": _fred_raw(
            "TRESEGIDM052N",
            [(d, 20000.0 * math.exp(0.003 * i + 0.02 * math.sin(i / 7)))
             for i, d in enumerate(m89)],
        ),
        "SPASTT01IDM661N": _fred_raw(
            "SPASTT01IDM661N",
            [(d, 100.0 * math.exp(0.002 * i + 0.02 * math.sin(i / 6)))
             for i, d in enumerate(m89)],
        ),
        "QIDPAM770A": _fred_raw(
            "QIDPAM770A",
            [*((d, 30.0 + 0.08 * i + 3.0 * math.sin(i / 9)) for i, d in enumerate(q76)),
             ("2026-01-01", 999.0)],
        ),
    }
    for sid in VINT_FRED:
        out[FRED_URL.format(sid)] = fred_vintage[sid]
    imf_rows = [
        (d, 100.0 * math.exp(0.001 * (436 + i) + 0.015 * math.sin((436 + i) / 5)))
        for i, d in enumerate(_months(2024, 1, 2025, 12))
    ]
    out[IMF_URL] = _imf_raw([*imf_rows, ("2026-01-01", 999.0)])

    for j, wb_id in enumerate(VINT_WB):
        rows = [
            *((f"{y}", 3.0 + 0.04 * i + 0.5 * math.sin(i / 3 + j))
              for i, y in enumerate(range(1991, 2026))),
            ("2026", 99.0),
        ]
        out[WB_URL.format("IDN", wb_id)] = _wb_raw(rows)
    out[WB_URL.format("JPN", "NY.GDP.MKTP.KD.ZG")] = _wb_raw(
        [(str(y), 1.0 + 1.2 * math.sin(i / 3) + 0.02 * i) for i, y in enumerate(range(1991, 2026))]
    )
    out[WB_URL.format("CHN", "NY.GDP.MKTP.KD.ZG")] = _wb_raw(
        [(str(y), 5.0 + 2.0 * math.cos(i / 4) + 0.03 * i) for i, y in enumerate(range(1991, 2026))]
    )
    return out


@lru_cache(maxsize=1)
def _mock_fetch() -> tuple[dict[str, str], tuple[str, ...]]:
    responses = _mock_responses()
    calls: list[str] = []

    def fake_http_get(url: str) -> tuple[int, bytes | None]:
        calls.append(url)
        raw = responses.get(url)
        return (200, raw) if raw is not None else (404, None)

    old_get = FM.http_get
    FM.http_get = fake_http_get
    try:
        raw_files = FM.fetch_quarantine()
    finally:
        FM.http_get = old_get
    assert isinstance(raw_files, dict)
    files = {str(k): str(v) for k, v in raw_files.items()}
    assert len([p for p in files if p.startswith(f"{VDIR}/global_inputs/")]) == 8
    return files, tuple(calls)


def _parse_fred_rows(raw: bytes) -> list[tuple[str, float]]:
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))[1:]
    return [
        (r[0].strip(), float(r[1]))
        for r in rows
        if len(r) >= 2 and r[0].strip() and r[0].strip() < "2026-01-01"
    ]


def _q_of(date: str) -> str:
    return f"{date[:4]}Q{(int(date[5:7]) - 1) // 3 + 1}"


def _qshift(q: str, k: int) -> str:
    n = int(q[:4]) * 4 + int(q[5]) - 1 + k
    return f"{n // 4:04d}Q{n % 4 + 1}"


def _qmean_ind(obs: Sequence[tuple[str, float]]) -> dict[str, float]:
    acc: dict[str, list[float]] = {}
    for d, v in obs:
        acc.setdefault(_q_of(d), []).append(v)
    return {q: math.fsum(vs) / len(vs) for q, vs in sorted(acc.items())}


def _yoy_ind(qd: dict[str, float], lag: int = 4) -> dict[str, float]:
    return {
        q: 100.0 * (math.log(v) - math.log(qd[p]))
        for q, v in qd.items()
        if (p := _qshift(q, -lag)) in qd and v > 0.0 and qd[p] > 0.0
    }


def _annual_log(g: float) -> float:
    return 100.0 * math.log(1.0 + g / 100.0)


def _read_text_csv(text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(text)))


def _fmt_csv(header: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(list(header))
    w.writerows(rows)
    return buf.getvalue()


def _synthetic_core() -> tuple[dict[str, list[float]], str, str]:
    cols = ("infl", "pdb", "kurs", "reer", "kredit", "bunga")
    raw: dict[str, list[str]] = {c: [] for c in cols}
    for i in range(140):
        vals = {
            "infl": 8.0 + 3.0 * math.sin((i + 3) / 7) + 0.02 * i,
            "pdb": 5.0 + 2.0 * math.sin((i + 5) / 8) + 0.01 * i,
            "kurs": 1.5 * math.sin((i + 6) / 7) + 0.25 * math.cos(i / 5),
            "reer": 1.2 * math.cos(i / 9) + 0.3 * math.sin(i / 4),
            "kredit": 18.0 + 7.0 * math.sin(i / 11 + 1) + 0.04 * math.cos(i / 3),
            "bunga": 11.0 + 3.0 * math.cos(i / 8 + 0.5) + 0.02 * i,
        }
        for c in cols:
            raw[c].append(f"{vals[c]:.12g}")
    ind = {c: [float(v) for v in raw[c]] for c in cols}
    core_txt = _fmt_csv(
        ("triwulan", *cols), [[q, *(raw[c][i] for c in cols)] for i, q in enumerate(QS)]
    )
    comp = B11.composites(ind)
    idx_txt = _fmt_csv(
        ("quarter", *IDX),
        [
            [q, *("" if q not in comp[name] else repr(comp[name][q]) for name in IDX)]
            for q in QS
        ],
    )
    return ind, core_txt, idx_txt


@lru_cache(maxsize=1)
def _complete_files() -> dict[str, str]:
    files, _ = _mock_fetch()
    files = dict(files)
    responses = _mock_responses()
    _, core_txt, idx_txt = _synthetic_core()
    files["data/raw/data_core_1991_2025.csv"] = core_txt
    files["data/processed/index_9versions_1991_2025.csv"] = idx_txt

    qid = _parse_fred_rows(responses[FRED_URL.format("QIDPAM770A")])
    crd = _parse_fred_rows(responses[FRED_URL.format("CRDQIDAPABIS")])
    files["data/raw/bis_credit_to_gdp_1976_2025.csv"] = _fmt_csv(
        ("observation_date", "QIDPAM770A"), [(d, repr(v)) for d, v in qid]
    )
    files["data/raw/bis_credit_nominal_1976_2025.csv"] = _fmt_csv(
        ("observation_date", "CRDQIDAPABIS"),
        [(d, repr(v * (1.002 if d == "2025-10-01" else 1.0))) for d, v in crd],
    )

    man = json.loads(files[f"{VDIR}/VINTAGE_MANIFEST.json"])
    fz_lines: list[str] = []
    for sid, ent in sorted(man["series"].items()):
        if sid == "QIDPAM770A":
            continue
        digest = "f" * 64 if sid == "CRDQIDAPABIS" else str(ent["upstream_raw_sha256"])
        fz_lines.append(f"{digest}  {ent['frozen_name']}")
    files[FROZEN_SUMS] = "\n".join(fz_lines) + "\n"
    return files


@lru_cache(maxsize=1)
def _synthetic_run() -> tuple[dict[str, str], dict[str, Any], dict[str, Any]]:
    assert int(B11.N_BOOT) == 500
    assert int(B11.SEED) == 20261226
    assert int(B11.BLOCK) == 4
    assert int(B11.NW_LAGS) == 4
    files = _complete_files()
    old_boot = int(B11.N_BOOT)
    B11.N_BOOT = 25
    try:
        res1 = cast(dict[str, Any], B11.compute(files))
        res2 = cast(dict[str, Any], B11.compute(files))
    finally:
        B11.N_BOOT = old_boot
    return files, res1, res2


def _mat_inv_ind(a: Sequence[Sequence[float]]) -> list[list[float]]:
    n = len(a)
    aug = [
        [*map(float, a[i]), *(1.0 if i == j else 0.0 for j in range(n))]
        for i in range(n)
    ]
    for c in range(n):
        pivot = max(range(c, n), key=lambda r: abs(aug[r][c]))
        aug[c], aug[pivot] = aug[pivot], aug[c]
        pv = aug[c][c]
        aug[c] = [x / pv for x in aug[c]]
        for r in range(n):
            if r != c:
                f = aug[r][c]
                aug[r] = [x - f * y for x, y in zip(aug[r], aug[c], strict=True)]
    return [row[n:] for row in aug]


def _design_ind(y: Sequence[float], xs: Sequence[Sequence[float]]) -> list[list[float]]:
    return [[1.0, *(x[t] for x in xs)] for t in range(len(y))]


def _ols_r2_ind(y: Sequence[float], xs: Sequence[Sequence[float]]) -> float:
    if not xs:
        return 0.0
    n = len(y)
    x = _design_ind(y, xs)
    k = len(x[0])
    xtx = [[math.fsum(x[t][i] * x[t][j] for t in range(n)) for j in range(k)]
           for i in range(k)]
    xty = [math.fsum(x[t][i] * y[t] for t in range(n)) for i in range(k)]
    inv = _mat_inv_ind(xtx)
    beta = [math.fsum(inv[i][j] * xty[j] for j in range(k)) for i in range(k)]
    res = [y[t] - math.fsum(beta[i] * x[t][i] for i in range(k)) for t in range(n)]
    ym = math.fsum(y) / n
    ss_tot = math.fsum((v - ym) ** 2 for v in y)
    return 1.0 - math.fsum(v * v for v in res) / ss_tot


def _hac_ind(
    y: Sequence[float], xs: Sequence[Sequence[float]], lags: int
) -> tuple[list[float], list[float]]:
    n = len(y)
    x = _design_ind(y, xs)
    k = len(x[0])
    xtx = [[math.fsum(x[t][i] * x[t][j] for t in range(n)) for j in range(k)]
           for i in range(k)]
    xty = [math.fsum(x[t][i] * y[t] for t in range(n)) for i in range(k)]
    inv = _mat_inv_ind(xtx)
    beta = [math.fsum(inv[i][j] * xty[j] for j in range(k)) for i in range(k)]
    u = [y[t] - math.fsum(beta[i] * x[t][i] for i in range(k)) for t in range(n)]
    meat = [[0.0] * k for _ in range(k)]
    for i in range(k):
        for j in range(k):
            val = math.fsum(u[t] ** 2 * x[t][i] * x[t][j] for t in range(n))
            for lag in range(1, lags + 1):
                w = 1.0 - lag / (lags + 1.0)
                val += w * math.fsum(
                    u[t] * u[t - lag] * (
                        x[t][i] * x[t - lag][j] + x[t - lag][i] * x[t][j]
                    )
                    for t in range(lag, n)
                )
            meat[i][j] = val
    cov = [[0.0] * k for _ in range(k)]
    for i in range(k):
        for j in range(k):
            cov[i][j] = math.fsum(
                inv[i][a] * meat[a][b] * inv[b][j] for a in range(k) for b in range(k)
            )
    return beta[1:], [math.sqrt(cov[i][i]) for i in range(1, k)]


def _pct_ind(vs: Sequence[float], q: float) -> float:
    s = sorted(vs)
    h = q * (len(s) - 1)
    lo = int(math.floor(h))
    return s[lo] + (h - lo) * (s[min(lo + 1, len(s) - 1)] - s[lo])


def _pearson_ind(a: Sequence[float], b: Sequence[float]) -> float:
    ma, mb = math.fsum(a) / len(a), math.fsum(b) / len(b)
    da, db = [x - ma for x in a], [y - mb for y in b]
    den = math.sqrt(math.fsum(x * x for x in da) * math.fsum(y * y for y in db))
    return math.fsum(x * y for x, y in zip(da, db, strict=True)) / den


def _assert_close(got: float, expected: float, label: str, tol: float = 1e-10) -> None:
    diff = abs(got - expected)
    assert diff <= tol, f"{label}: got={got} expected={expected} diff={diff}"


def test_shapley_hand_case_and_independent_permutations() -> None:
    """Exact 2-factor hand case plus 4-factor permutation-average R2 decomposition."""
    y2 = [1.0, 2.0, 4.0, 5.0]
    x1 = [0.0, 1.0, 0.0, 1.0]
    x2 = [0.0, 0.0, 1.0, 1.0]
    r2_hand, sh_hand = B11.shapley(y2, [x1, x2])
    _assert_close(float(r2_hand), 1.0, "hand r2", 1e-12)
    _assert_close(float(sh_hand[0]), 0.1, "hand shapley x1", 1e-12)
    _assert_close(float(sh_hand[1]), 0.9, "hand shapley x2", 1e-12)

    y = [2.1, 4.0, 3.2, 6.7, 5.5, 8.9, 7.1, 9.8, 11.2, 10.4]
    xs = [
        [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
        [0.4, 0.1, 0.9, 0.3, 0.8, 0.2, 0.95, 0.5, 0.15, 0.7],
        [1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0],
        [0.0, 1.0, 1.0, 0.0, 0.0, 1.0, 1.0, 0.0, 1.0, 0.0],
    ]
    r2, sh = B11.shapley(y, xs)
    assert abs(math.fsum(sh) - float(r2)) < 1e-12
    assert abs(float(r2) - _ols_r2_ind(y, xs)) < 1e-10

    k = len(xs)
    perm = list(permutations(range(k)))
    subset: dict[int, float] = {
        mask: _ols_r2_ind(y, [xs[j] for j in range(k) if mask >> j & 1])
        for mask in range(1 << k)
    }
    expected = [0.0] * k
    for order in perm:
        mask = 0
        prev = 0.0
        for j in order:
            mask |= 1 << j
            expected[j] += (subset[mask] - prev) / len(perm)
            prev = subset[mask]
    for j in range(k):
        _assert_close(float(sh[j]), expected[j], f"permutation shapley {j}")


def test_newey_west_matches_hand_white_and_independent_hac() -> None:
    """Verify lag-0 White SE, lag-4 HAC SE, and OLS betas against independent code."""
    x = [1.0, 2.0, 3.1, 4.0, 5.2, 6.0, 7.1, 8.0, 9.2, 10.0, 11.1, 12.0]
    y = [2.2, 3.8, 6.5, 7.7, 10.4, 11.1, 14.2, 15.8, 17.1, 20.2, 21.0, 24.5]
    old_lags = int(B11.NW_LAGS)
    B11.NW_LAGS = 0
    try:
        beta0, se0 = B11.hac(y, [x])
    finally:
        B11.NW_LAGS = old_lags
    exp_beta0, exp_se0 = _hac_ind(y, [x], 0)
    _assert_close(float(beta0[0]), exp_beta0[0], "White beta", 1e-10)
    _assert_close(float(se0[0]), exp_se0[0], "White SE", 1e-10)

    xs = [
        [float(i) for i in range(1, 15)],
        [math.sin(i / 3) for i in range(14)],
    ]
    y2 = [
        1.5 + 0.7 * xs[0][i] - 2.0 * xs[1][i] + 0.15 * math.cos(i) for i in range(14)
    ]
    beta, se = B11.hac(y2, xs)
    exp_beta, exp_se = _hac_ind(y2, xs, 4)
    for j in range(2):
        _assert_close(float(beta[j]), exp_beta[j], f"HAC beta {j}", 1e-10)
        _assert_close(float(se[j]), exp_se[j], f"HAC SE {j}", 1e-10)


def test_chance_benchmark_matches_independent_circular_shift() -> None:
    """Chance benchmark shifts the 140Q factor ring then applies the sample filter."""
    gf = {
        FACTORS[0]: [4.0 + 1.5 * math.sin(i / 9) + 0.001 * i for i in range(140)],
        FACTORS[1]: [19.0 + 7.0 * math.cos(i / 8) + 0.01 * i for i in range(140)],
        FACTORS[2]: [2.0 + 3.0 * math.sin(i / 6 + 0.4) for i in range(140)],
        FACTORS[3]: [3.0 + 2.0 * math.cos(i / 10 + 0.2) for i in range(140)],
    }
    keep = [q for q in QS if not ("1997Q3" <= q <= "1999Q4")]
    idxs = [QI[q] for q in keep]
    y = [
        1.0 + 0.7 * gf[FACTORS[0]][i] - 0.4 * gf[FACTORS[1]][i]
        + 0.2 * gf[FACTORS[2]][i] + 0.1 * gf[FACTORS[3]][i]
        + 0.5 * math.sin(i / 4)
        for i in idxs
    ]
    ar1, p50, p95 = B11.chance(y, keep, gf)

    rs: list[float] = []
    for s in range(8, 133):
        shifted = [
            [gf[f][(i + s) % 140] for i in idxs]
            for f in FACTORS
        ]
        rs.append(_ols_r2_ind(y, shifted))
    pairs = [
        (y[p], y[p + 1]) for p in range(len(idxs) - 1) if idxs[p + 1] == idxs[p] + 1
    ]
    exp_ar1 = _pearson_ind([a for a, _ in pairs], [b for _, b in pairs])
    _assert_close(float(ar1), exp_ar1, "chance ar1", 1e-10)
    _assert_close(float(p50), _pct_ind(rs, 0.5), "chance p50", 1e-10)
    _assert_close(float(p95), _pct_ind(rs, 0.95), "chance p95", 1e-10)


def test_partner_composite_weights_and_recompute_from_parts() -> None:
    """Recompute fixed-weight partner growth from parts; verify A1 labels and fetch rules."""
    files, calls = _mock_fetch()
    responses = _mock_responses()
    weights: dict[str, float] = dict(FM.WEIGHTS)
    assert set(weights) == {"us", "japan", "china"}
    assert weights == {"us": 0.40, "japan": 0.30, "china": 0.30}
    _assert_close(math.fsum(weights.values()), 1.0, "partner weights sum", 0.0)

    assert len(calls) == len(set(calls)) == len(responses) == 29
    assert set(calls) == set(responses)
    assert all(u in responses for u in calls)
    assert all(not any(s in u for s in DROPPED) for u in calls)
    assert all(FRED_URL.format(s) in calls for s in VINT_FRED)
    assert all(IMF_URL in calls for _ in [0])
    assert all(WB_URL.format("IDN", w) in calls for w in VINT_WB)

    us_q = _qmean_ind(_parse_fred_rows(responses[FRED_URL.format("GDPC1")]))
    us = _yoy_ind(us_q)
    jp_q = _qmean_ind(_parse_fred_rows(responses[FRED_URL.format("JPNRGDPEXP")]))
    jp_fred = _yoy_ind(jp_q)

    def wb_annual(ctry: str) -> dict[str, float]:
        payload: Any = json.loads(
            responses[WB_URL.format(ctry, "NY.GDP.MKTP.KD.ZG")].decode("utf-8-sig")
        )
        vals = {
            str(item["date"]): _annual_log(float(item["value"]))
            for item in payload[1]
            if str(item["date"]) < "2026"
        }
        return {f"{y}Q{k}": vals[y] for y in vals for k in range(1, 5)}

    jp_wb = wb_annual("JPN")
    ch_wb = wb_annual("CHN")
    jp = {q: (jp_fred[q] if q >= "1995Q1" else jp_wb[q]) for q in QS}
    partner = {
        q: weights["us"] * us[q] + weights["japan"] * jp[q] + weights["china"] * ch_wb[q]
        for q in QS
    }

    rows = _read_text_csv(files[GF_PATH])
    assert list(rows[0]) == [
        "quarter", "us_10y_rate", "vix_level", "global_comm_yoy",
        "partner_gdp_yoy", "us_gdp_yoy", "imf_comm_yoy",
    ]
    assert [r["quarter"] for r in rows] == list(QS)
    for r in rows:
        q = r["quarter"]
        _assert_close(float(r["partner_gdp_yoy"]), partner[q], f"partner {q}", 1e-10)
        _assert_close(float(r["us_gdp_yoy"]), us[q], f"us gdp {q}", 1e-10)
        assert (r["imf_comm_yoy"] == "") == (q < "1993Q1")
        if q >= "1993Q1":
            assert math.isfinite(float(r["imf_comm_yoy"]))

    man: dict[str, Any] = json.loads(files[f"{VDIR}/VINTAGE_MANIFEST.json"])
    assert man["cutoff_exclusive"] == "2026-01-01"
    assert man["zero_2026_filter_applied_before_emit"] is True
    assert man["user_agent"] == "macro-data-fetch/1.0"
    assert all(str(e["http_status"]) == "200" for e in man["series"].values())
    assert len(man["series"]) == 20
    assert man["series"]["QIDPAM770A"]["n_ge_2026_discarded"] == 1
    assert man["series"]["IMF_CPI_IDN_M"]["n_ge_2026_discarded"] == 1
    assert all(
        r["observation_date"] < "2026-01-01"
        for sid in man["series"]
        for r in _read_text_csv(files[f"{VDIR}/{sid}.csv"])
    )
    gf_man = man["global_factors"]
    assert set(gf_man) == {
        "us_10y_rate", "vix_level", "global_comm_yoy", "us_gdp_yoy",
        "imf_comm_yoy", "partner_gdp_yoy",
    }
    assert not any(s in json.dumps(man) for s in DROPPED)
    assert gf_man["partner_gdp_yoy"]["label"] == "fixed-weight partner growth composite"
    assert gf_man["partner_gdp_yoy"]["weights"] == weights
    assert _close_or_eq(gf_man["partner_gdp_yoy"]["weights_sum"], 1.0)
    assert gf_man["partner_gdp_yoy"]["weights_constant_all_140_quarters"] is True
    assert gf_man["global_comm_yoy"]["selected"] == "PPIACO"
    assert gf_man["global_comm_yoy"]["label"] == (
        "US producer prices, all commodities (pre-registered proxy)"
    )
    assert gf_man["imf_comm_yoy"]["blank_before_quarter"] == "1993Q1"
    assert gf_man["imf_comm_yoy"]["coverage_start_quarter"] == "1993Q1"
    assert gf_man["imf_comm_yoy"]["coverage_end_quarter"] == "2025Q4"
    disclosure = str(gf_man["partner_gdp_yoy"]["disclosure"])
    assert "not measured trade shares" in disclosure
    assert "up to 3 quarters" in disclosure
    assert "not real-time" in disclosure


def _close_or_eq(val: Any, expected: float) -> bool:
    return abs(float(val) - expected) < 1e-12


def test_fetch_http_user_agent_and_unpack_guard(tmp_path: Path) -> None:
    """HTTP uses generic User-Agent; unpack accepts known paths and rejects bad input."""
    seen: list[Any] = []

    class FakeResp:
        status = 200

        def __enter__(self) -> FakeResp:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self) -> bytes:
            return b"ok"

    def fake_urlopen(req: Any, timeout: float = 0.0) -> FakeResp:
        seen.append(req)
        assert timeout == 20
        return FakeResp()

    old_open = FM.request.urlopen
    FM.request.urlopen = fake_urlopen
    try:
        status, body = FM.http_get("https://example.invalid/probe")
    finally:
        FM.request.urlopen = old_open
    assert status == 200 and body == b"ok"
    ua_headers = [
        v for k, v in seen[0].headers.items() if k.lower() == "user-agent"
    ]
    assert ua_headers == ["macro-data-fetch/1.0"]

    files, _ = _mock_fetch()
    _, res1, _ = _synthetic_run()
    root = tmp_path / "unpacked"
    blocks = [
        f"===BEGIN_FILE:{p}===\n{t}===END_FILE:{p}===\n"
        for p, t in sorted(files.items())
    ]
    blocks += [
        f"===BEGIN_FILE:data/processed/{fn}===\n{txt}===END_FILE:data/processed/{fn}===\n"
        for fn, txt in sorted(cast(dict[str, str], res1["files"]).items())
    ]
    log_path = tmp_path / "fetch-or-compute.log"
    log_path.write_text("noise\n" + "".join(blocks) + "tail\n", encoding="utf-8")
    FM.unpack_log(log_path, root)
    for p, txt in files.items():
        assert (root / p).read_text(encoding="utf-8") == txt
    for fn, txt in cast(dict[str, str], res1["files"]).items():
        assert (root / "data" / "processed" / fn).read_text(encoding="utf-8") == txt

    for bad_path in (
        "data/processed/evil.csv",
        "data/raw/../evil.csv",
        "/tmp/evil.csv",
        f"{VDIR}/evil.csv",
        f"{VDIR}/global_inputs/evil.csv",
    ):
        bad_log = tmp_path / "bad.log"
        bad_log.write_text(
            f"===BEGIN_FILE:{bad_path}===\nx,y\n1,2\n===END_FILE:{bad_path}===\n",
            encoding="utf-8",
        )
        try:
            FM.unpack_log(bad_log, tmp_path / "bad_out")
        except AssertionError as exc:
            assert "Refusing to unpack unexpected path" in str(exc)
        else:
            raise AssertionError(f"Expected unpack rejection for {bad_path}")

    try:
        FM.validate_obs_csv("observation_date,value\n2026-01-01,1.0\n")
    except AssertionError as exc:
        assert "2026" in str(exc) or "Invalid" in str(exc)
    else:
        raise AssertionError("Expected 2026 snapshot row rejection")

    man_txt = files[f"{VDIR}/VINTAGE_MANIFEST.json"]
    FM.validate_manifest(man_txt)
    mutated = man_txt.replace("PPIACO", "CHNGDPNQDSMEI")
    try:
        FM.validate_manifest(mutated)
    except AssertionError as exc:
        assert "Dropped candidate" in str(exc)
    else:
        raise AssertionError("Expected dropped candidate rejection")


def test_synthetic_compute_schema_invariants_and_determinism() -> None:
    """Full synthetic compute twice: row counts, Shapley sums, parity, labels, zero leakage."""
    files, res1, res2 = _synthetic_run()
    out1 = cast(dict[str, str], res1["files"])
    out2 = cast(dict[str, str], res2["files"])
    assert out1 == out2
    assert res1["bundle_sha256"] == res2["bundle_sha256"]
    assert res1["output_hashes"] == res2["output_hashes"]

    b11_rows = _read_text_csv(out1[OUT_FILES[0]])
    roll_rows = _read_text_csv(out1[OUT_FILES[1]])
    ledger_rows = _read_text_csv(out1[OUT_FILES[2]])
    summary: dict[str, Any] = json.loads(out1[OUT_FILES[3]])

    assert list(b11_rows[0]) == list(B11.B11_COLS)
    assert len(b11_rows) == 84
    got_keys = {(r["series"], r["sample"], r["spec"]) for r in b11_rows}
    assert got_keys == {(d, s, sp) for d in DEPS for s in SAMPLES for sp in SPECS}
    assert set(r["spec"] for r in b11_rows) == set(SPECS)
    assert set(r["sample"] for r in b11_rows) == set(SAMPLES)
    for r in b11_rows:
        assert abs(math.fsum(float(r[f"shapley_{f}"]) for f in FACTORS) - float(r["r2"])) < 1e-10
        if r["spec"] == "primary":
            assert r["ar1_dep"] != ""
            assert r["r2_placebo_p50"] != "" and r["r2_placebo_p95"] != ""
            assert r["exceeds_placebo_p95"] in ("yes", "no")
        else:
            assert all(
                r[c] == "" for c in (
                    "ar1_dep", "r2_placebo_p50", "r2_placebo_p95", "exceeds_placebo_p95"
                )
            )
        assert r["crisis_driven_flag"] in ("yes", "no")
    assert sum(r["spec"] == "primary" for r in b11_rows) == 28
    assert sum(r["ar1_dep"] != "" for r in b11_rows) == 28
    bmap = {(r["series"], r["sample"], r["spec"]): r for r in b11_rows}
    for d in DEPS:
        for sp in SPECS:
            drop = float(bmap[(d, "full", sp)]["r2"]) - float(
                bmap[(d, "ex_1997_99", sp)]["r2"]
            )
            _assert_close(
                float(bmap[(d, "full", sp)]["r2_drop_ex_1997_99"]), drop, "drop full"
            )
            _assert_close(
                float(bmap[(d, "ex_1997_99", sp)]["r2_drop_ex_1997_99"]), drop, "drop ex"
            )

    assert list(roll_rows[0]) == list(B11.ROLL_COLS)
    assert len(roll_rows) == 888
    assert set(r["series"] for r in roll_rows) == set(IDX)
    for r in roll_rows:
        assert r["n_obs"] == "40"
        assert "1991Q1" <= r["start_quarter"] <= r["end_quarter"] <= "2025Q4"
        assert abs(
            math.fsum(float(r[f"shapley_{f}"]) for f in FACTORS) - float(r["r2"])
        ) < 1e-10

    assert list(ledger_rows[0]) == list(B11.LEDGER_COLS)
    assert len(ledger_rows) == 26
    assert sum(r["kind"] == "raw_vintage" for r in ledger_rows) == 20
    assert sum(r["kind"] == "reconstructed_indicator" for r in ledger_rows) == 6
    by_sid = {r["series_id"]: r for r in ledger_rows}
    assert by_sid["QIDPAM770A"]["sha_changed"] == "na"
    assert by_sid["QIDPAM770A"]["n_overlap_obs"] == "200"
    assert by_sid["CRDQIDAPABIS"]["sha_changed"] == "yes"
    assert by_sid["CRDQIDAPABIS"]["drift_gt_5pct"] in ("yes", "no")
    assert all(r["zero_2026_verified"] in ("yes", "na") for r in ledger_rows)
    assert all(r["sha_changed"] == "na" for r in ledger_rows
               if r["kind"] == "reconstructed_indicator")

    for fn in OUT_FILES[:3]:
        header = next(csv.reader(io.StringIO(out1[fn])))
        _assert_no_pvalue_columns(header, fn)
    _assert_no_pvalue_keys(summary, OUT_FILES[3])
    try:
        _assert_no_pvalue_columns(["hac_p_us_10y_rate"], "neg")
    except AssertionError:
        pass
    else:
        raise AssertionError("Expected p-value guard to reject hac_p_us_10y_rate")
    assert not re.search(r"(?<![0-9])2026(?:Q[1-4]|-)", out1[OUT_FILES[0]])
    assert not re.search(r"(?<![0-9])2026(?:Q[1-4]|-)", out1[OUT_FILES[1]])
    assert not re.search(r"(?<![0-9])2026(?:Q[1-4]|-)", out1[OUT_FILES[2]])

    assert summary["zero_2026_rows"] is True
    assert summary["seed"] == 20261226
    assert summary["bootstrap"] == {"B": 25, "block_len": 4}
    assert summary["newey_west_maxlags"] == 4
    assert summary["rolling_window_q"] == 40
    assert summary["shapley_residual_lt_1e-10"] is True
    assert float(summary["shapley_max_residual"]) < 1e-10
    assert float(summary["composite_rebuild_max_diff"]) <= 1e-6
    assert summary["rolling_no_lookahead_guard"] == "PASS"
    assert summary["b08_vintage_rebuilt"] is True
    assert summary["zero_2026_verified"] is True
    assert "QIDPAM770A" in summary["b08_sha_changed_na_raw_series"]
    assert summary["b08_sha_changed_na_raw_series"] == ["QIDPAM770A"]

    assert set(summary["input_hashes"]) == set(files)
    for p, digest in summary["input_hashes"].items():
        assert _sha(files[p].encode()) == digest
    assert set(summary["output_hashes"]) == set(OUT_FILES[:3])
    for fn, digest in summary["output_hashes"].items():
        assert _sha(out1[fn].encode()) == digest
    assert set(res1["output_hashes"]) == set(OUT_FILES)
    for fn, digest in res1["output_hashes"].items():
        assert _sha(out1[fn].encode()) == digest
    payload = b"".join(out1[fn].encode() for fn in OUT_FILES)
    assert _sha(payload) == str(res1["bundle_sha256"])

    heads = summary["b11_headline"]
    assert set(heads) == set(DEPS)
    for d in DEPS:
        h = heads[d]
        assert isinstance(h["above_chance_full"], bool)
        assert set(h["crisis_driven"]) == set(SPECS)
        assert h["crisis_driven_robust"] is (
            len(set(bool(v) for v in h["crisis_driven"].values())) == 1
        )
        assert set(h["r2_by_spec"]) == set(SPECS)
        for sp in SPECS:
            row_full = next(r for r in b11_rows
                            if r["series"] == d and r["spec"] == sp and r["sample"] == "full")
            row_ex = next(r for r in b11_rows
                          if r["series"] == d and r["spec"] == sp and r["sample"] == "ex_1997_99")
            _assert_close(
                float(h["r2_by_spec"][sp]["r2_full"]), float(row_full["r2"]), "head r2 full"
            )
            _assert_close(
                float(h["r2_by_spec"][sp]["r2_ex_1997_99"]), float(row_ex["r2"]), "head r2 ex"
            )
            assert bool(h["crisis_driven"][sp]) == (
                float(row_full["r2"]) - float(row_ex["r2"]) > 0.20
            )
        if d in IDX:
            rr = [r for r in roll_rows if r["series"] == d]
            rh = h["rolling_40q"]
            assert int(rh["n_windows"]) == len(rr)
            _assert_close(
                float(rh["mean_r2"]),
                math.fsum(float(r["r2"]) for r in rr) / len(rr),
                "rolling mean",
            )
            assert rh["min_r2_end_quarter"] == min(rr, key=lambda r: float(r["r2"]))["end_quarter"]
            assert rh["max_end_quarter"] == max(rr, key=lambda r: float(r["r2"]))["end_quarter"]
            _assert_close(float(rh["last_r2"]), float(rr[-1]["r2"]), "rolling last")

    disc = summary["disclosures"]
    joined = " ".join(str(v) for v in disc.values())
    assert "fixed-weight partner growth composite" in joined
    assert "not measured trade shares" in joined
    assert "up to 3 quarters" in joined
    assert "not real-time" in joined
    assert "US producer prices, all commodities (pre-registered proxy)" in joined
    assert "biased upward" in joined
    assert "not a p-value" in joined
    assert "not proof of a historical revision" in joined
    assert summary["spec_factor_sources"]["primary"]["global_comm_yoy"] == "PPIACO"
    assert summary["spec_factor_sources"]["imf_commodity"]["global_comm_yoy"] == (
        "PALLFNFINDEXQ YoY"
    )
    assert summary["spec_factor_sources"]["us_growth"]["partner_gdp_yoy"] == (
        "US GDPC1 YoY"
    )
    assert "identical across all three spec values" in summary["crisis_driven_robust_definition"]
    assert set(summary["b08_invariance"]) == {
        "K2", "K3a", "K3b", "K05", "K07",
    }
    for v in summary["b08_invariance"].values():
        assert v["verdict"] in ("invariant", "changes", "blocked")


def _assert_no_pvalue_columns(columns: Sequence[str], label: str) -> None:
    for col in columns:
        low = col.lower()
        assert not (
            low in {"p", "pval", "p_value", "pvalue", "hac_p"}
            or low.startswith("hac_p")
            or low.endswith("_p")
            or "_p_" in low
            or "p_value" in low
            or "pvalue" in low
            or "pval" in low
        ), f"p-value-like column {col} in {label}"


def _assert_no_pvalue_keys(obj: Any, label: str, path: tuple[str, ...] = ()) -> None:
    if isinstance(obj, dict):
        for k, val in obj.items():
            key = str(k)
            child = (*path, key)
            if child == ("disclosures", "chance_benchmark_not_pvalue"):
                assert isinstance(val, str) and "not a p-value" in val
                continue
            _assert_no_pvalue_columns([key], f"{label}:{'.'.join(child)}")
            _assert_no_pvalue_keys(val, label, child)
    elif isinstance(obj, list):
        for item in obj:
            _assert_no_pvalue_keys(item, label, path)


def test_rolling_window_has_no_lookahead_under_plus_minus_9e6() -> None:
    """Mutating every future dep/factor value (+9e6 and -9e6) leaves windows unchanged."""
    dep = {q: 1.5 + 0.8 * math.sin(i / 5) + 0.02 * i for i, q in enumerate(QS)}
    gf = {
        FACTORS[0]: [4.0 + 1.5 * math.sin(i / 9) + 0.001 * i for i in range(140)],
        FACTORS[1]: [19.0 + 7.0 * math.cos(i / 8) + 0.01 * i for i in range(140)],
        FACTORS[2]: [2.0 + 3.0 * math.sin(i / 6 + 0.4) for i in range(140)],
        FACTORS[3]: [3.0 + 2.0 * math.cos(i / 10 + 0.2) for i in range(140)],
    }
    rows = cast(list[dict[str, str]], B11.roll(dep, gf, "synthetic_dep"))
    assert len(rows) == 101
    for ref in rows[:-1]:
        t = QI[ref["end_quarter"]]
        assert t >= 39
        for fv in (9e6, -9e6):
            dep_mut = dict(dep)
            for q in QS[t + 1:]:
                dep_mut[q] = fv
            gf_mut = {
                f: [*v[: t + 1], *([fv] * (len(v) - t - 1))]
                for f, v in gf.items()
            }
            got = B11.window(dep_mut, gf_mut, "synthetic_dep", t)
            assert got == ref, f"lookahead leak at t={t} fv={fv}"
    assert B11.lookahead_ok(dep, gf, rows) is True


def test_saved_outputs_hash_parity_zero_2026_and_no_pvalue() -> None:
    """When S1.2a artifacts exist, verify saved hashes, schema, labels, and zero 2026 rows."""
    out_paths = [PROC_DIR / fn for fn in OUT_FILES]
    present = [p.is_file() for p in out_paths]
    if not any(present):
        return
    assert all(present), f"Partial S1.2a processed outputs present: {present}"
    assert (RAW_DIR / "global_factors_1991_2025.csv").is_file()

    saved = {fn: (PROC_DIR / fn).read_bytes() for fn in OUT_FILES}
    summary: dict[str, Any] = json.loads(saved[OUT_FILES[3]].decode("utf-8"))
    assert set(summary["output_hashes"]) == set(OUT_FILES[:3])
    for fn in OUT_FILES[:3]:
        assert _sha(saved[fn]) == summary["output_hashes"][fn]
    actual_bundle = _sha(b"".join(saved[fn] for fn in OUT_FILES))
    assert len(actual_bundle) == 64

    for p, digest in summary["input_hashes"].items():
        path = REPO_ROOT / p
        assert path.is_file(), f"Missing hashed input referenced by summary: {p}"
        assert _sha(path.read_bytes()) == digest, f"Input hash mismatch: {p}"

    b11_rows = _read_text_csv(saved[OUT_FILES[0]].decode("utf-8"))
    roll_rows = _read_text_csv(saved[OUT_FILES[1]].decode("utf-8"))
    ledger_rows = _read_text_csv(saved[OUT_FILES[2]].decode("utf-8"))
    assert list(b11_rows[0]) == list(B11.B11_COLS)
    assert len(b11_rows) == 84
    assert list(roll_rows[0]) == list(B11.ROLL_COLS)
    assert set(r["series"] for r in roll_rows) == set(IDX)
    assert list(ledger_rows[0]) == list(B11.LEDGER_COLS)
    assert len(ledger_rows) == 26
    by_sid = {r["series_id"]: r for r in ledger_rows}
    assert by_sid["QIDPAM770A"]["sha_changed"] == "na"

    for r in b11_rows:
        assert abs(math.fsum(float(r[f"shapley_{f}"]) for f in FACTORS) - float(r["r2"])) < 1e-10
        if r["spec"] != "primary":
            assert r["ar1_dep"] == "" and r["r2_placebo_p95"] == ""
        else:
            assert r["ar1_dep"] != "" and r["r2_placebo_p95"] != ""
            assert r["exceeds_placebo_p95"] in ("yes", "no")
    for r in roll_rows:
        assert abs(math.fsum(float(r[f"shapley_{f}"]) for f in FACTORS) - float(r["r2"])) < 1e-10
        assert "1991Q1" <= r["start_quarter"] <= r["end_quarter"] <= "2025Q4"
    for fn in OUT_FILES[:3]:
        header = next(csv.reader(io.StringIO(saved[fn].decode("utf-8"))))
        _assert_no_pvalue_columns(header, fn)
        assert not re.search(
            r"(?<![0-9])2026(?:Q[1-4]|-[0-9]{2})", saved[fn].decode("utf-8")
        ), f"2026 token in {fn}"
    _assert_no_pvalue_keys(summary, OUT_FILES[3])

    for csv_path in sorted(PROC_DIR.glob("*.csv")):
        txt = csv_path.read_text(encoding="utf-8")
        assert not re.search(
            r"(?<![0-9])2026(?:Q[1-4]|-[0-9]{2})", txt
        ), f"2026 date token in {csv_path.name}"

    gf_rows = _read_text_csv((RAW_DIR / "global_factors_1991_2025.csv").read_text(encoding="utf-8"))
    assert len(gf_rows) == 140
    assert [r["quarter"] for r in gf_rows] == list(QS)
    assert all(r["quarter"] < "2026" for r in gf_rows)
    assert all((r["imf_comm_yoy"] == "") == (r["quarter"] < "1993Q1") for r in gf_rows)

    gin_dir = REPO_ROOT / VDIR / "global_inputs"
    weights = {"us": 0.40, "japan": 0.30, "china": 0.30}
    assert abs(math.fsum(weights.values()) - 1.0) < 1e-12
    us_q = _qmean_ind(_parse_fred_rows((gin_dir / "GDPC1.csv").read_bytes()))
    us_yoy = _yoy_ind(us_q)
    jp_q = _qmean_ind(_parse_fred_rows((gin_dir / "JPNRGDPEXP.csv").read_bytes()))
    jp_fred = _yoy_ind(jp_q)

    def _wb_saved_q(fname: str) -> dict[str, float]:
        obs = _parse_fred_rows((gin_dir / fname).read_bytes())
        return {
            f"{d[:4]}Q{k}": _annual_log(v)
            for d, v in obs
            for k in range(1, 5)
        }

    jp_wb = _wb_saved_q("wb_NY.GDP.MKTP.KD.ZG_JPN.csv")
    ch_wb = _wb_saved_q("wb_NY.GDP.MKTP.KD.ZG_CHN.csv")
    for r in gf_rows:
        q = r["quarter"]
        jp_val = jp_fred[q] if q >= "1995Q1" else jp_wb[q]
        exp_partner = (
            weights["us"] * us_yoy[q]
            + weights["japan"] * jp_val
            + weights["china"] * ch_wb[q]
        )
        _assert_close(float(r["us_gdp_yoy"]), us_yoy[q], f"saved us_gdp_yoy {q}", 1e-10)
        _assert_close(
            float(r["partner_gdp_yoy"]), exp_partner, f"saved partner_gdp_yoy {q}", 1e-10
        )

    vintage_csvs = sorted((REPO_ROOT / VDIR).rglob("*.csv"))
    assert len(vintage_csvs) == 28
    for vcsv in vintage_csvs:
        vrows = _read_text_csv(vcsv.read_text(encoding="utf-8"))
        assert vrows, f"Empty vintage CSV: {vcsv.relative_to(REPO_ROOT)}"
        assert all(row["observation_date"] < "2026-01-01" for row in vrows), (
            f"2026+ observation_date in {vcsv.relative_to(REPO_ROOT)}"
        )

    assert summary["zero_2026_rows"] is True
    assert summary["pre_registration_amendment"] == "A1"
    assert summary["seed"] == 20261226
    assert summary["bootstrap"] == {"B": 500, "block_len": 4}
    assert summary["newey_west_maxlags"] == 4
    assert summary["rolling_window_q"] == 40
    assert summary["shapley_residual_lt_1e-10"] is True
    assert float(summary["shapley_max_residual"]) < 1e-10
    assert summary["rolling_no_lookahead_guard"] == "PASS"
    assert summary["b08_vintage_rebuilt"] is True
    assert summary["zero_2026_verified"] is True
    assert "QIDPAM770A" in summary["b08_sha_changed_na_raw_series"]
    if "CRDQIDAPABIS" in summary["b08_sha_changed_na_raw_series"]:
        assert "sha_changed" in by_sid["CRDQIDAPABIS"]
    assert set(summary["b11_headline"]) == set(DEPS)
    for d, h in summary["b11_headline"].items():
        assert isinstance(h["above_chance_full"], bool)
        assert set(h["crisis_driven"]) == set(SPECS)
        assert h["crisis_driven_robust"] is (
            len(set(bool(v) for v in h["crisis_driven"].values())) == 1
        )
        if d in IDX:
            assert int(h["rolling_40q"]["n_windows"]) == sum(
                r["series"] == d for r in roll_rows
            )
    disc = " ".join(str(v) for v in summary["disclosures"].values())
    assert "fixed-weight partner growth composite" in disc
    assert "not measured trade shares" in disc
    assert "up to 3 quarters" in disc
    assert "not real-time" in disc
    assert "US producer prices, all commodities (pre-registered proxy)" in disc
    assert "biased upward" in disc
    assert "not a p-value" in disc
    assert "not proof of a historical revision" in disc
    assert "identical across all three spec values" in summary[
        "crisis_driven_robust_definition"
    ]
    assert set(summary["b08_invariance"]) == {"K2", "K3a", "K3b", "K05", "K07"}
