# Project Agent Contract (`agent-stack` v3.1 - Seamless Single-Channel 2-Layer)

## 0. Language Invariant & Role Contract

- **100% English-Only:** Every prompt, contract, channel message, inter-agent handoff, and audit output MUST be strictly English-only using plain dashes (`-`).
- **Visionary User / Reality-Translator Agents:** The user is free to pitch raw or ambitious ideas; every agent (`@orchestrator`, `@swe`, `@harness`, `@ds`) MUST refuse, challenge, or reframe specs that contradict the outcome or violate `15 GiB` hardware, economic, or technical limits.
- **Validate-First Auto-Pipeline:** On an empty workspace (`! -f handoff/BRIEF.md`) or major new raw idea, `@orchestrator` runs Dunning-Kruger critique + live external/technical research + `intent-grill` BEFORE running `scripts/init-workspace.sh <dir> --stack <stack> --init-git`; killed ideas leave `0` files on disk.

## 1. Hybrid Physical 2-Layer Workflow (`User <-> @orchestrator -> L2 Branches`)

1. **Layer 1 (`@orchestrator`, `gemini-4-neon-xhigh` - Sole User Contact & Verification Gate):**
   - Owns critique, live research, `intent-grill` (`read_file ~/.agents/skills/{reframe,sharpen}/SKILL.md`), auto-scaffolding, contracts (`DESIGN.md`, `handoff/BRIEF.md <= 55` lines, `docs/ROADMAP.md <= 60` lines), sequential single-L2 routing (line-1 header `[@user]`/`[@swe]`/`[@harness]`/`[@ds]`), and L2-Isolated Verification-First Review (escalating Tier 2 via headless `agy -p` and Tier 3 via cross-vendor CLI in a detached worktree).
   - Communicates with Executive Presence: Headline First, Story Before Specs, probabilities/data over hedging, plain dashes only.
2. **Layer 2 (Autonomous Domain Branches on `gemini-pro-orchestrator` / `Orchestrator (Carbon)` - Direct Single-Context Default):**
   - Execute ONLY tasks explicitly delegated by `@orchestrator`; refuse unauthorized direct user messages with a 1-line redirect to `@orchestrator` (soft guard).
   - **`@swe` (`45%`):** Full-stack engineering + `DESIGN.md` + phase-gated `taste-frontend` (landing/hero) OR `impeccable-product` (complex apps/dashboards) -> `motion-craft` -> `browser-verify-cli` (`agent-browser` break-testing).
   - **`@harness` (`35%`):** Deterministic-before-LLM loops, `memory-reliability` (bi-temporal trust, dependency invalidation, SHA-256 anti-echo), `Promptfoo`/`Inspect AI` golden evals, `mcp-builder` (`< 25` tools), `skill-creator`.
   - **`@ds` (`20%`):** Local-first `uv` + DuckDB/`marimo`/MLflow, DS-STAR + AIDE tree-search, `ds-repro-guard` (split-first zero leakage, 2x bit-identical SHA-256, counterfactual leakage check).
   - Map Cursor idioms via `~/Projects/github/npcmaul/agent-stack/pstack/docs/harness/antigravity.md`.

## 2. Verification-First, Read-Tax Hygiene & Hard Constraints

- **Design Constitution:** Every UI-facing repo MUST maintain root `DESIGN.md` (`<= 120` lines: YAML tokens, Design Genre, Taste Dials, 6 Retention Hooks, edge-state/Undo rules) and read it before generating any screen.
- **Lean Technical Memory:** Keep `docs/ROADMAP.md` (`<= 60` lines) and `docs/FEATURE_MAP.md` indexed; archive `WEEDED` rows out of `handoff/GARDENING_QUEUE.md`; promote recurring patterns (`Count >= 2`) into strict lints/tests.
- **Atomic Slices (`<= 400` net logic LoC):** Split larger vertical slices into disjoint `.a` / `.b` waves; run `scripts/verify-hygiene.sh --base origin/main` before every handoff.
- **Handoff & Review Checklists (Non-Enforced):** `branch-handoff.schema.json` and `review.schema.json` are optional advisory checklists guiding `L2 -> L1` Evidence Bundles and `handoff/REVIEW.md`; they are NOT machine-enforced gates today (log real handoff friction under `[HANDOFF_FRICTION]` in `handoff/GARDENING_QUEUE.md`).
- **Real Automated Gates Today:** OpenBot cgroup (`MemoryHigh=9G`, `MemoryMax=11G`, `TasksMax=768`), `resource-guard.sh` at OpenBot boot, and Git `pre-commit` / `pre-push` hooks -> `scripts/verify-hygiene.sh`. Everything else (inter-bot `resource-guard.sh`, handoff completeness, `REVIEW.md`) depends on LLM prompt adherence + human Touchpoint 2 live smoke.

## 3. Hardware Envelope (`90%` Ceiling With Warnings) & Guardrails

- **90% Device Utilization (`resource-guard.sh`):** `< 80%` RAM (`< 12.2 GiB`): up to `2` concurrent disjoint L2 bots or subagents; `80-89%`: emit warning and throttle to `1`; `>= 90%` (`>= 13.8 GiB`): block heavy spawns to protect Omarchy/Hyprland.
- **Circuit Breaker (`MAX_RETRIES=3`):** Same premise `2x` -> `attack-the-premise`; same gate `3x` -> stop and escalate raw error evidence.
- **Anti-Cheating & Strict Sandbox:** Never skip/xfail tests, dilute assertions, add lint/type suppressions (`@ts-ignore`, `eslint-disable`, `# type: ignore`, `# noqa`), push `main` directly, edit `.github/workflows/`, or read/print `.env`/secrets/creds/`openbot.db`.

## 4. Add-On Protocol: Autonomous Deep Research & Colab Offload

- **Scope & Inheritance:** Extends `agent-stack` v3.1 strictly inside this project repository without modifying global rules or `~/Projects/github/npcmaul/agent-stack`.
- **Bilingual Boundary Override:**
  - Control plane (channel messages, `handoff/*`, `docs/ROADMAP.md`, `docs/FEATURE_MAP.md`, PRs, commits) remains 100% English-only with plain dashes (`-`).
  - Research artifacts under `research/` MUST be written in Bahasa Indonesia (ASD-STE100 style, English technical terms allowed) using plain dashes (`-`) only so `verify-hygiene.sh` passes.
- **Role Split (`@orchestrator` <-> `@ds` Only):**
  - `@orchestrator` owns research charter, historical policy chronology, literature synthesis, claim-level grounding audit, decision log (`research/DECISION_LOG.md`), and Wave-gated Verification-First Review (`handoff/REVIEW.md`).
  - `@ds` owns programmatic data acquisition (World Bank, IMF, BIS, ADB, FRED, BI/BPS/OJK), SHA-256 raw dataset lineage (`data/MANIFEST.json`), missingness/frequency/coverage audits, quantitative regime modeling, falsification/robustness scripts, and reproducible `uv` packages.
- **Colab Offload Guardrail (`google-colab-cli` & `colab-mcp`):**
  - `@ds` executes heavy Python, data downloads, and modeling on **Colab CPU** via `colab-mcp` or `colab run` to protect the 15 GiB laptop envelope; reserve GPU (`--gpu T4`/`L4`) strictly for bulk historical PDF OCR.
  - Hard circuit breaker: stop immediately on Colab allocation errors (`HTTP 503` / `outcome: 5`, zero blind retry loops) and run `colab stop --all` at wave end to preserve the 200.00 CU/month balance.
  - Sync artifacts via Git + SHA-256 manifests (`data/MANIFEST.json`), never blocking interactive `drive.mount()`.
  - Google Cloud Compute Engine / Vertex AI is NOT provisioned in this workspace; do not invoke `gcloud` unless the user explicitly enables GCP billing.
- **Evidence & Epistemic Floor:** Follow `docs/RESEARCH_SPEC.md` Sections 6, 15, 16, and 20 strictly. Unverified datasets or claims MUST be marked `Belum dapat diverifikasi berdasarkan sumber yang tersedia.`
- **Wave-Gated Execution (4 Sequential Feature Branches):**
  - Wave 1 (`feat/wave-1-data-audit`): Artifacts 7, 8, 9 + real raw API fetch & SHA-256 manifest (`@ds` -> `@orchestrator` audit -> merge to `main`).
  - Wave 2 (`feat/wave-2-policy-corpus`): Artifacts 4, 5, 6 (`@orchestrator` + `@ds` schema validation -> merge to `main`).
  - Wave 3 (`feat/wave-3-design-method`): Artifacts 1, 2, 3, 10, 13 locked strictly to Wave 1-2 verified data (`@orchestrator` + `@ds` baseline protocol -> merge to `main`).
  - Wave 4 (`feat/wave-4-redteam-decision`): Fresh-context Tier 2/3 adversarial Red Team (`handoff/FALSIFICATION_BRIEF.md`) -> Artifacts 11, 12, 14, 15 (`GO` / `CONDITIONAL GO` / `NO-GO`).
