<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/logo-light.svg" />
    <img src="docs/assets/logo-dark.svg" alt="id-macro-lab logo" width="56" height="56" />
  </picture>
</p>

# id-macro-lab

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/npcmaul/id-macro-lab/blob/main/notebooks/id_macrofinancial_regimes.ipynb)

Indonesia Political Economy, Macrofinancial Regimes, Causal Risk Forecasting & Live Deployment monorepo, managed with `agent-stack` v3.1 (`@orchestrator`, `@ds`, `@swe`) and a hard **Google Colab compute offload** protocol.

## E2E Sequential Architecture

```mermaid
flowchart LR
  W1["Wave 1: Academic Regimes\n(root/, <= 2025-12-31,\nB09 sealed holdout)"]
  W2["Wave 2: Causal Walk-Forward Proof\n(forecast/scripts + data/processed,\n<= 2025-12-31)"]
  W2B["Wave 2b: Live Risk Pulse App\n(forecast/web + data/live,\n2026+ snapshot, Vercel Hobby $0)"]
  W3["Wave 3: Future Macro Research\n(ASEAN FX peers, DXY, BI/FOMC)"]
  W1 --> W2 --> W2B --> W3
```

> **Holdout Isolation Invariant:** Wave 1 academic research (`data/`, `notebooks/`, `research/`) contains **zero `2026` rows**; the `B09` sealed holdout remains closed until the full `2026Q4` GDP release. Live `2026+` market observations live strictly inside `forecast/data/live/risk_snapshot.json` for transparent monitoring and deployment (`forecast/web/`).

> **Private repo note:** When opening the notebook directly in Google Colab via the badge above, enable **Include private repos** in Colab's GitHub authorization prompt. To keep a copy in Google Drive, use **File -> Save a copy in Drive** inside Colab.

## Operating Model

- **Control plane (`OpenBot` + `agent-stack` v3.1):** Standard single-channel 2-layer workflow (`User <-> @orchestrator -> @ds` / `@swe`). Shares the existing OpenBot sandbox alongside `scale-idr`.
- **Compute plane (`Google Colab`):** All heavy Python, data fetching, EDA, modeling, and OCR run on Google Colab via `bash scripts/run_on_colab.sh <script.py>` (writing SHA-256 receipts under `data/colab_runs/`) or `colab-mcp`, never on the local 15 GiB host.
- **Local host:** Only OpenBot orchestration, lightweight edits, Git, and `verify-hygiene.sh`.
- **Progress visibility:** Track code and data lineage in Git + `data/MANIFEST.json`, and view/run progress inside [notebooks/id_macrofinancial_regimes.ipynb](notebooks/id_macrofinancial_regimes.ipynb).

## Repository Layout

```text
.
├── AGENTS.md                                  # agent-stack v3.1 contract + Colab offload protocol
├── DESIGN.md                                  # UI design contract (used when @swe ships product surfaces)
├── data/
│   ├── MANIFEST.json                          # SHA-256 lineage for all 16 raw artifacts
│   ├── colab_runs/                            # SHA-256 Google Colab CPU execution receipts
│   ├── processed/                             # Deterministic B14/B05/B07/B11/B08/B06/A29/B01/B03 outputs
│   ├── raw/                                   # Canonical raw inputs (large binaries gitignored)
│   └── vintages/                              # Frozen B08 vintage snapshots (<= 2025Q4)
├── docs/
│   ├── COLAB_MCP_PROTOCOL.md                  # Full Colab, MCP, progress, and GCP boundary protocol
│   ├── FEATURE_MAP.md                         # Indexed technical memory
│   ├── GLOSSARY.md                            # 4-context ubiquitous language, crosswalk & ID disambiguator
│   └── ROADMAP.md                             # Slice roadmap
├── handoff/
│   ├── BRIEF.md                               # Project brief (filled via @orchestrator intent-grill)
│   ├── FALSIFICATION_BRIEF.md                 # Tier 2/3 audit brief template
│   ├── GARDENING_QUEUE.md                     # Pattern buffer queue
│   └── REVIEW.md                              # Tier 1/2/3 verification-first audit log
├── notebooks/
│   └── id_macrofinancial_regimes.ipynb        # Executed Scopus-grade Colab notebook (Ch. 0-9, F1-F13, T1-T9)
├── research/                                  # Pre-registrations, notebook contracts, A13 & S1.5 conclusion lock
├── forecast/                                  # Wave 2: Causal walk-forward proof + live Risk Pulse app
│   ├── data/                                  # Sealed <= 2025-12-31 backtest + isolated 2026+ live snapshot
│   ├── scripts/                               # Colab CPU ingestion, backtest & snapshot builders
│   ├── tests/                                 # 28 causal, parity & Colab proof tests
│   └── web/                                   # Open-canvas v2 dashboard (Vite + React + TS + Tailwind)
├── scripts/                                   # Wave 1 reproducible Python scripts run via scripts/run_on_colab.sh
├── tests/                                     # Wave 1: 54 parity, leakage, Colab proof & notebook tests
├── vercel.json                                # Root Vercel Hobby ($0) config -> forecast/web/dist
└── pyproject.toml                             # python-ds config
```

## Documentation

- [AGENTS.md](AGENTS.md) - `agent-stack` v3.1 contract and hard Colab offload rule.
- [docs/COLAB_MCP_PROTOCOL.md](docs/COLAB_MCP_PROTOCOL.md) - full Colab, `colab-mcp`, progress visibility, Drive, commit, and optional GCP protocol.
- [docs/GLOSSARY.md](docs/GLOSSARY.md) - bounded 4-context project glossary, Indonesian-to-English data crosswalk, ID namespace disambiguator, and misuse guards.
- [research/final_research_conclusion_lock.md](research/final_research_conclusion_lock.md) - locked Wave 1 findings, hard kill list, and open questions (`S1.5`).
- [notebooks/id_macrofinancial_regimes.ipynb](notebooks/id_macrofinancial_regimes.ipynb) - interactive Colab replication notebook (Chapters `0-9`, `F1-F13`, `T1-T9`).

## Quick Commands

```bash
# Check Colab CU balance and ensure zero leaked runtimes
colab usage
colab stop --all

# Wave 1 (Academic Regimes, <= 2025-12-31, B09 sealed)
python3 scripts/verify_colab_proof.py && pytest -q --tb=short
ruff check scripts/ tests/ && mypy --strict scripts/ tests/

# Wave 2 (Causal Forecast + Risk Pulse Web Deployment)
(cd forecast && python3 scripts/verify_colab_proof.py && pytest -q --tb=short && ruff check scripts/ tests/ && mypy --strict scripts/ tests/)
(cd forecast/web && npm ci && npm run typecheck && npm run lint && npm test && npm run build)

bash ~/Projects/github/npcmaul/agent-stack/scripts/verify-hygiene.sh --base origin/main .
```
