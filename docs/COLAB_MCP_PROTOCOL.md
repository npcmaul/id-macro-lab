# Google Colab, MCP & Progress Protocol

Single operational reference for running `id-macrofinancial-regimes` with `agent-stack` v3.1, OpenBot, `colab-mcp`, and `google-colab-cli`.
This document keeps the repository self-contained without modifying `agent-stack`.

---

## 1. Verified Status & Cloud Boundary

| Surface | Status | Details |
| :--- | :--- | :--- |
| **Google Colab CLI (`google-colab-cli`)** | `VERIFIED` | Installed (`0.8.1`), authenticated via Linux Secret Service keyring (`200.00 CU/month` base Pro allowance; `399.99 CU` live balance as of `2026-12-29`, `0.00/hr` active rate). |
| **Colab MCP Server (`colab-mcp`)** | `VERIFIED` | Installed (`1.0.1`), registered in host `~/.gemini/config/mcp_config.json` and OpenBot sandbox `~/Work/openbot-sandbox/home/.gemini/config/mcp_config.json`. |
| **OpenBot Sandbox Auth** | `VERIFIED` | Running `colab usage` under OpenBot sandbox `HOME` reads the same keyring token over D-Bus without copying credentials. |
| **GitHub Repository** | `VERIFIED` | Private repository `npcmaul/id-macrofinancial-regimes` on `main`, managed `pre-commit` and `pre-push` hygiene hooks active. |
| **Colab Replication Notebook** | `VERIFIED` | `notebooks/id_macrofinancial_regimes.ipynb` (`104` cells: `36` code, `68` markdown, Chapters `0-9`, `F1-F13`, `T1-T9`, nbformat `4.5`, `< 3 MB`) linked via **Open In Colab** badge. |
| **Google Cloud Platform (`gcloud`, GCE, GCS, Vertex AI)** | `NOT PROVISIONED` | `gcloud` CLI is not installed and no Cloud Billing account/card is linked in this workspace. |

> **Critical distinction:** Google Colab is NOT a Google Cloud Platform (GCP) virtual machine.
> All cloud compute today runs on **Google Colab** (using your Google AI Pro `200.00 CU/month` allowance).
> GCP services (Compute Engine Spot VM, Cloud Storage, Vertex AI) are optional future extensions documented in Section 10.

---

## 2. Execution Topology (What Runs Locally vs. on Colab)

Running OpenBot with `colab-mcp` and `google-colab-cli` is a **hybrid topology** (local control plane, cloud compute plane).

| Component | Execution Location | Local Host RAM Impact |
| :--- | :--- | :--- |
| OpenBot Desktop GUI (`0.95.0`) | Local host (`MemoryHigh=9G`, `MemoryMax=11G` cgroup) | Medium-high (shared with `scale-idr`) |
| `agy` agent processes (`@orchestrator`, `@ds`, `@swe`) | Local host (LLM inference runs on Google servers) | Low-medium |
| MCP servers (`colab-mcp`, `second-brain`), Git, `verify-hygiene.sh` | Local host | Very low |
| Markdown/config edits (`AGENTS.md`, `docs/*`, `handoff/*`) | Local host | Negligible |
| Python scripts, dataset downloads, EDA, modeling, OCR | **Google Colab** (`colab-mcp` or `colab run` / `colab exec`) | **Zero local compute load** |

Do NOT attempt to host OpenBot Desktop or persistent `agy` agents inside Google Colab.
Colab runtimes are ephemeral (maximum 24-hour sessions) and are not licensed for persistent background agent hosting.

---

## 3. Dual Colab Channels (`colab-mcp` vs. `google-colab-cli`)

Choose the channel that matches the task.

| Channel | Best For | Auth Mechanism | Session Lifecycle |
| :--- | :--- | :--- | :--- |
| **`colab-mcp`** (MCP server in OpenBot `agy`) | Interactive notebook editing, cell-by-cell EDA, live visual progress inside a browser tab. | Calls `open_colab_browser_connection`, starts a local authenticated WebSocket proxy, and unlocks notebook tools via `tools/list_changed` after browser approval. | Active while the paired browser tab stays open. |
| **`google-colab-cli`** (`colab run`, `colab exec`, `colab ssh`) | Reproducible headless script runs, batch data acquisition, automated tests, and deterministic pipelines. | OAuth2 token stored in Linux Secret Service keyring (`service=google-colab-cli`, `username=oauth_token`). | Ephemeral: `colab run` provisions a VM, executes the script, pulls outputs, and releases the VM. |

### `colab-mcp` Handshake Flow

```mermaid
flowchart LR
    A["@ds in OpenBot"] --> B["open_colab_browser_connection"]
    B --> C["Local WebSocket proxy + token"]
    C --> D["User approves Colab tab in browser"]
    D --> E["tools/list_changed unlocks notebook tools"]
    E --> F["@ds edits and runs cells on Colab kernel"]
```

---

## 4. OpenBot Sandbox Wiring & Authentication

OpenBot launches through `~/Projects/github/npcmaul/agent-stack/adapters/agy-openbot/openbot-sandbox`, which isolates `HOME` to `~/Work/openbot-sandbox/home` while inheriting host `PATH` and `DBUS_SESSION_BUS_ADDRESS`.

- **Shared binaries:** `$HOME/.local/bin/colab` and `$HOME/.local/bin/colab-mcp` are already on OpenBot's `PATH`.
- **Sandbox MCP registry:** `~/Work/openbot-sandbox/home/.gemini/config/mcp_config.json` enables `colab-mcp` and `second-brain`.
- **Zero secret duplication:** Because `google-colab-cli` stores its OAuth token in the desktop keyring over D-Bus, OpenBot reads the active session directly without copying token files into the sandbox.
- **Activation requirement:** Restart OpenBot once after adding `colab-mcp` to `mcp_config.json` so OpenBot's `agy` sessions load the server on startup.
- **Shared host envelope:** This channel shares the same OpenBot cgroup (`MemoryHigh=9G`, `MemoryMax=11G`) as `scale-idr`. Check host RAM with `resource-guard.sh` before spawning extra workers.

Never print, copy, or commit token files, `.env` files, private keys, or `openbot.db`.

---

## 5. Hard Offload Protocol & Anti-Leakage Rules

In long conversations, LLM agents with shell access can drift and execute heavy Python locally on the 15 GiB laptop ("Local Execution Leak").
Enforce these rules on every slice:

1. **No local heavy execution:** `@ds` must run dataset downloads, pandas/polars processing, modeling, simulations, and OCR on Google Colab via `colab-mcp` or `colab run` / `colab exec`.
2. **Local shell allowlist:** Local commands are restricted to Git, file inspection/edits, `verify-hygiene.sh`, `resource-guard.sh`, and `colab` CLI calls.
3. **Mandatory proof receipt (`data/colab_runs/`):** Run CLI scripts through `bash scripts/run_on_colab.sh <script.py> [args...]` instead of calling raw `colab run` or local `python3`. The wrapper executes on Colab, checks `Active assignments` cleanup, and writes a SHA-256 JSON receipt to `data/colab_runs/`. For interactive `colab-mcp` runs tied to a `scripts/*.py` file, save a matching `runner: "colab-mcp"` receipt.
4. **Deterministic gate (`pytest` + `handoff/REVIEW.md`):** `tests/test_colab_proof.py` calls `scripts/verify_colab_proof.py` during `@ds`'s standard `pytest` gate and fails closed on missing receipts, non-Colab runners, SHA-256 mismatches, non-zero exit codes, or `active_assignments_after != 0`. `@orchestrator` verifies `python3 scripts/verify_colab_proof.py` returns `PASS` during review.

---

## 6. Compute Unit Budget, GPU Rules & ToS Circuit Breaker

Your Google AI Pro plan includes **200.00 Compute Units (CU) per month**.

- **Default to CPU runtimes:** Macro econometrics, tabular EDA, API fetches, and small-to-medium statistical models run in seconds on Colab CPU at minimal CU burn.
- **Reserve GPU for justified workloads:** Request `--gpu T4` or `--gpu L4` only for workloads that genuinely need VRAM (such as bulk OCR, large embeddings, or GPU-accelerated training).
- **Mandatory cleanup:** Run `colab stop --all` at the end of every CLI compute session and verify `Active assignments: 0` with `colab usage`.
- **Hard ToS circuit breaker:** Google Colab abuse detectors flag aggressive automated retries. On any allocation failure (`HTTP 503`, capacity rejection, or `outcome: 5`), stop immediately without blind retry loops and report the raw error.
- **Session limit:** Colab runtimes have a maximum lifetime (up to 24 hours) and ephemeral local disk. Persist outputs out of `/content` before ending a session.

---

## 7. Progress Visibility & Google Drive Sync

GitHub and `notebooks/id_macrofinancial_regimes.ipynb` are the automated single source of truth for progress tracking.

### How Progress Flows

```mermaid
flowchart LR
    A["OpenBot (@orchestrator <-> @ds)"] --> B["scripts/ + notebooks/ + data/MANIFEST.json"]
    B --> C["GitHub feature branch -> PR -> main"]
    C --> D["Open In Colab badge (browser)"]
    D -.-> E["Optional manual Drive copy/mount"]
```

- **Automated path (zero blocking):** `@ds` updates `scripts/`, `notebooks/id_macrofinancial_regimes.ipynb` (executed top-to-bottom on Colab CPU via `scripts/run_s12b_notebook.py`), and `data/MANIFEST.json`, then pushes a feature branch to GitHub.
- **Viewing in Google Colab:** Open the **Open In Colab** badge from `README.md` or GitHub. Because `npcmaul/id-macrofinancial-regimes` is private, enable **Include private repos** in Colab's GitHub OAuth prompt.
- **Google Drive limitation:** Calling `drive.mount('/content/drive')` inside headless `colab run` or unattended MCP execution blocks on interactive browser OAuth and fails; the repository notebook contains zero `drive.mount()` calls.
- **Supported Drive option:** In the Colab browser tab, choose **File -> Save a copy in Drive** after opening the notebook from GitHub (or run an interactive Drive mount manually in a personal browser copy, never committed to the repo).

Do NOT embed blocking `drive.mount()` calls in scripts executed via `colab run`.

---

## 8. Data Lineage & Reproducibility Contract

Follow `ds-repro-guard` and `ds-experiment-loop` for all quantitative work:

- **Raw dataset lineage:** Record every acquired dataset in `data/MANIFEST.json` with source URL, access date, reference period, row/column count, and SHA-256 checksum.
- **Large binary hygiene:** Keep large raw binaries (`*.parquet`, `*.zip`, `*.xlsx`, `*.pdf`) out of Git (enforced by `.gitignore`); commit reproducible fetch scripts, checksums, and compact audit outputs.
- **Zero leakage:** Split data before fitting any scaler, imputer, encoder, or feature selector.
- **Reproducibility proof:** Pin random seeds and confirm bit-identical summary output hashes across repeated runs when claiming verified results.
- **No fabricated numbers:** Never record metrics or coverage claims unless produced by an executed run.

---

## 9. Standard `agent-stack` v3.1 Workflow, Branching & Commit Rules

This repository follows the exact `agent-stack` v3.1 workflow used by `scale-idr`, with no extra prompt layers.

- **Single channel (`@orchestrator` lead):** Address all requests to `@orchestrator`. `@orchestrator` dispatches one Layer 2 bot per turn (`@ds` for data/modeling, `@swe` later for software product deployment).
- **Branch discipline:** Never push feature work directly to `main`. Use descriptive branches (`feat/<slice>`, `fix/<slug>`, `docs/<slug>`, `chore/<slug>`), open a PR, and squash-merge after review.
- **Commit message format (refined emoji + ASD-STE100):**
  - Format: `<emoji> <type>(<scope>): <concise imperative action + purpose>`
  - Keep subject `<= 72` characters when practical, active imperative verbs, zero agent names, and zero `Co-Authored-By` trailers.
  - Approved emoji palette:
    - `💠 feat` - new capability
    - `🔧 fix` - root-cause bug fix
    - `📐 refactor` - structure cleanup
    - `🎨 ui` - layout or visual polish
    - `📄 docs` - specs, docs, or technical memory
    - `🧪 test` - tests or verification
    - `🛡️ security` - privacy, hygiene, or guardrails
    - `⚡ perf` - latency or RAM optimization
    - `⚙️ chore` - CI, tooling, or dependencies
- **Pre-handoff gate:** Every branch must pass `bash ~/Projects/github/npcmaul/agent-stack/scripts/verify-hygiene.sh --base origin/main .` (`6/6` checks: whitespace, sensitive files, anti-cheating, lint suppressions, raw secrets, privacy/plain-dash hygiene).
- **Plain dashes & privacy:** Use plain `-` (never em or en dashes) and never commit `/home/<user>` paths (use `~` or `$HOME`).

---

## 10. Optional Future Path: Google Cloud Platform (GCP)

GCP is **not active** today and is not required until a concrete bottleneck appears (such as persistent Docker/Postgres services, scheduled cloud pipelines, multi-GB durable object storage, or Vertex AI API overflow).

If you decide to enable GCP later using the Google Developer Program `$10/month` credit:

1. Create a GCP project and link an active Cloud Billing account (requires a valid payment card) with auto-apply enabled for the monthly developer credit.
2. Install `gcloud` CLI and authenticate inside your chosen environment (never commit service account keys).
3. If provisioning a Compute Engine Spot VM (for example `e2-standard-4`), size the boot disk conservatively (`30 GB pd-standard` to avoid losing `$6/month` to an idle `50 GB pd-balanced` disk), avoid unused static external IPs, set a budget alert, and install an idle auto-shutdown script (alerts only send emails and do not stop VMs).
4. Update `AGENTS.md` Section 4 and this document in a separate PR before allowing agents to invoke `gcloud`.

---

## 11. Operational Quick Reference & Troubleshooting

### Routine Commands

```bash
# Check Colab compute-unit balance and active VMs
colab usage

# Stop all active CLI Colab runtimes (run after every CLI session)
colab stop --all

# Run a Python script on an ephemeral Colab CPU VM with SHA-256 proof receipt
bash scripts/run_on_colab.sh scripts/<script_name>.py

# Verify Colab proof gate and full test suite
python3 scripts/verify_colab_proof.py && pytest -q --tb=short

# Check local workstation RAM/swap envelope before parallel OpenBot work
bash ~/Projects/github/npcmaul/agent-stack/scripts/resource-guard.sh --json

# Run full repository hygiene gate against origin/main
bash ~/Projects/github/npcmaul/agent-stack/scripts/verify-hygiene.sh --base origin/main .
```

### Common Failure Modes

| Symptom | Root Cause | Action |
| :--- | :--- | :--- |
| `colab-mcp` tools missing in OpenBot | OpenBot was not restarted after editing `mcp_config.json`. | Restart OpenBot via `openbot-sandbox`. |
| `colab-mcp` only exposes `open_colab_browser_connection` | Browser handshake not completed yet. | Invoke the tool and approve the pairing prompt in the opened Colab browser tab. |
| Script hangs inside `colab run` | Interactive `drive.mount()` or input prompt inside headless code. | Remove `drive.mount()` from CLI scripts; sync artifacts via Git/manifest or manual browser cell. |
| Colab returns `HTTP 503` or `outcome: 5` | Capacity limit or allocation rejection. | Stop immediately (zero retries) to avoid triggering Colab abuse blocks; retry manually later. |
| `pre-commit` fails on non-plain dash or home path | Em/en dash in `.md` or hardcoded `/home/<user>` path. | Replace dashes with `-` and paths with `~` or `$HOME`. |
| `pre-push` blocks push to `main` | Managed branch protection hook. | Push a feature/docs branch (`feat/<slice>`, `docs/<slug>`) and open a PR. |
| `Active assignments` > 0 after work | CLI session was not released. | Run `colab stop --all` and re-check `colab usage`. |
