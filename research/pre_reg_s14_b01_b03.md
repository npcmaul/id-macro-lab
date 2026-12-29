# Pre-Registration Protocol: Wave 1 Slice `S1.4` (`B01` + `B03`)

Locked by `@orchestrator` on `2026-12-29` BEFORE downloading any external policy dataset (`S35`, `S38`, `S29`, `S37`, `S28`) or querying any official Indonesian legal portal (`B03`).
Operator approval: `Q2ABC` sequence (`S1.2` -> `S1.3` -> `S1.4`), confirmed after `S1.3b` (`3f4a9ab`).
All downloads, portal checks, and estimates run strictly on **Google Colab CPU** via `bash scripts/run_on_colab.sh`.
**Hard 2026 Quarantine (`B09`):** `data/raw/policy_episodes_v1.csv` contains 34 rows (`P01`-`P34`). Rows **`P33`** (2026 BI-Rate hiking cycle) and **`P34`** (`2026-06-17` UU 4/2026) MUST be excluded before any fetch, comparison, or legal lookup. Truncate all external datasets to `<= 2025-12-31` in memory before any write.

---

## 0. Scope Split (Same Pattern As `S1.2` & `S1.3`)

- **`S1.4a` (this dispatch):** Pre-registered fetch + compute + legal verification ledger + tests + processed outputs + Colab receipts (`<= 380` net logic LoC target; split cleanly into fetch and compute scripts).
- **`S1.4b` (next dispatch):** Append `B01` and `B03` results to `notebooks/id_macrofinancial_regimes.ipynb` under `research/notebook_contract_s14b.md`.
- `data/raw/policy_episodes_v1.csv` MUST stay untouched (frozen `MANIFEST.json` SHA-256).

---

## 1. Track `B01` - External Policy Coding Validation (`K10`, `K13`)

### Question, Leakage Disclosure, Pass & Stop Rules (`riset-lanjutan.csv` `B01`)

- **Question:** Do the internal domain and macro-stance codes in `data/raw/policy_episodes_v1.csv` (`P01`-`P32`, 1946-2025) align directionally with independent external policy databases?
- **Prior leakage (`B02/hasil.md`):** During `B02` exploration, the 1983 credit-control jump (`0 -> 2`) in `S35` (matching `P16`, June 1983 banking deregulation) was observed. `P16` MUST be flagged `leaked_prior_inspection = true`, and agreement MUST be reported **both including `P16` and excluding `P16`**.
- **Matching tolerance:** Match by effective year (`mulai_berlaku`, falling back to `penetapan` then `pengumuman` when `mulai_berlaku` is `unknown`), maximum tolerance **`+/- 1` calendar year** (`|year_ext - year_ep| <= 1`).
- **Pass bar:** **`N_comp >= 10`** unique comparable episodes in `P01`-`P32` AND directional agreement **`>= 80.0%`** (evaluated strictly on the ex-`P16` primary tally, with inclusive tally alongside).
- **Stop rule / Fail verdict:** If `N_comp < 10` OR ex-`P16` directional agreement `< 80.0%`, `B01` closes with `policy_codes_verdict = "context_only"` (policy codes remain descriptive context, not externally validated ground truth). Descriptive counts only; zero p-values.

### Pre-Registered External Benchmarks (Zero Proxies, Zero Retries on HTTP 403/404/503)

1. **`S35` (IMF Structural Reform Database, `1973-2014`, primary for domain & liberalization):**
   - Endpoint: `https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.RES/SRD/+/*?c%5BCOUNTRY%5D=IDN` with header `Accept: application/vnd.sdmx.data+csv;version=2.0.0`.
   - Critical rule (`B02/hasil.md`): API display labels shift on `EXTFIN` and `PRDM`; ALWAYS parse by indicator **code** (`DOMFIN`, `EXTFIN`, `TRADE`, `PRDM`, `LABOUR` / `*_OVL_*` and sub-codes), never raw API labels.
   - Measures structural liberalization, NOT macro tightening/loosening.
2. **`S38` (Cobham Comprehensive Monetary Policy Frameworks, Indonesia `1974-2023`):**
   - Endpoint: `https://monetaryframeworks.org/indonesia/` (public HTML chronology table).
   - Tests monetary and FX framework transitions (`P19`, `P22`, `P25`, `P27`).
3. **`S37` (Ilzetzki-Reinhart-Rogoff Exchange Rate Arrangements, `1946-2016`):**
   - Public IRR classification/chronology file if directly downloadable (`HTTP 200`); else mark `BLOCKED`, zero proxies.
   - Tests FX devaluation and float transitions (`P11`, `P12`, `P14`, `P15`, `P17`, `P19`).
4. **`S29` (IMF iMaPP Macroprudential Policy Database, `1990-2025`):**
   - Public IMF iMaPP Excel/CSV if directly downloadable (`HTTP 200`); else mark `BLOCKED`, zero proxies.
   - Tests financial-sector tightening/loosening episodes (`P20`, `P21`, `P24`, `P26`, `P31`).
5. **`S28` (Das et al. 2026 IMF WP/26/43 Fiscal Actions, `1952Q1-2023Q4`):**
   - Public replication dataset only if directly downloadable (`HTTP 200`); if only the PDF exists, mark `BLOCKED`, zero proxies.
   - Tests fiscal episodes (`P08`, `P23`, `P28`, `P29`, `P30`).

### Pre-Registered Category Concordance Table (Locked Before Seeing Values)

| Episode(s) | Internal Domain / Stance | Target Benchmark(s) | Locked Directional Agreement Rule (`+/- 1` yr) |
|---|---|---|---|
| `P13` (1974 credit ceiling) | `sektor keuangan` / `ketat` | `S35` (`DOMFIN`) | Restrictive move: `delta(DOMFIN_OVL or credit-control sub-index) < 0` |
| `P16` (1983 banking deregulation) **[LEAKED]** | `sektor keuangan` / `campuran` | `S35` (`DOMFIN`) | Liberalizing move: `delta(DOMFIN_OVL or credit-control sub-index) > 0` (flagged leaked; excluded from primary pass tally) |
| `P18` (1988 Pakto) | `sektor keuangan` / `longgar` | `S35` (`DOMFIN`) | Liberalizing move: `delta(DOMFIN_OVL or entry/credit sub-index) > 0` |
| `P20` (1997 IMF LoI & 16 bank closures) | `sektor keuangan` / `ketat` | `S35` (`DOMFIN`), `S29` (if OK) | `S35`: nonzero `DOMFIN` structural/supervision delta; `S29`: net tightening `> 0` |
| `P21` (1998 blanket guarantee) | `sektor keuangan` / `longgar` | `S29` (if OK) | `S29`: net loosening `< 0` or crisis liquidity measure (`S35` `non_comparable` - crisis guarantee is not structural reform) |
| `P24` (2004/05 LPS), `P26` (2011 OJK) | `kelembagaan` / `netral` | `S35` (`DOMFIN` supervision), `S29` (if OK) | `S35`: `delta(DOMFIN supervision sub-index) >= 0` with nonzero structural step or `S29` institutional/neutral coding |
| `P11` (1970), `P12` (1971), `P14` (1978), `P15` (1983), `P17` (1986) | `moneter dan kurs` / `netral` or `longgar` | `S37` (if OK), `S35` (`EXTFIN` diagnostic only) | `S37`: IRR records devaluation, band widening, or FX regime change within `+/- 1` yr (`S35` `EXTFIN` logged as diagnostic only, not scored as macro stance) |
| `P19` (1997 rupiah float) | `moneter dan kurs` / `netral` | `S38`, `S37` (if OK) | `S38` / `S37` records exit from managed/pegged exchange rate to floating/monetary targeting within `+/- 1` yr |
| `P22` (1999 BI Law), `P25` (2005 ITF), `P27` (2016 BI 7-Day RR) | `kelembagaan` or `moneter dan kurs` / `netral` | `S38` | `S38` records Indonesia monetary framework transition (`1999` post-crisis/MT, `2005` formal IT entry) or active IT operational regime (`2016`) within `+/- 1` yr |
| `P08` (1966), `P23` (2003), `P28` (2020), `P29` (2020), `P30` (2021) | `fiskal` / `ketat`, `netral`, `longgar` | `S28` (if OK) | `S28` fiscal action direction matches `ketat` (consolidation), `longgar` (expansion), or `netral` (institutional rule); if `S28` is `BLOCKED`, mark `untestable_source_blocked` |
| `P01`-`P07`, `P09`, `P10`, `P31`, `P32` | pre-1973 or post-2023 institutional/monetary | None in window (except `P31` vs `S29` if `S29` covers 2023) | Mark `out_of_benchmark_window` (counted transparently in coverage ledger, excluded from `N_comp`) |

- Also report separate agreement tallies for `status_sikap_makro == "sepakat"` vs `"diperdebatkan"` (`P01`, `P07`, `P16`, `P19`, `P23`).

---

## 2. Track `B03` - Official Primary Legal Text Verification (`riset-lanjutan.csv` `B03`)

### Target Set (`12` Pre-2026 Non-`Verified` Episodes; `P33` Quarantined)

- Evaluate strictly the `12` pre-2026 rows in `data/raw/policy_episodes_v1.csv` whose `status_bukti` is `Partially verified` or `Verified with limitations`:
  - **`Partially verified` (2):** `P02` (1950-03 Gunting Sjafruddin), `P10` (1968 UU 13/1968 Bank Sentral).
  - **`Verified with limitations` (10):** `P06` (1963-03-28 Dekon), `P08` (1966-10-03 Stabilization program), `P12` (1971-08 Devaluation), `P13` (1974-04 Credit ceiling), `P14` (1978-11-15 Devaluation), `P15` (1983-03 Devaluation), `P16` (1983-06-01 Banking deregulation), `P17` (1986-09 Devaluation), `P21` (1998-01-27 Blanket bank guarantee / Keppres 26/1998), `P29` (2020-07-06 Burden sharing / SKB Kemenkeu-BI).
- **`P33` (2026 BI-Rate hiking cycle):** explicitly logged as `EXCLUDED_2026` (zero URL fetches, zero inspection).

### Strict Verification & Stop Rules (Zero Hallucinated Citations)

- Check up to **3 distinct official/authoritative public endpoints per episode** on Colab CPU (`peraturan.bpk.go.id`, `peraturan.go.id`, `jdih.kemenkeu.go.id`, `bi.go.id`, `setkab.go.id`, `kemenkeu.go.id`). Zero retries on `HTTP 403/404/503`; log exact URL, HTTP status, content type, byte length, and SHA-256 of any retrieved response.
- **Strict Upgrade Bar (`new_status = "Verified"`):** Allowed ONLY IF an official Indonesian government/BPK/BI/Kemenkeu/Setkab/DPR endpoint returns `HTTP 200` on Colab AND parsed text confirms ALL THREE:
  1. Official legal instrument identifier/title (e.g., `UU Nomor 13 Tahun 1968`, `Keppres Nomor 26 Tahun 1998`, `SKB Menteri Keuangan dan Gubernur BI`);
  2. Exact enactment/effective date matching or sharpening `policy_episodes_v1.csv` (e.g., resolving `P10`'s unknown day/month if present in the fetched official metadata/text);
  3. Non-empty article/clause citation or verbatim official text excerpt (`pasal_or_excerpt`) tied to the fetched `source_sha256`.
- **Stop Rule (3 Distinct Official Sources Checked Without Primary Text):** If all checked official endpoints return `HTTP 403/404/503/timeout`, yield image-only scans with no extractable text, or lack primary legal text, keep `new_status = original_status` and set `verification_outcome = "official_source_not_found_automated"` (or `"blocked_by_portal_waf"` when `HTTP 403` blocks automated access). Never fabricate pasal numbers, dates, or page numbers from memory.

---

## 3. Execution, Receipts, Amendments & Gates

- `scripts/fetch_s14_inputs.py` (1 Colab CPU receipt) -> saves retrieved `B01` raw files (`data/raw/s14_imf_srd_idn.csv`, plus any retrieved `S38`/`S37`/`S29`/`S28` raw files), `data/raw/s14_b03_legal_fetch.json`, and `data/raw/s14_fetch_meta.json`, updating `data/MANIFEST.json`.
- `scripts/run_s14_b01_b03.py` (2 bit-identical Colab CPU receipts) -> emits `data/processed/b01_policy_validation.csv`, `data/processed/b03_legal_text_verification.csv`, and `data/processed/s14_summary.json`.
- `tests/test_s14_b01_b03.py`: verifies `P33`/`P34` strict exclusion (`zero_2026_rows`), zero `>= 2026` dates in raw & processed files, `P16` leakage flag + ex-`P16` agreement calculation, `N_comp >= 10` & `>= 80%` pass rule, `B03` strict upgrade guard (no `Verified` without `HTTP 200` + `source_sha256` + non-empty `pasal_or_excerpt`), zero p-values, summary-to-CSV parity, and twin bit-identical Colab receipts.
- Budget: max **4 Colab CPU sessions** (1 fetch + 2 compute + 1 spare); generic `User-Agent: macro-data-fetch/1.0`; stop immediately on Colab allocation error (`HTTP 503` / `outcome: 5`); `colab stop --all` after every session.
- Gates: `pytest -q`, `ruff check scripts/ tests/`, `mypy --strict scripts/ tests/`, `python3 scripts/verify_colab_proof.py`, `verify-hygiene.sh --base origin/main`.
- Any source unavailability or portal block discovered during fetch MUST be logged as **Amendment `A4`** appended below BEFORE writing or executing `scripts/run_s14_b01_b03.py`.

---

## 4. Amendment `A4` (Pre-Compute Fetch Outcomes, `2026-12-29`)

Recorded after Colab CPU fetch receipt `data/colab_runs/20261229T102125Z-fetch_s14_inputs_.json` and **BEFORE** writing or executing `scripts/run_s14_b01_b03.py` (no `S35` indicator values inspected prior to locking this amendment):

1. **`S35` (IMF SRD, `OK`):** `HTTP 200`, `152,078` bytes, raw SHA-256 `55ff519ba17c725e3c3eb4ceb4bad118c19029d900e124bdb62898753b8e47d9` (exact match to `B02/hasil.md` download!). `1,762` rows, `44` indicators, years `1973-2014`, `0` post-2025 rows dropped. SDMX 3.0 CSV carries empty display labels, so compute parses strictly by `indicator_code` (`DOMFIN_OVL_NUM`, `DOMFIN_CREDIT_NUM`, `DOMFIN_ENTRY_NUM`, `DOMFIN_SUP_NUM`, `EXTFIN_OVL_NUM`).
2. **`S38` (Cobham Monetary Policy Frameworks, `OK` with `period_raw` parse note):** `HTTP 200`, `76,443` bytes, raw SHA-256 `9327064ee6e373c5cac9e9df73edb43dd81393b8076aa1e6e2426c18f9aaf9e3`, `4` chronology rows (`1974-78`, `1979-2005`, `2006-14`, `2015-23`). The raw CSV `year_end` extractor mis-read 2-digit shorthand years (`78`, `14`, `23`) and pulled years from regime prose (`1974`, `2005`, `2016`). Raw `s14_cobham_idn.csv` is kept untouched to preserve fetch-receipt provenance; `scripts/run_s14_b01_b03.py` parses `period_raw` deterministically into 4-digit spans (`1974-1978`, `1979-2005`, `2006-2014`, `2015-2023`) capped at `2025`.
3. **`S37` (IRR, `BLOCKED`):** `https://www.ilzetzki.com/irr-data` returned `HTTP 200` and linked `Anchor_monthly_1946-2025.xlsx` (`17,365,252` bytes, `HTTP 200`), which uses a non-row-keyed layout not parseable by the automated country-row extractor (`no_direct_parseable_xlsx`); `carmenreinhart.com` returned `HTTP 404`. Marked `BLOCKED` honestly with zero proxy substitution.
4. **`S29` (IMF iMaPP, `BLOCKED`):** `elibrary-areaer.imf.org` returned `HTTP 403` (zero retries). Marked `BLOCKED`.
5. **`S28` (Das et al. WP/26/43, `BLOCKED`):** IMF WP landing page returned `HTTP 404` (zero retries). Marked `BLOCKED`. Consequently, fiscal episodes (`P08`, `P23`, `P28`, `P29`, `P30`) and `P21` (crisis guarantee without `S29`) are scored `untestable_source_blocked` (`P21` remains `non_comparable` for `S35`), and FX devaluation episodes (`P11`, `P12`, `P14`, `P15`, `P17`) cannot be scored against `S37` (`S35` `EXTFIN_OVL_NUM` logged as diagnostic only).
6. **`B03` portal access outcomes (12 pre-2026 targets; `P33` `EXCLUDED_2026` with `0` HTTP requests):**
   - `peraturan.bpk.go.id`: `HTTP 403` across all `12/12` checked endpoints (automated WAF block, zero retries).
   - `peraturan.go.id`: `URLError` across all `8/8` checked endpoints (`P06`, `P08`, `P10`, `P14`, `P15`, `P16`, `P17`, `P21`).
   - `www.bi.go.id`: `ConnectionResetError` across all `3/3` checked endpoints.
   - `jdih.kemenkeu.go.id`: `HTTP 200` on `11/11` search pages (`213-237 KB` HTML), but responses contain only client-rendered navigation/search chrome with zero primary legal text, instrument ID, enactment date, or pasal excerpt.
   - `P29` (`setkab.go.id` `HTTP 200`, `60,342` bytes; `www.kemenkeu.go.id` `HTTP 200`, `22,829` bytes): official press-release/JS-shell pages returned without extractable primary SKB text, exact enactment date, or clause excerpt; `peraturan.bpk.go.id` returned `HTTP 403`.
   - Classification rule (fixed before compute): episodes meeting ALL 3 primary-text criteria upgrade to `Verified`; otherwise `new_status = original_status`, with `verification_outcome = "blocked_by_portal_waf"` when `peraturan.bpk.go.id` returned `HTTP 403` and no non-shell primary text was retrieved, or `"official_source_not_found_automated"` when an official press-release URL (`P29` `setkab.go.id`) returned `HTTP 200` without extractable primary legal text. Zero pasal numbers, dates, or page numbers are invented.

### Amendment `A4` (Round 2 Fetch Refresh, `2026-12-29`)

Recorded after refreshed Colab CPU fetch receipt `data/colab_runs/20261229T103722Z-fetch_s14_inputs_.json` (replacing superseded Round 1 receipt `20261229T102125Z-fetch_s14_inputs_.json`) and strictly **BEFORE** Round 2 compute:

1. **`S35` (IMF SRD, unchanged):** Raw SHA-256 `55ff519ba17c725e3c3eb4ceb4bad118c19029d900e124bdb62898753b8e47d9`, `1,762` rows, `44` indicators, `1973-2014`, `0` post-2025 rows dropped.
2. **`S38` (Cobham refreshed parse):** `HTTP 200`, `76,435` bytes, raw SHA-256 `8976747adcad7aa2b33193116bb43abeb616b6afce80d890c634a7027e3f21f0`, `4` rows with exact 4-digit spans (`1974-1978`, `1979-2005`, `2006-2014`, `2015-2023`; `s14_fetch_meta.json` `year_max: 2023`) and full non-truncated `regime` prose (`2,203` bytes). Round 2 scores `P19`, `P22`, `P25`, and `P27` symmetrically via `S38` framework boundaries (`+/- 1` yr) and logs transparently in `note` whether the full `regime` prose mentions the episode year.
3. **`S37`, `S29`, `S28`:** Unchanged (`BLOCKED`, zero proxies, zero retries).
4. **`B03` refreshed HTML extraction:** `html_to_text()` now strips comments and `<head>/<title>/<nav>/<header>/<footer>` blocks and prefers `<article>/<main>` (`B03_KEYWORDS` uses `\b` boundaries rejecting `PUU`/`PPID`/`SIPPU`). `P29` `setkab.go.id` (`HTTP 200`, `60,342` bytes, SHA-256 `2cfc6e5777948716e03b9b6bd1b7991dceb7ada846aff79dcf936de8d32205e9`) now extracts the actual `Kategori: Berita` press-release body (citing `Perpres 72/2020`, `UU Nomor 2/2020`, and the `Senin (6/7)` announcement), which remains a non-primary press release without SKB legal text or `Pasal` clauses. `P29` `www.kemenkeu.go.id` (`HTTP 200`, `22,829` bytes) yields a clean empty snippet (no `"-->"` artifact). `jdih.kemenkeu.go.id` (`11/11` `/search?` SPA pages) still returns generic PMK search-shell hits rather than target primary legal text. `peraturan.bpk.go.id` remains `HTTP 403` (`12/12`), `peraturan.go.id` `URLError` (`8/8`), `www.bi.go.id` `ConnectionResetError` (`3/3`), and `P33` `EXCLUDED_2026` (`0` HTTP requests).
5. **Round 2 output schema & diagnostics:** `b03_legal_text_verification.csv` adds provenance columns `best_http_host`, `all_http_statuses`, and `response_kind` (`primary_legal_text` | `spa_search_shell` | `official_press_release` | `waf_or_network_error` | `EXCLUDED_2026`). `b01` adds `diagnostics` (`ex_p16_ex_p20` diagnostic tally alongside locked primary `ex_p16`, plus explicit `P20` and `P13` mechanism notes).
