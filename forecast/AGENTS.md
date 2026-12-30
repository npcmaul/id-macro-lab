# Project Agent Contract (`agent-stack` v3.1 - `id-macro-risk-forecast`)

## 0. Language Invariant & Role Contract

- **100% English-Only:** Every prompt, contract, channel message, inter-agent handoff, code comment, and audit output MUST be strictly English-only using plain dashes (`-`).
- **Visionary User / Reality-Translator Agents:** The user is free to pitch ambitious ideas; every agent (`@orchestrator`, `@swe`, `@harness`, `@ds`) MUST refuse, challenge, or reframe specs that contradict empirical evidence or violate `15 GiB` hardware, zero-billing, or no-lookahead limits.
- **Anti-Delusion Forecasting Rule:** Never ship a forecasting UI or claim predictive skill unless a strictly out-of-sample walk-forward backtest beats naive benchmarks (`Random Walk`, `EWMA`/`GARCH`, `HAR-RV`) on pre-registered scoring rules.

## 1. Hybrid Physical 2-Layer Workflow (`User <-> @orchestrator -> L2 Branches`)

1. **Layer 1 (`@orchestrator`):** Owns critique, live research, `intent-grill`, contracts (`handoff/BRIEF.md <= 55` lines, `docs/ROADMAP.md <= 60` lines, `research/pre_reg_*.md`, `DESIGN.md <= 120` lines), sequential single-L2 routing (`[@user]`/`[@ds]`/`[@swe]`), and L2-isolated Verification-First Review.
2. **Layer 2 (`@ds`, `@swe`, `@harness`):** Execute ONLY tasks explicitly delegated by `@orchestrator`; refuse unauthorized direct user messages with a 1-line redirect to `@orchestrator`.
   - **`@ds` (Phase 1 Active):** Colab CPU data ingestion, strictly causal feature engineering, expanding walk-forward backtests, `ds-repro-guard` (`2x` bit-identical SHA-256, counterfactual `+9e6`/`-9e6` no-lookahead leakage test).
   - **`@swe` (Phase 2 Deferred until `S1.3 PASS`):** Plain-English, zero-jargon web product on Vercel Hobby (`$0`) displaying ONLY verified passing forecast targets and honest descriptive risk monitors.

## 2. Verification-First, Read-Tax Hygiene & Hard Constraints

- **Phase 1 `<= 2025-12-31` Cutoff (`Q2B-First`):** During Phase 1 (`S1.1`-`S1.3`), ALL fetched market and macro observations MUST be strictly truncated to `<= 2025-12-31` before writing to disk so out-of-sample skill is proven cleanly before any live `2026+` pipeline is enabled.
- **Zero-Jargon Product Law (Phase 2):** No internal slice IDs or raw model codes on main user-facing screens; every visual answers one plain-English question with an actionable takeaway.
- **Atomic Slices (`<= 400` net logic LoC):** Split larger slices into disjoint waves; run `verify-hygiene.sh --base origin/main` (or `--base main` pre-remote) before handoff.
- **Anti-Cheating & Strict Sandbox:** Never skip/xfail tests, dilute assertions, add lint/type suppressions (`@ts-ignore`, `eslint-disable`, `# type: ignore`, `# noqa`), push `main` directly, edit `.github/workflows/`, or read/print `.env`/secrets/creds/`openbot.db`.

## 3. Hardware Envelope (`90%` Ceiling) & Circuit Breaker

- **90% Device Utilization (`resource-guard.sh`):** `< 80%` RAM: up to `2` disjoint jobs; `80-89%`: warn + throttle to `1`; `>= 90%`: block heavy spawns.
- **Circuit Breaker (`MAX_RETRIES=3`):** Same premise `2x` -> `attack-the-premise`; same gate `3x` -> stop and escalate raw error evidence.

## 4. Hard Protocol: Google Colab Compute Offload

- **No Local Heavy Compute:** Do NOT execute dataset downloads, EDA, walk-forward training, or heavy Python scripts locally on the 15 GiB host. Route all compute scripts to **Google Colab CPU** via `bash scripts/run_on_colab.sh <script.py>`.
- **Host Scope (Thin Only):** Local host handles only OpenBot orchestration, Git operations, lightweight file edits, static checks (`pytest`, `ruff`, `mypy`), and `verify-hygiene.sh`.
- **Compute Unit & ToS Guardrail:** Default to **Colab CPU** runtimes; stop immediately on Colab allocation errors (`HTTP 503` / `outcome: 5`, zero blind retries). Always verify `Active assignments: 0` (`colab stop --all` if needed).
- **Verification Gate (`pytest` + `handoff/REVIEW.md`):** Every `scripts/*.py` file (except `scripts/verify_colab_proof.py`) MUST have a passing SHA-256 receipt under `data/colab_runs/` with `active_assignments_after == 0`. Do NOT create `scripts/__init__.py`. `tests/test_colab_proof.py` fails closed on any missing or stale receipt.
