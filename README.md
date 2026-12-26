# id-macrofinancial-regimes

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/npcmaul/id-macrofinancial-regimes/blob/main/notebooks/id_macrofinancial_regimes.ipynb)

Indonesia Political Economy & Macrofinancial Regime Evolution workspace, managed with `agent-stack` v3.1 (`@orchestrator`, `@ds`, and optional `@swe` for product deployment) and a hard **Google Colab compute offload** protocol.

> **Private repo note:** When opening the notebook directly in Google Colab via the badge above, enable **Include private repos** in Colab's GitHub authorization prompt. To keep a copy in Google Drive, use **File -> Save a copy in Drive** inside Colab.

## Operating Model

- **Control plane (`OpenBot` + `agent-stack` v3.1):** Standard single-channel 2-layer workflow (`User <-> @orchestrator -> @ds` / `@swe`). Shares the existing OpenBot sandbox alongside `scale-idr`.
- **Compute plane (`Google Colab`):** All heavy Python, data fetching, EDA, modeling, and OCR run on Google Colab via `colab-mcp` or `google-colab-cli` (`colab run` / `colab exec`), never on the local 15 GiB host.
- **Local host:** Only OpenBot orchestration, lightweight edits, Git, and `verify-hygiene.sh`.
- **Progress visibility:** Track code and data lineage in Git + `data/MANIFEST.json`, and view/run progress inside [notebooks/id_macrofinancial_regimes.ipynb](notebooks/id_macrofinancial_regimes.ipynb).

## Repository Layout

```text
.
├── AGENTS.md                                  # agent-stack v3.1 contract + Colab offload protocol
├── DESIGN.md                                  # UI design contract (used when @swe ships product surfaces)
├── data/
│   ├── MANIFEST.json                          # SHA-256 raw dataset lineage
│   └── raw/                                   # Raw data dir (large binaries gitignored)
├── docs/
│   ├── COLAB_MCP_PROTOCOL.md                  # Full Colab, MCP, progress, and GCP boundary protocol
│   ├── FEATURE_MAP.md                         # Indexed technical memory
│   ├── GLOSSARY.md                            # 4-context ubiquitous language, crosswalk & ID disambiguator
│   └── ROADMAP.md                             # Slice roadmap
├── handoff/
│   ├── BRIEF.md                               # Project brief (filled via @orchestrator intent-grill)
│   ├── FALSIFICATION_BRIEF.md                 # Tier 2/3 audit brief template
│   └── GARDENING_QUEUE.md                     # Pattern buffer queue
├── notebooks/
│   └── id_macrofinancial_regimes.ipynb        # Google Colab progress & interactive notebook
├── research/                                  # Research outputs and notes
├── scripts/                                   # Reproducible Python scripts run via Colab
├── tests/
│   └── test_leakage_guard.py                  # Starter leakage guard test
└── pyproject.toml                             # python-ds starter config
```

## Documentation

- [AGENTS.md](AGENTS.md) - `agent-stack` v3.1 contract and hard Colab offload rule.
- [docs/COLAB_MCP_PROTOCOL.md](docs/COLAB_MCP_PROTOCOL.md) - full Colab, `colab-mcp`, progress visibility, Drive, commit, and optional GCP protocol.
- [docs/GLOSSARY.md](docs/GLOSSARY.md) - bounded 4-context project glossary, Indonesian-to-English data crosswalk, ID namespace disambiguator, and misuse guards.
- [notebooks/id_macrofinancial_regimes.ipynb](notebooks/id_macrofinancial_regimes.ipynb) - interactive Colab progress notebook.

## Quick Commands

```bash
# Check Colab CU balance and ensure zero leaked runtimes
colab usage
colab stop --all

# Run the repository hygiene gate
bash ~/Projects/github/npcmaul/agent-stack/scripts/verify-hygiene.sh --base origin/main .
```
