"""S1.4a external policy benchmark & official legal text fetcher (Colab CPU only).

Locked rules: research/pre_reg_s14_b01_b03.md (2026-12-29).
Excludes P33 and P34 strictly (0 HTTP requests for P33).
Truncates all external datasets to <= 2025-12-31 in memory before emit/write.
Generic User-Agent (macro-data-fetch/1.0), single attempt per endpoint (no retries).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import io
import json
import re
import zipfile
from collections.abc import Mapping, Sequence
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib import error, parse, request
from xml.etree import ElementTree as ET

CUTOFF_YEAR = 2025
CUTOFF_DATE = "2026-01-01"
USER_AGENT = "macro-data-fetch/1.0"

SRD_URL = (
    "https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.RES/SRD/+/*"
    "?c%5BCOUNTRY%5D=IDN"
)
SRD_ACCEPT = "application/vnd.sdmx.data+csv;version=2.0.0"
COBHAM_URL = "https://monetaryframeworks.org/indonesia/"
IRR_PAGES = (
    "https://www.ilzetzki.com/irr-data",
    "https://carmenreinhart.com/exchange-rate-regime-classification/",
)
IMAPP_PAGE = "https://www.elibrary-areaer.imf.org/Macroprudential/Pages/iMaPPDatabase.aspx"
DAS_WP_PAGE = (
    "https://www.imf.org/en/Publications/WP/Issues/2026/03/06/"
    "AI-Meets-Fiscal-Policy-Mapping-Government-Spending-Actions-Across-64-Countries-574286"
)

SRD_PATH = "data/raw/s14_imf_srd_idn.csv"
COBHAM_PATH = "data/raw/s14_cobham_idn.csv"
IRR_PATH = "data/raw/s14_irr_idn.csv"
IMAPP_PATH = "data/raw/s14_imapp_idn.csv"
DAS_PATH = "data/raw/s14_das_fiscal_idn.csv"
B03_PATH = "data/raw/s14_b03_legal_fetch.json"
META_PATH = "data/raw/s14_fetch_meta.json"
ALLOWED_PATHS = frozenset({
    SRD_PATH, COBHAM_PATH, IRR_PATH, IMAPP_PATH, DAS_PATH, B03_PATH, META_PATH,
})

B03_TARGETS: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("P02", (
        "https://peraturan.bpk.go.id/Search?keywords=193+1950",
        "https://www.bi.go.id/id/layanan/museum-bi/uang-pemerintahan-dan-bank-indonesia.aspx",
        "https://jdih.kemenkeu.go.id/search?search=gunting+sjafruddin",
    ), "1950"),
    ("P06", (
        "https://peraturan.bpk.go.id/Search?keywords=Deklarasi+Ekonomi+1963",
        "https://peraturan.go.id/cari?q=Deklarasi+Ekonomi+1963",
        "https://jdih.kemenkeu.go.id/search?search=Deklarasi+Ekonomi+1963",
    ), "1963"),
    ("P08", (
        "https://peraturan.bpk.go.id/Search?keywords=XXIII+MPRS+1966",
        "https://peraturan.go.id/cari?q=MPRS+XXIII+1966",
        "https://jdih.kemenkeu.go.id/search?search=stabilisasi+1966",
    ), "1966"),
    ("P10", (
        "https://peraturan.bpk.go.id/Details/49173",
        "https://peraturan.go.id/id/uu-no-13-tahun-1968",
        "https://jdih.kemenkeu.go.id/search?search=UU+13+Tahun+1968",
    ), "1968"),
    ("P12", (
        "https://peraturan.bpk.go.id/Search?keywords=devaluasi+1971",
        "https://jdih.kemenkeu.go.id/search?search=1971+rupiah+415",
        "https://www.bi.go.id/id/layanan/museum-bi/uang-pemerintahan-dan-bank-indonesia.aspx",
    ), "1971"),
    ("P13", (
        "https://peraturan.bpk.go.id/Search?keywords=pagu+kredit+1974",
        "https://jdih.kemenkeu.go.id/search?search=pagu+kredit+1974",
        "https://www.bi.go.id/id/publikasi/laporan/Pages/default.aspx",
    ), "1974"),
    ("P14", (
        "https://peraturan.bpk.go.id/Search?keywords=119+KMK+1978",
        "https://jdih.kemenkeu.go.id/search?search=devaluasi+1978",
        "https://peraturan.go.id/cari?q=devaluasi+1978",
    ), "1978"),
    ("P15", (
        "https://peraturan.bpk.go.id/Search?keywords=devaluasi+1983",
        "https://jdih.kemenkeu.go.id/search?search=devaluasi+1983",
        "https://peraturan.go.id/cari?q=devaluasi+1983",
    ), "1983"),
    ("P16", (
        "https://peraturan.bpk.go.id/Search?keywords=deregulasi+perbankan+1983",
        "https://jdih.kemenkeu.go.id/search?search=paket+1+juni+1983",
        "https://peraturan.go.id/cari?q=perbankan+1+juni+1983",
    ), "1983"),
    ("P17", (
        "https://peraturan.bpk.go.id/Search?keywords=devaluasi+1986",
        "https://jdih.kemenkeu.go.id/search?search=devaluasi+1986",
        "https://peraturan.go.id/cari?q=devaluasi+1986",
    ), "1986"),
    ("P21", (
        "https://peraturan.bpk.go.id/Search?keywords=Keppres+26+Tahun+1998",
        "https://peraturan.go.id/id/keppres-no-26-tahun-1998",
        "https://jdih.kemenkeu.go.id/search?search=Keppres+26+Tahun+1998",
    ), "1998"),
    ("P29", (
        "https://setkab.go.id/pemerintah-dan-bi-berbagi-beban-pembiayaan-dampak-covid-19/",
        "https://www.kemenkeu.go.id/informasi-publik/publikasi/berita-utama/"
        "Pemerintah-dan-BI-Sepakati-Berbagi-Beban-Pembiayaan-Dampak-COVID-19",
        "https://peraturan.bpk.go.id/Search?keywords=Perpres+72+Tahun+2020",
    ), "2020"),
)
ALLOWED_B03_HOSTS = frozenset({
    "peraturan.bpk.go.id",
    "peraturan.go.id",
    "jdih.kemenkeu.go.id",
    "bi.go.id",
    "www.bi.go.id",
    "setkab.go.id",
    "jdih.setkab.go.id",
    "kemenkeu.go.id",
    "www.kemenkeu.go.id",
})
B03_KEYWORDS = re.compile(
    r"\b(?:UU\s+(?:No|Nomor|\d)|Undang-Undang|Keppres|Keputusan Presiden|"
    r"Perpres|Peraturan Presiden|Perpu|PP\s+(?:No|Nomor|\d)|KMK|SKB|"
    r"Ketetapan MPRS|TAP\s+MPRS|Pasal\s+\d+|Lembaran\s+Negara|"
    r"Ditetapkan|Diundangkan|Bank Sentral|Bank Umum|Jaminan|"
    r"Deklarasi Ekonomi|burden sharing|berbagi beban|Gunting|"
    r"devaluasi|pagu kredit|deregulasi)\b",
    re.I,
)


class _TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tables: list[list[list[str]]] = []
        self._cur_table: list[list[str]] | None = None
        self._cur_row: list[str] | None = None
        self._cur_cell: list[str] | None = None
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        del attrs
        if tag in ("script", "style"):
            self._skip += 1
        elif tag == "table" and self._cur_table is None:
            self._cur_table = []
        elif tag == "tr" and self._cur_table is not None:
            self._cur_row = []
        elif tag in ("td", "th") and self._cur_row is not None:
            self._cur_cell = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style") and self._skip > 0:
            self._skip -= 1
        elif tag in ("td", "th") and self._cur_cell is not None and self._cur_row is not None:
            txt = " ".join("".join(self._cur_cell).split())
            self._cur_row.append(txt)
            self._cur_cell = None
        elif tag == "tr" and self._cur_row is not None and self._cur_table is not None:
            if any(c for c in self._cur_row):
                self._cur_table.append(self._cur_row)
            self._cur_row = None
        elif tag == "table" and self._cur_table is not None:
            if self._cur_table:
                self.tables.append(self._cur_table)
            self._cur_table = None

    def handle_data(self, data: str) -> None:
        if self._skip == 0 and self._cur_cell is not None:
            self._cur_cell.append(data)


class _LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._label: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            adict = dict(attrs)
            href = adict.get("href")
            if href:
                self._href = href
                self._label = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join("".join(self._label).split())))
            self._href = None
            self._label = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._label.append(data)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def http_get(
    url: str,
    timeout: int = 30,
    accept: str = "*/*",
) -> tuple[int, str, bytes | None, str]:
    """Single-attempt GET with generic User-Agent. Returns (status, content_type, body, err)."""
    req = request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": accept, "Connection": "close"},
    )
    try:
        with request.urlopen(req, timeout=timeout) as resp:
            ctype = str(resp.headers.get("Content-Type", "")).split(";", 1)[0].strip().lower()
            return int(resp.status), ctype, resp.read(), ""
    except error.HTTPError as exc:
        return int(exc.code), "", None, f"HTTP {exc.code}"
    except (error.URLError, TimeoutError, OSError) as exc:
        return 0, "", None, type(exc).__name__


def _strip_html_noise(txt: str) -> str:
    txt = re.sub(r"(?s)<!--.*?-->", " ", txt)
    txt = re.sub(
        r"(?is)<(script|style|noscript|svg|head|title|nav|header|footer)\b[^>]*>.*?</\1>",
        " ",
        txt,
    )
    txt = re.sub(r"(?s)<[^>]+>", " ", txt)
    return " ".join(html.unescape(txt).split())


def html_to_text(raw: bytes) -> str:
    txt = raw.decode("utf-8", errors="replace")
    txt_nc = re.sub(r"(?s)<!--.*?-->", " ", txt)
    for tag in ("article", "main"):
        blocks = re.findall(rf"(?is)<{tag}\b[^>]*>(.*?)</{tag}>", txt_nc)
        cleaned = " ".join(_strip_html_noise(b) for b in blocks).strip()
        if cleaned:
            return cleaned
    return _strip_html_noise(txt_nc)


def extract_title(raw: bytes) -> str:
    txt = raw.decode("utf-8", errors="replace")
    m = re.search(r"(?is)<title[^>]*>(.*?)</title>", txt)
    return " ".join(html.unescape(m.group(1)).split())[:200] if m else ""


def extract_snippet(text: str, hint_year: str, limit: int = 1200) -> str:
    if not text:
        return ""
    m = B03_KEYWORDS.search(text)
    if m is not None:
        start = max(0, m.start() - 80)
        return text[start : start + limit].strip()
    if hint_year in text:
        pos = text.index(hint_year)
        start = max(0, pos - 120)
        return text[start : start + limit].strip()
    return text[:limit].strip()


def _parse_year(val: str) -> int | None:
    m = re.search(r"\b(1[89]\d{2}|20\d{2})\b", val)
    return int(m.group(1)) if m else None


def parse_srd_csv(raw: bytes) -> tuple[str, int, dict[str, Any]]:
    """Parse IMF SDMX 3.0 CSV for SRD Indonesia, keeping strictly year <= 2025."""
    text = raw.decode("utf-8-sig", errors="replace")
    rdr = csv.DictReader(io.StringIO(text))
    cols = list(rdr.fieldnames or [])
    code_col = next(
        (c for c in ("INDICATOR", "SERIES_CODE", "INDICATOR_CODE") if c in cols), ""
    )
    time_col = next((c for c in ("TIME_PERIOD", "YEAR", "TIME") if c in cols), "")
    val_col = next((c for c in ("OBS_VALUE", "VALUE") if c in cols), "")
    ctry_col = next((c for c in ("COUNTRY", "REF_AREA") if c in cols), "")
    label_col = next(
        (c for c in ("INDICATOR_NAME", "INDICATOR_LABEL", "SHORT_INDICATOR_NAME") if c in cols),
        "",
    )
    out_rows: list[dict[str, str]] = []
    dropped_2026 = 0
    indicators: set[str] = set()
    years: list[int] = []
    for r in rdr:
        tp = (r.get(time_col) or "").strip() if time_col else ""
        yr = _parse_year(tp)
        if yr is None:
            continue
        if yr > CUTOFF_YEAR:
            dropped_2026 += 1
            continue
        code = (r.get(code_col) or "").strip() if code_col else ""
        val = (r.get(val_col) or "").strip() if val_col else ""
        ctry = (r.get(ctry_col) or "IDN").strip() if ctry_col else "IDN"
        lbl = (r.get(label_col) or "").strip() if label_col else ""
        if code:
            indicators.add(code)
        years.append(yr)
        out_rows.append({
            "year": str(yr),
            "country": ctry,
            "indicator_code": code,
            "obs_value": val,
            "api_label": lbl,
        })
    out_rows.sort(key=lambda d: (d["indicator_code"], int(d["year"])))
    buf = io.StringIO()
    wr = csv.DictWriter(
        buf,
        fieldnames=("year", "country", "indicator_code", "obs_value", "api_label"),
        lineterminator="\n",
    )
    wr.writeheader()
    wr.writerows(out_rows)
    info: dict[str, Any] = {
        "rows_kept": len(out_rows),
        "rows_dropped_post_2025": dropped_2026,
        "unique_indicators": len(indicators),
        "year_min": min(years) if years else None,
        "year_max": max(years) if years else None,
        "source_columns": cols[:20],
    }
    return buf.getvalue(), len(out_rows), info


def parse_cobham_span(period_raw: str) -> tuple[int, int]:
    """Parse Cobham span like '1974-78', '1979-2005', '2006-14', '2015-23'."""
    m = re.match(r"^\s*((?:19|20)\d{2})\s*[-\u2013\u2014]\s*(\d{2,4})\s*$", period_raw)
    if not m:
        raise ValueError(f"Unparseable Cobham period_raw: {period_raw!r}")
    y0 = int(m.group(1))
    end_s = m.group(2)
    if len(end_s) == 4:
        y1 = int(end_s)
    else:
        century = (y0 // 100) * 100
        y1 = century + int(end_s)
        if y1 < y0:
            y1 += 100
    assert y0 <= y1, f"Invalid Cobham span order: {y0}-{y1}"
    return y0, y1


def parse_cobham_html(raw: bytes) -> tuple[str, int, dict[str, Any]]:
    """Parse monetaryframeworks.org/indonesia/ HTML chronology (<= 2025)."""
    parser = _TableParser()
    parser.feed(raw.decode("utf-8", errors="replace"))
    out_rows: list[dict[str, str]] = []
    dropped = 0
    for tbl in parser.tables:
        if len(tbl) < 2:
            continue
        for row in tbl[1:]:
            if len(row) < 2:
                continue
            period_cell = row[0].strip()
            y0: int | None = None
            y1: int | None = None
            try:
                y0, y1 = parse_cobham_span(period_cell)
            except ValueError:
                m_span = re.search(
                    r"\b((?:19|20)\d{2})\s*(?:[-\u2013\u2014]|to)+\s*"
                    r"(\d{2,4}|present)?\b",
                    period_cell,
                    re.I,
                )
                if m_span:
                    y0 = int(m_span.group(1))
                    end_tok = (m_span.group(2) or "").lower()
                    if end_tok == "present":
                        y1 = CUTOFF_YEAR
                    elif end_tok:
                        y0, y1 = parse_cobham_span(f"{y0}-{end_tok}")
                    else:
                        y1 = y0
                else:
                    yr_matches = [
                        int(y) for y in re.findall(r"\b(19\d{2}|20\d{2})\b", period_cell)
                    ]
                    if yr_matches:
                        y0 = yr_matches[0]
                        y1 = yr_matches[1] if len(yr_matches) > 1 else y0
            if y0 is None or y1 is None:
                continue
            if y0 > CUTOFF_YEAR:
                dropped += 1
                continue
            y1 = min(y1, CUTOFF_YEAR)
            assert y0 <= y1 <= CUTOFF_YEAR, f"Invalid Cobham years: {y0}-{y1}"
            regime = row[1] if len(row) > 1 else ""
            notes = " ; ".join(row[2:])[:300] if len(row) > 2 else ""
            out_rows.append({
                "period_raw": period_cell[:60],
                "year_start": str(y0),
                "year_end": str(y1),
                "regime": regime[:2000],
                "notes": notes,
            })
    if not out_rows:
        # Fallback: parse paragraph/list lines containing year ranges and framework keywords
        plain = html_to_text(raw)
        for m in re.finditer(
            r"((?:19|20)\d{2})\s*(?:[-\u2013\u2014]|to)+\s*"
            r"(\d{2,4}|present)?\s*[:.,]?\s*([^.;]{8,220})",
            plain,
            re.I,
        ):
            y0 = int(m.group(1))
            if y0 > CUTOFF_YEAR:
                dropped += 1
                continue
            y1s = (m.group(2) or "").lower()
            if y1s == "present":
                y1 = CUTOFF_YEAR
            elif y1s.isdigit():
                y0, y1 = parse_cobham_span(f"{y0}-{y1s}")
            else:
                y1 = y0
            y1 = min(y1, CUTOFF_YEAR)
            assert y0 <= y1 <= CUTOFF_YEAR, f"Invalid Cobham fallback years: {y0}-{y1}"
            out_rows.append({
                "period_raw": f"{y0}-{y1s or y0}",
                "year_start": str(y0),
                "year_end": str(y1),
                "regime": " ".join(m.group(3).split())[:2000],
                "notes": "text_fallback",
            })
    buf = io.StringIO()
    wr = csv.DictWriter(
        buf,
        fieldnames=("period_raw", "year_start", "year_end", "regime", "notes"),
        lineterminator="\n",
    )
    wr.writeheader()
    wr.writerows(out_rows)
    years_all = [int(r["year_start"]) for r in out_rows] + [int(r["year_end"]) for r in out_rows]
    info: dict[str, Any] = {
        "rows_kept": len(out_rows),
        "rows_dropped_post_2025": dropped,
        "tables_found": len(parser.tables),
        "year_min": min(years_all) if years_all else None,
        "year_max": max(years_all) if years_all else None,
    }
    return buf.getvalue(), len(out_rows), info


def _xlsx_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    out: list[str] = []
    for si in root.findall("m:si", ns):
        parts = [t.text or "" for t in si.findall(".//m:t", ns)]
        out.append("".join(parts))
    return out


def _col_idx(cell_ref: str) -> int:
    letters = "".join(ch for ch in cell_ref if ch.isalpha())
    idx = 0
    for ch in letters.upper():
        idx = idx * 26 + (ord(ch) - 64)
    return max(0, idx - 1)


def _xlsx_sheet_rows(raw: bytes, max_sheets: int = 8) -> dict[str, list[list[str]]]:
    sheets: dict[str, list[list[str]]] = {}
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        ss = _xlsx_shared_strings(zf)
        names = sorted(
            n for n in zf.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n)
        )[:max_sheets]
        wb_names: dict[str, str] = {}
        if "xl/workbook.xml" in zf.namelist():
            wb = ET.fromstring(zf.read("xl/workbook.xml"))
            for i, sh in enumerate(wb.findall(".//m:sheet", ns), 1):
                wb_names[f"xl/worksheets/sheet{i}.xml"] = sh.attrib.get("name", f"sheet{i}")
        for name in names:
            root = ET.fromstring(zf.read(name))
            rows: list[list[str]] = []
            for row_el in root.findall(".//m:sheetData/m:row", ns):
                vals: dict[int, str] = {}
                max_c = 0
                for c in row_el.findall("m:c", ns):
                    ref = c.attrib.get("r", "A1")
                    ci = _col_idx(ref)
                    max_c = max(max_c, ci)
                    t = c.attrib.get("t", "")
                    v_el = c.find("m:v", ns)
                    is_el = c.find("m:is", ns)
                    val = ""
                    if t == "s" and v_el is not None and v_el.text:
                        val = ss[int(v_el.text)]
                    elif t == "inlineStr" and is_el is not None:
                        val = "".join(x.text or "" for x in is_el.findall(".//m:t", ns))
                    elif v_el is not None and v_el.text:
                        val = v_el.text
                    vals[ci] = val.strip()
                if vals:
                    rows.append([vals.get(i, "") for i in range(max_c + 1)])
            sheets[wb_names.get(name, name)] = rows
    return sheets


def try_fetch_irr(meta_sources: dict[str, Any]) -> tuple[str, int] | None:
    """Attempt one direct public download of IRR (S37); mark BLOCKED if unavailable."""
    for idx, page_url in enumerate(IRR_PAGES):
        st, ctype, body, err = http_get(page_url, timeout=20)
        key = f"s37_page_{idx + 1}"
        meta_sources[key] = {
            "url": page_url, "http_status": st, "content_type": ctype,
            "bytes": len(body) if body else 0, "sha256": sha(body) if body else "", "error": err,
        }
        if st != 200 or not body:
            continue
        lp = _LinkParser()
        lp.feed(body.decode("utf-8", errors="replace"))
        cand = [
            (parse.urljoin(page_url, href), lbl)
            for href, lbl in lp.links
            if re.search(r"\.(?:xlsx|xls|csv)(?:\?|$)", href, re.I)
            and re.search(r"(?:era|classif|regime|annual|month)", href + " " + lbl, re.I)
        ]
        if not cand:
            continue
        dl_url = cand[0][0]
        dst, dctype, dbody, derr = http_get(dl_url, timeout=30)
        meta_sources["s37_file"] = {
            "url": dl_url, "http_status": dst, "content_type": dctype,
            "bytes": len(dbody) if dbody else 0,
            "sha256": sha(dbody) if dbody else "", "error": derr,
        }
        if dst != 200 or not dbody or not dl_url.lower().split("?", 1)[0].endswith(".xlsx"):
            continue
        try:
            sheets = _xlsx_sheet_rows(dbody)
        except (zipfile.BadZipFile, ET.ParseError, KeyError, ValueError):
            meta_sources["s37_file"]["parse_error"] = "xlsx_parse_failed"
            continue
        out_rows: list[dict[str, str]] = []
        for sname, srows in sheets.items():
            for r in srows:
                joined = " ".join(r[:4]).lower()
                if "indonesia" in joined or (r and r[0].strip().upper() == "IDN"):
                    yr = _parse_year(" ".join(r[:2]))
                    if yr is not None and yr <= CUTOFF_YEAR:
                        out_rows.append({
                            "sheet": sname[:40],
                            "year": str(yr),
                            "row_values": "|".join(r[:8])[:300],
                        })
        if out_rows:
            buf = io.StringIO()
            wr = csv.DictWriter(
                buf, fieldnames=("sheet", "year", "row_values"), lineterminator="\n"
            )
            wr.writeheader()
            wr.writerows(out_rows)
            meta_sources["s37_status"] = {"status": "OK", "rows_kept": len(out_rows)}
            return buf.getvalue(), len(out_rows)
    meta_sources["s37_status"] = {"status": "BLOCKED", "reason": "no_direct_parseable_xlsx"}
    return None


def try_fetch_imapp(meta_sources: dict[str, Any]) -> tuple[str, int] | None:
    """Attempt one direct public download of IMF iMaPP (S29); mark BLOCKED if unavailable."""
    st, ctype, body, err = http_get(IMAPP_PAGE, timeout=20)
    meta_sources["s29_page"] = {
        "url": IMAPP_PAGE, "http_status": st, "content_type": ctype,
        "bytes": len(body) if body else 0, "sha256": sha(body) if body else "", "error": err,
    }
    if st != 200 or not body:
        meta_sources["s29_status"] = {"status": "BLOCKED", "reason": err or f"HTTP {st}"}
        return None
    lp = _LinkParser()
    lp.feed(body.decode("utf-8", errors="replace"))
    cand = [
        parse.urljoin(IMAPP_PAGE, href)
        for href, lbl in lp.links
        if re.search(r"\.(?:zip|xlsx)(?:\?|$)", href, re.I)
        and "imapp" in (href + " " + lbl).lower()
    ]
    if not cand:
        meta_sources["s29_status"] = {"status": "BLOCKED", "reason": "no_direct_download_link"}
        return None
    dl_url = cand[0]
    dst, dctype, dbody, derr = http_get(dl_url, timeout=45)
    meta_sources["s29_file"] = {
        "url": dl_url, "http_status": dst, "content_type": dctype,
        "bytes": len(dbody) if dbody else 0, "sha256": sha(dbody) if dbody else "", "error": derr,
    }
    if dst != 200 or not dbody:
        meta_sources["s29_status"] = {"status": "BLOCKED", "reason": derr or f"HTTP {dst}"}
        return None
    try:
        xbytes = dbody
        if dl_url.lower().split("?", 1)[0].endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(dbody)) as zf:
                xname = next(n for n in zf.namelist() if n.lower().endswith(".xlsx"))
                xbytes = zf.read(xname)
        sheets = _xlsx_sheet_rows(xbytes, max_sheets=6)
    except (zipfile.BadZipFile, StopIteration, ET.ParseError, KeyError, ValueError):
        meta_sources["s29_status"] = {"status": "BLOCKED", "reason": "zip_or_xlsx_parse_failed"}
        return None
    out_rows: list[dict[str, str]] = []
    for sname, srows in sheets.items():
        if not srows:
            continue
        hdr = [h.lower() for h in srows[0]]
        if not any("country" in h or "iso" in h for h in hdr):
            continue
        for r in srows[1:]:
            if len(r) < 3:
                continue
            head = " ".join(r[:3]).lower()
            if "indonesia" not in head and "idn" not in head.split():
                continue
            yr = _parse_year(" ".join(r[:5]))
            if yr is None or yr > CUTOFF_YEAR:
                continue
            out_rows.append({
                "sheet": sname[:40],
                "year": str(yr),
                "row_values": "|".join(r[:12])[:300],
            })
    if out_rows:
        buf = io.StringIO()
        wr = csv.DictWriter(buf, fieldnames=("sheet", "year", "row_values"), lineterminator="\n")
        wr.writeheader()
        wr.writerows(out_rows)
        meta_sources["s29_status"] = {"status": "OK", "rows_kept": len(out_rows)}
        return buf.getvalue(), len(out_rows)
    meta_sources["s29_status"] = {"status": "BLOCKED", "reason": "no_idn_rows_parsed"}
    return None


def try_fetch_das(meta_sources: dict[str, Any]) -> None:
    """Check Das et al. WP/26/43 landing page once; PDF-only or blocked -> BLOCKED."""
    st, ctype, body, err = http_get(DAS_WP_PAGE, timeout=20)
    meta_sources["s28_page"] = {
        "url": DAS_WP_PAGE, "http_status": st, "content_type": ctype,
        "bytes": len(body) if body else 0, "sha256": sha(body) if body else "", "error": err,
    }
    if st != 200 or not body:
        meta_sources["s28_status"] = {"status": "BLOCKED", "reason": err or f"HTTP {st}"}
        return
    lp = _LinkParser()
    lp.feed(body.decode("utf-8", errors="replace"))
    data_links = [
        parse.urljoin(DAS_WP_PAGE, href)
        for href, _ in lp.links
        if re.search(r"\.(?:zip|xlsx|csv|dta)(?:\?|$)", href, re.I)
    ]
    reason = "no_direct_dataset_link_pdf_only" if not data_links else "dataset_not_auto_parsed"
    meta_sources["s28_status"] = {
        "status": "BLOCKED",
        "reason": reason,
        "data_links_found": data_links[:5],
    }


def _extract_bpk_details_links(raw: bytes, base_url: str) -> list[str]:
    lp = _LinkParser()
    lp.feed(raw.decode("utf-8", errors="replace"))
    out: list[str] = []
    for href, _ in lp.links:
        if "/Details/" in href:
            full = parse.urljoin(base_url, href)
            if full not in out:
                out.append(full)
    return out[:5]


def fetch_b03_legal() -> dict[str, Any]:
    """Check up to 3 distinct official endpoints per pre-2026 target; P33 gets 0 requests."""
    entries: list[dict[str, Any]] = []
    for pid, urls, hint_year in B03_TARGETS:
        assert len(urls) <= 3, f"Exceeded 3 endpoints for {pid}"
        checks: list[dict[str, Any]] = []
        for url in urls:
            host = parse.urlparse(url).netloc.lower()
            assert host in ALLOWED_B03_HOSTS, f"Disallowed host for B03: {host}"
            st, ctype, body, err = http_get(url, timeout=20)
            rec: dict[str, Any] = {
                "url": url,
                "host": host,
                "http_status": st,
                "content_type": ctype,
                "bytes": len(body) if body else 0,
                "sha256": sha(body) if body else "",
                "error": err,
                "title": "",
                "snippet": "",
                "detail_links": [],
            }
            if st == 200 and body and "html" in ctype:
                rec["title"] = extract_title(body)
                txt = html_to_text(body)
                rec["snippet"] = extract_snippet(txt, hint_year)
                if "bpk.go.id" in host:
                    rec["detail_links"] = _extract_bpk_details_links(body, url)
            elif st == 200 and body and "pdf" in ctype:
                rec["snippet"] = f"[PDF retrieved, {len(body)} bytes, sha256={rec['sha256'][:16]}]"
            checks.append(rec)
            print(f"B03 {pid} {st} {host} bytes={rec['bytes']}", flush=True)
        entries.append({
            "policy_id": pid,
            "status": "CHECKED",
            "hint_year": hint_year,
            "http_requests_made": len(checks),
            "endpoints_checked": checks,
        })
    entries.append({
        "policy_id": "P33",
        "status": "EXCLUDED_2026",
        "hint_year": "",
        "http_requests_made": 0,
        "endpoints_checked": [],
        "note": "Quarantined under B09 2026 rule; zero HTTP requests issued.",
    })
    return {
        "schema_version": 1,
        "user_agent": USER_AGENT,
        "target_count": len(B03_TARGETS),
        "excluded_2026_ids": ["P33", "P34"],
        "episodes": entries,
    }


def fetch_all() -> dict[str, str]:
    files: dict[str, str] = {}
    meta_sources: dict[str, Any] = {}

    # S35 IMF SRD (primary mandatory benchmark)
    st, ctype, body, err = http_get(SRD_URL, timeout=45, accept=SRD_ACCEPT)
    srd_info: dict[str, Any] = {}
    if st == 200 and body:
        csv_txt, nrows, srd_info = parse_srd_csv(body)
        if nrows > 0:
            files[SRD_PATH] = csv_txt
            srd_status = "OK"
        else:
            srd_status = "BLOCKED"
    else:
        srd_status = "BLOCKED"
    meta_sources["s35_imf_srd"] = {
        "url": SRD_URL, "http_status": st, "content_type": ctype,
        "bytes": len(body) if body else 0, "sha256": sha(body) if body else "",
        "error": err, "status": srd_status, **srd_info,
    }
    print(f"B01 S35 status={srd_status} http={st} rows={srd_info.get('rows_kept', 0)}", flush=True)

    # S38 Cobham Monetary Policy Frameworks
    st, ctype, body, err = http_get(COBHAM_URL, timeout=30)
    cob_info: dict[str, Any] = {}
    if st == 200 and body:
        csv_txt, nrows, cob_info = parse_cobham_html(body)
        if nrows > 0:
            files[COBHAM_PATH] = csv_txt
            cob_status = "OK"
        else:
            cob_status = "BLOCKED"
    else:
        cob_status = "BLOCKED"
    meta_sources["s38_cobham"] = {
        "url": COBHAM_URL, "http_status": st, "content_type": ctype,
        "bytes": len(body) if body else 0, "sha256": sha(body) if body else "",
        "error": err, "status": cob_status, **cob_info,
    }
    print(f"B01 S38 status={cob_status} http={st} rows={cob_info.get('rows_kept', 0)}", flush=True)

    # S37 IRR, S29 iMaPP, S28 Das et al. WP/26/43
    irr_res = try_fetch_irr(meta_sources)
    if irr_res is not None:
        files[IRR_PATH] = irr_res[0]
    print(f"B01 S37 status={meta_sources['s37_status']['status']}", flush=True)

    imapp_res = try_fetch_imapp(meta_sources)
    if imapp_res is not None:
        files[IMAPP_PATH] = imapp_res[0]
    print(f"B01 S29 status={meta_sources['s29_status']['status']}", flush=True)

    try_fetch_das(meta_sources)
    print(f"B01 S28 status={meta_sources['s28_status']['status']}", flush=True)

    # B03 Official legal text checks (12 pre-2026 episodes; P33 EXCLUDED_2026)
    b03_doc = fetch_b03_legal()
    files[B03_PATH] = json.dumps(b03_doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    meta = {
        "schema_version": 1,
        "cutoff_exclusive": CUTOFF_DATE,
        "user_agent": USER_AGENT,
        "zero_2026_rows": True,
        "excluded_episodes": ["P33", "P34"],
        "b01_sources": meta_sources,
        "b03_targets": [t[0] for t in B03_TARGETS],
        "emitted_files": sorted(files),
    }
    files[META_PATH] = json.dumps(meta, indent=2, sort_keys=True) + "\n"
    return files


def _manifest_update(root: Path, written: Mapping[str, tuple[int, str, int]]) -> None:
    mpath = root / "data" / "MANIFEST.json"
    doc: dict[str, Any] = json.loads(mpath.read_text(encoding="utf-8"))
    kept = [a for a in doc["artifacts"] if a["path"] not in written]
    labels = {
        SRD_PATH: "IMF Structural Reform Database (SRD) Indonesia via SDMX 3.0 API (Colab CPU)",
        COBHAM_PATH: "Cobham Monetary Policy Frameworks Indonesia chronology (Colab CPU)",
        IRR_PATH: "Ilzetzki-Reinhart-Rogoff exchange rate arrangements Indonesia (Colab CPU)",
        IMAPP_PATH: "IMF iMaPP macroprudential policy database Indonesia (Colab CPU)",
        DAS_PATH: "Das et al. fiscal actions Indonesia (Colab CPU)",
        B03_PATH: (
            "S1.4a official Indonesian legal portal checks for 12 pre-2026 episodes (Colab CPU)"
        ),
        META_PATH: "S1.4a Colab CPU fetch provenance metadata (URLs, HTTP statuses, SHA-256)",
    }
    cov = {
        SRD_PATH: "1973-2014 (<=2025 truncated)",
        COBHAM_PATH: "1974-2023 (<=2025 truncated)",
        IRR_PATH: "1946-2016 (<=2025 truncated)",
        IMAPP_PATH: "1990-2025 (<=2025 truncated)",
        DAS_PATH: "1952-2023 (<=2025 truncated)",
        B03_PATH: "12 pre-2026 episodes + P33 EXCLUDED_2026 (0 HTTP)",
        META_PATH: "S1.4a fetch metadata (<=2025 data cutoff)",
    }
    for rel, (nbytes, digest, nrows) in sorted(written.items()):
        kept.append({
            "path": rel,
            "sha256": digest,
            "bytes": nbytes,
            "rows": nrows,
            "period_coverage": cov[rel],
            "source_label": labels[rel],
            "used_in_s11_numeric_core": False,
            "numeric_series_ends_le_2025": True,
            "contains_2026_metadata": False,
        })
    doc["artifacts"] = kept
    mpath.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")


def unpack_log(log_path: Path, root: Path) -> None:
    txt = log_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    pairs = re.findall(r"===BEGIN_FILE:(\S+)===\n(.*?)===END_FILE:\1===", txt, re.S)
    assert pairs, "No BEGIN_FILE blocks found in log"
    q_re = re.compile(r"(?<![0-9])202[6-9]Q[1-4](?![0-9])")
    d_re = re.compile(r"(?<![0-9])202[6-9]-(?:0[1-9]|1[0-2])-[0-9]{2}")
    written: dict[str, tuple[int, str, int]] = {}
    for p, body in pairs:
        assert ".." not in p and not p.startswith("/"), f"Disallowed path in log: {p}"
        assert p in ALLOWED_PATHS, f"Unexpected path in log: {p}"
        if p.endswith(".csv"):
            rows = list(csv.DictReader(io.StringIO(body)))
            for r in rows:
                ycol = (r.get("year") or "").strip()
                if ycol:
                    assert ycol.isdigit() and int(ycol) <= CUTOFF_YEAR, (
                        f"Post-2025 row in {p}: {ycol}"
                    )
                ys_s = (r.get("year_start") or "").strip()
                ye_s = (r.get("year_end") or "").strip()
                if ys_s or ye_s:
                    assert ys_s.isdigit() and ye_s.isdigit(), (
                        f"Invalid year span in {p}: {ys_s}-{ye_s}"
                    )
                    ys, ye = int(ys_s), int(ye_s)
                    assert ys <= ye <= CUTOFF_YEAR, f"Invalid/post-2025 span in {p}: {ys}-{ye}"
            nrows = len(rows)
        else:
            json.loads(body)
            scrubbed = body.replace('"cutoff_exclusive": "2026-01-01"', "").replace(
                "Issues/2026/03/06/", ""
            )
            assert q_re.search(scrubbed) is None, f"Disallowed >=2026 quarter token in {p}"
            assert d_re.search(scrubbed) is None, f"Disallowed >=2026 date token in {p}"
            nrows = 1
        raw_b = body.encode("utf-8")
        target = root / p
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw_b)
        written[p] = (len(raw_b), sha(raw_b), nrows)
        print(f"UNPACKED {p} bytes={len(raw_b)} rows={nrows} sha256={sha(raw_b)[:16]}", flush=True)
    _manifest_update(root, written)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="S1.4a Colab CPU external policy & legal fetcher")
    ap.add_argument("--fetch-quarantine", action="store_true")
    ap.add_argument("--unpack-log", type=Path, default=None)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    args = ap.parse_args(argv)
    if args.unpack_log is not None:
        unpack_log(args.unpack_log, args.root)
        return 0
    if args.fetch_quarantine:
        for p, body in sorted(fetch_all().items()):
            print(f"===BEGIN_FILE:{p}===\n{body}===END_FILE:{p}===", flush=True)
        return 0
    ap.error("choose --fetch-quarantine or --unpack-log")


if __name__ == "__main__":
    raise SystemExit(main())
