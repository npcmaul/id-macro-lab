"""S1.1 free market and macro data fetcher with strict <= 2025-12-31 quarantine.

Network fetching runs ONLY on Google Colab CPU via:
    bash scripts/run_on_colab.sh scripts/fetch_market_macro.py --fetch-quarantine

All observations are strictly truncated to date <= 2025-12-31 in memory before
emitting base64 blocks; local extraction uses --unpack-log with strict path checks.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import math
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

USER_AGENT = "macro-data-fetch/1.0"
CUTOFF_DATE = "2025-12-31"
TIMEOUT_SECONDS = 30
MANIFEST_REL = "data/MANIFEST.json"
META_REL = "data/raw/s11_fetch_meta.json"
SHA256_RE = re.compile(r"OUT_SHA256_([A-Z0-9_]+)=([0-9a-f]{64})")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

ECB_USDIDR_SERIES = "EXR/D.IDR+USD.EUR.SP00.A"
ECB_USDIDR_URL = (
    f"https://data-api.ecb.europa.eu/service/data/{ECB_USDIDR_SERIES}"
    "?format=csvdata&startPeriod=1999-01-04&endPeriod=2025-12-31"
)
ECB_SOURCES: tuple[tuple[str, str, str], ...] = (
    ("usdidr_d", ECB_USDIDR_URL, "data/raw/usdidr_d.csv"),
)
YAHOO_SOURCES: tuple[tuple[str, str, str], ...] = (
    ("ihsg_d", "^JKSE", "data/raw/ihsg_d.csv"),
    ("eido_d", "EIDO", "data/raw/eido_d.csv"),
)
FRED_SOURCES: tuple[tuple[str, str, str], ...] = (
    ("us10y_d", "DGS10", "data/raw/us10y_d.csv"),
    ("vix_d", "VIXCLS", "data/raw/vix_d.csv"),
    ("id10y_m", "INDIRLTLT01STM", "data/raw/id10y_m.csv"),
    ("id_reserves_m", "TRESEGIDM052N", "data/raw/id_reserves_m.csv"),
    ("id_cpi_m", "IDNCPIALLMINMEI", "data/raw/id_cpi_m.csv"),
)
ALLOWED_RAW_RELS = frozenset(
    {
        MANIFEST_REL,
        META_REL,
        *(rel for _, _, rel in ECB_SOURCES),
        *(rel for _, _, rel in YAHOO_SOURCES),
        *(rel for _, _, rel in FRED_SOURCES),
    }
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _http_get_bytes(url: str) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
            return int(resp.status), resp.read()
    except urllib.error.HTTPError as exc:
        if exc.code == 503:
            print(f"CIRCUIT_BREAKER: HTTP 503 on {url}", file=sys.stderr, flush=True)
        return int(exc.code), b""


def _yahoo_url(ticker: str) -> str:
    encoded = ticker.replace("^", "%5E").replace("=", "%3D")
    return (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}"
        "?period1=631152000&period2=1767312000&interval=1d&events=history"
    )


def _fred_url(series_id: str) -> str:
    return f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"


def parse_ecb_usdidr_csv(
    raw_csv: bytes, cutoff: str = CUTOFF_DATE
) -> tuple[list[tuple[str, float]], int]:
    """Parse ECB EXR daily CSV and compute USD/IDR = (EUR/IDR) / (EUR/USD)."""
    text = raw_csv.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    eur_idr: dict[str, float] = {}
    eur_usd: dict[str, float] = {}
    dropped_dates: set[str] = set()
    for row in reader:
        dstr = (row.get("TIME_PERIOD") or "").strip()
        ccy = (row.get("CURRENCY") or "").strip()
        vstr = (row.get("OBS_VALUE") or "").strip()
        if ccy not in ("IDR", "USD") or not ISO_DATE_RE.match(dstr) or not vstr:
            continue
        if dstr > cutoff:
            dropped_dates.add(dstr)
            continue
        try:
            fval = float(vstr)
        except ValueError:
            continue
        if not math.isfinite(fval) or fval <= 0.0:
            continue
        if ccy == "IDR":
            eur_idr[dstr] = fval
        else:
            eur_usd[dstr] = fval
    rows: list[tuple[str, float]] = []
    for dstr in sorted(eur_idr.keys() & eur_usd.keys()):
        cross = eur_idr[dstr] / eur_usd[dstr]
        if math.isfinite(cross) and cross > 0.0:
            rows.append((dstr, cross))
    return rows, len(dropped_dates)


def parse_yahoo_chart(
    raw_json: bytes, cutoff: str = CUTOFF_DATE
) -> tuple[list[tuple[str, float]], int, str]:
    """Parse Yahoo daily chart JSON in exchangeTimezoneName and truncate <= cutoff."""
    doc: Any = json.loads(raw_json.decode("utf-8"))
    result = doc["chart"]["result"][0]
    tz_name = str(result["meta"]["exchangeTimezoneName"]).strip()
    if not tz_name:
        raise ValueError("Missing exchangeTimezoneName in Yahoo chart meta")
    tz = ZoneInfo(tz_name)
    timestamps: list[Any] = result["timestamp"]
    closes: list[Any] = result["indicators"]["quote"][0]["close"]
    by_date: dict[str, float] = {}
    dropped = 0
    for ts, close_val in zip(timestamps, closes, strict=True):
        if ts is None or close_val is None:
            continue
        fval = float(close_val)
        if not math.isfinite(fval) or fval <= 0.0:
            continue
        dstr = datetime.fromtimestamp(int(ts), tz=tz).strftime("%Y-%m-%d")
        if dstr > cutoff:
            dropped += 1
            continue
        by_date[dstr] = fval
    rows = sorted(by_date.items())
    return rows, dropped, tz_name


def parse_fred_csv(
    raw_csv: bytes, cutoff: str = CUTOFF_DATE
) -> tuple[list[tuple[str, float]], int]:
    """Parse FRED CSV (DATE or observation_date) and truncate strictly to date <= cutoff."""
    text = raw_csv.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text))
    next(reader, None)
    by_date: dict[str, float] = {}
    dropped = 0
    for row in reader:
        if len(row) < 2:
            continue
        dstr = row[0].strip()
        vstr = row[1].strip()
        if not ISO_DATE_RE.match(dstr) or not vstr or vstr == ".":
            continue
        if dstr > cutoff:
            dropped += 1
            continue
        fval = float(vstr)
        if math.isfinite(fval):
            by_date[dstr] = fval
    rows = sorted(by_date.items())
    return rows, dropped


def _rows_to_csv(rows: list[tuple[str, float]], col_name: str) -> bytes:
    buf = io.StringIO()
    buf.write(f"date,{col_name}\n")
    for dstr, val in rows:
        buf.write(f"{dstr},{val:.8f}\n")
    return buf.getvalue().encode("utf-8")


def _emit_b64_block(rel_path: str, key: str, data: bytes) -> str:
    digest = _sha256(data)
    b64 = base64.b64encode(data).decode("ascii")
    print(f"===BEGIN_FILE:{rel_path}===", flush=True)
    for pos in range(0, len(b64), 100):
        print(b64[pos : pos + 100], flush=((pos // 100) + 1) % 120 == 0)
    print(f"===END_FILE:{rel_path}===", flush=True)
    print(f"OUT_SHA256_{key.upper()}={digest}", flush=True)
    return digest


def _fetch_all_quarantine() -> int:
    files_out: dict[str, tuple[str, bytes]] = {}
    manifest_entries: dict[str, dict[str, Any]] = {}
    meta_sources: dict[str, dict[str, Any]] = {}

    for key, url, rel in ECB_SOURCES:
        status, body = _http_get_bytes(url)
        if status == 503:
            return 2
        if status != 200 or not body:
            meta_sources[key] = {"source": "ecb", "series_id": ECB_USDIDR_SERIES,
                                 "status": "BLOCKED", "http_status": status, "url": url}
            print(f"FETCH {key}: BLOCKED HTTP {status}", flush=True)
            continue
        rows, dropped = parse_ecb_usdidr_csv(body, CUTOFF_DATE)
        csv_bytes = _rows_to_csv(rows, "close")
        digest = _sha256(csv_bytes)
        min_d, max_d = rows[0][0], rows[-1][0]
        assert max_d <= CUTOFF_DATE
        files_out[rel] = (key, csv_bytes)
        manifest_entries[rel] = {
            "key": key, "source": "ecb", "series_id": ECB_USDIDR_SERIES,
            "formula": "(EUR/IDR) / (EUR/USD)", "sha256": digest,
            "bytes": len(csv_bytes), "rows": len(rows), "min_date": min_d,
            "max_date": max_d, "rows_dropped_post_2025": dropped,
            "max_date_le_2025": max_d <= CUTOFF_DATE,
        }
        meta_sources[key] = {**manifest_entries[rel], "status": "OK", "http_status": status,
                             "url": url, "raw_payload_sha256": _sha256(body)}
        print(
            f"FETCH {key}: OK rows={len(rows)} span={min_d}..{max_d} dropped={dropped}",
            flush=True,
        )

    for key, ticker, rel in YAHOO_SOURCES:
        url = _yahoo_url(ticker)
        status, body = _http_get_bytes(url)
        if status == 503:
            return 2
        if status != 200 or not body:
            meta_sources[key] = {"source": "yahoo", "ticker": ticker, "status": "BLOCKED",
                                 "http_status": status, "url": url}
            print(f"FETCH {key}: BLOCKED HTTP {status}", flush=True)
            continue
        rows, dropped, tz_name = parse_yahoo_chart(body, CUTOFF_DATE)
        csv_bytes = _rows_to_csv(rows, "close")
        digest = _sha256(csv_bytes)
        min_d, max_d = rows[0][0], rows[-1][0]
        assert max_d <= CUTOFF_DATE
        files_out[rel] = (key, csv_bytes)
        manifest_entries[rel] = {
            "key": key, "source": "yahoo", "ticker": ticker,
            "exchange_timezone": tz_name, "sha256": digest,
            "bytes": len(csv_bytes), "rows": len(rows), "min_date": min_d,
            "max_date": max_d, "rows_dropped_post_2025": dropped,
            "max_date_le_2025": max_d <= CUTOFF_DATE,
        }
        meta_sources[key] = {**manifest_entries[rel], "status": "OK", "http_status": status,
                             "url": url, "raw_payload_sha256": _sha256(body)}
        print(
            f"FETCH {key}: OK tz={tz_name} rows={len(rows)} "
            f"span={min_d}..{max_d} dropped={dropped}",
            flush=True,
        )

    for key, series_id, rel in FRED_SOURCES:
        url = _fred_url(series_id)
        status, body = _http_get_bytes(url)
        if status == 503:
            return 2
        if status != 200 or not body:
            meta_sources[key] = {"source": "fred", "series_id": series_id, "status": "BLOCKED",
                                 "http_status": status, "url": url}
            print(f"FETCH {key}: BLOCKED HTTP {status}", flush=True)
            continue
        rows, dropped = parse_fred_csv(body, CUTOFF_DATE)
        csv_bytes = _rows_to_csv(rows, "value")
        digest = _sha256(csv_bytes)
        min_d, max_d = rows[0][0], rows[-1][0]
        assert max_d <= CUTOFF_DATE
        files_out[rel] = (key, csv_bytes)
        manifest_entries[rel] = {
            "key": key, "source": "fred", "series_id": series_id, "sha256": digest,
            "bytes": len(csv_bytes), "rows": len(rows), "min_date": min_d,
            "max_date": max_d, "rows_dropped_post_2025": dropped,
            "max_date_le_2025": max_d <= CUTOFF_DATE,
        }
        meta_sources[key] = {**manifest_entries[rel], "status": "OK", "http_status": status,
                             "url": url, "raw_payload_sha256": _sha256(body)}
        print(
            f"FETCH {key}: OK rows={len(rows)} span={min_d}..{max_d} dropped={dropped}",
            flush=True,
        )

    meta_doc = {
        "schema_version": 1,
        "cutoff_inclusive": CUTOFF_DATE,
        "user_agent": USER_AGENT,
        "max_date_le_2025": all(e["max_date_le_2025"] for e in manifest_entries.values()),
        "zero_2026_rows": all(e["max_date"] <= CUTOFF_DATE for e in manifest_entries.values()),
        "sources": meta_sources,
    }
    meta_bytes = (json.dumps(meta_doc, indent=2, sort_keys=True) + "\n").encode("utf-8")
    files_out[META_REL] = ("S11_FETCH_META", meta_bytes)

    manifest_doc = {
        "schema_version": 1,
        "cutoff_inclusive": CUTOFF_DATE,
        "max_date_le_2025": meta_doc["max_date_le_2025"],
        "zero_2026_rows": meta_doc["zero_2026_rows"],
        "files": {**manifest_entries, META_REL: {
            "key": "s11_fetch_meta", "source": "metadata", "sha256": _sha256(meta_bytes),
            "bytes": len(meta_bytes), "max_date_le_2025": True,
        }},
    }
    manifest_bytes = (json.dumps(manifest_doc, indent=2, sort_keys=True) + "\n").encode("utf-8")
    files_out[MANIFEST_REL] = ("MANIFEST", manifest_bytes)

    for rel in sorted(files_out):
        key, data = files_out[rel]
        _emit_b64_block(rel, key, data)
    print(f"FETCH_OK_COUNT={len(manifest_entries)}/8", flush=True)
    return 0


def unpack_log(log_path: Path, root: Path) -> dict[str, str]:
    """Unpack quarantined raw files from a Colab log with path & SHA-256 checks."""
    text = log_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    pairs: list[tuple[str, str]] = re.findall(
        r"===BEGIN_FILE:(\S+)===\n(.*?)===END_FILE:\1===",
        text,
        re.S,
    )
    if not pairs:
        raise ValueError("No BEGIN_FILE blocks found in log")
    expected_shas: dict[str, str] = {k: v for k, v in SHA256_RE.findall(text)}
    rel_to_key = {
        rel: key.upper() for key, _, rel in (*ECB_SOURCES, *YAHOO_SOURCES, *FRED_SOURCES)
    }
    rel_to_key[META_REL] = "S11_FETCH_META"
    rel_to_key[MANIFEST_REL] = "MANIFEST"

    seen: set[str] = set()
    written: dict[str, str] = {}
    for rel, body in pairs:
        if (
            rel in seen
            or rel not in ALLOWED_RAW_RELS
            or rel.startswith("/")
            or "\\" in rel
            or ".." in Path(rel).parts
        ):
            raise ValueError(f"Refusing unsafe or unexpected unpack path: {rel}")
        seen.add(rel)
        raw = base64.b64decode("".join(body.split()).encode("ascii"), validate=True)
        digest = _sha256(raw)
        ekey = rel_to_key[rel]
        if expected_shas.get(ekey) != digest:
            raise ValueError(f"SHA-256 mismatch for {rel} (key={ekey})")
        if rel.endswith(".csv"):
            for ln in raw.decode("utf-8").splitlines()[1:]:
                dstr = ln.split(",", 1)[0]
                if dstr > CUTOFF_DATE:
                    raise ValueError(f"Post-2025 observation leaked into {rel}: {dstr}")
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        written[rel] = digest
        print(f"UNPACKED {rel} bytes={len(raw)} sha256={digest}", flush=True)
    return written


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for Colab quarantined fetch or local log unpacking."""
    parser = argparse.ArgumentParser(description="S1.1 market/macro quarantine fetcher")
    parser.add_argument("--fetch-quarantine", action="store_true")
    parser.add_argument("--unpack-log", type=Path, default=None)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    if args.fetch_quarantine:
        return _fetch_all_quarantine()
    if args.unpack_log is not None:
        unpack_log(args.unpack_log, args.root)
        return 0
    parser.error("choose --fetch-quarantine or --unpack-log")


if __name__ == "__main__":
    raise SystemExit(main())
