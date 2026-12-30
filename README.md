# id-macrofinancial-regimes

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/npcmaul/id-macrofinancial-regimes/blob/main/notebooks/id_macrofinancial_regimes.ipynb)

Indonesia Political Economy & Macrofinancial Regime Evolution workspace, managed with `agent-stack` v3.1 (`@orchestrator`, `@ds`, and optional `@swe` for product deployment) and a hard **Google Colab compute offload** protocol.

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
├── scripts/                                   # Reproducible Python scripts run via scripts/run_on_colab.sh
├── tests/                                     # 54 parity, leakage, Colab proof, glossary, and notebook tests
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

# Verify Colab receipts, tests, static checks, and repository hygiene
python3 scripts/verify_colab_proof.py && pytest -q --tb=short
ruff check scripts/ tests/ && mypy --strict scripts/ tests/
bash ~/Projects/github/npcmaul/agent-stack/scripts/verify-hygiene.sh --base origin/main .
```
