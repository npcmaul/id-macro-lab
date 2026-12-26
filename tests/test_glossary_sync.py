"""Read-only drift-guard tests keeping docs/GLOSSARY.md synced with code and enums."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[1]
GLOSSARY_PATH = REPO_ROOT / "docs" / "GLOSSARY.md"
TABLE_HEADER = (
    "| Term / Alias | Plain-English Definition | Repo Anchor | Misuse Guard (Does NOT Mean) |"
)
MIN_LINES = 180
MAX_LINES = 380

EXTRA_REQUIRED_TOKENS = (
    "triwulan",
    "tanda",
    "bobot",
    "rata_rata",
    "simpangan_baku",
    "sampel_parameter",
    "indeks-1.0",
    "sepakat",
    "diperdebatkan",
    "kunci.json",
    "skripsi",
    "tesis",
    "K01-K22",
    "K1-K6",
    "S01-S38",
    "S1.1-S2.1",
    "C1-C8",
    "B01-B17",
    "A01-A32",
    "P01-P34",
    "B09",
    "P34",
    "A15",
    "A25",
    "A28",
    "A29",
    "zscore_standardization_scope",
    "no_lookahead_guard",
    "used_in_s11_numeric_core",
    "numeric_series_ends_le_2025",
    "contains_2026_metadata",
)

NEGATIVE_GUARD_PHRASES = (
    "financial-stress",
    "p-value",
    "inter-coder",
    "real-time",
)


def _load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def collect_required_tokens(core: ModuleType, parity: ModuleType) -> set[str]:
    """Collect every canonical symbol, raw bilingual enum, and namespace ID to verify."""
    tokens: set[str] = set(EXTRA_REQUIRED_TOKENS)
    for attr in ("IDX_COLS", "REC_COLS", "GAP_COLS", "INDS", "RATES", "CREDITS", "SHOCKS"):
        seq: object = getattr(core, attr)
        assert isinstance(seq, (list, tuple)), f"Expected sequence for core.{attr}"
        for item in seq:
            tokens.add(str(item))

    for attr in (
        "STATUS_MAP",
        "VERDICT_MAP",
        "RATE_ID_MAP",
        "CREDIT_ID_MAP",
        "SERIES_ID_MAP",
        "DIR_MAP",
        "YNU_MAP",
        "BOOL_MAP",
    ):
        mapping: object = getattr(parity, attr)
        assert isinstance(mapping, dict), f"Expected dict for parity.{attr}"
        for key, val in mapping.items():
            if str(key):
                tokens.add(str(key))
            if str(val):
                tokens.add(str(val))
    return tokens


def validate_glossary_text(text: str, required_tokens: set[str]) -> list[str]:
    """Validate budget, dash hygiene, 4-context headers, backticked tokens, and guards."""
    errors: list[str] = []
    line_count = len(text.splitlines())
    if not (MIN_LINES <= line_count <= MAX_LINES):
        errors.append(
            f"Glossary line count {line_count} outside allowed range [{MIN_LINES}, {MAX_LINES}]"
        )
    if "\u2014" in text or "\u2013" in text:
        errors.append("Glossary contains non-plain em or en dash")

    header_count = text.count(TABLE_HEADER)
    if header_count < 4:
        errors.append(f"Expected 4 bounded-context 4-column tables, found {header_count}")

    missing = sorted(tok for tok in required_tokens if f"`{tok}`" not in text)
    if missing:
        errors.append(f"Missing backticked glossary tokens ({len(missing)}): {', '.join(missing)}")

    lower_text = text.lower()
    missing_guards = [phrase for phrase in NEGATIVE_GUARD_PHRASES if phrase not in lower_text]
    if missing_guards:
        errors.append(f"Missing negative-definition guard phrases: {', '.join(missing_guards)}")

    return errors


def test_glossary_stays_synced_with_canonical_core_and_parity_maps() -> None:
    """Fail if docs/GLOSSARY.md drifts from canonical columns, enums, IDs, or guards."""
    assert GLOSSARY_PATH.is_file(), f"Missing {GLOSSARY_PATH}"
    core = _load_module("run_canonical_core", REPO_ROOT / "scripts" / "run_canonical_core.py")
    parity = _load_module("test_canonical_parity", REPO_ROOT / "tests" / "test_canonical_parity.py")
    tokens = collect_required_tokens(core, parity)
    text = GLOSSARY_PATH.read_text(encoding="utf-8")
    errors = validate_glossary_text(text, tokens)
    assert errors == [], "Glossary drift detected:\n- " + "\n- ".join(errors)


def test_glossary_validator_catches_missing_tokens_dash_and_budget_drift() -> None:
    """Prove the drift validator fails loudly on missing tokens, dashes, and line drift."""
    core = _load_module("run_canonical_core", REPO_ROOT / "scripts" / "run_canonical_core.py")
    parity = _load_module("test_canonical_parity", REPO_ROOT / "tests" / "test_canonical_parity.py")
    tokens = collect_required_tokens(core, parity)
    text = GLOSSARY_PATH.read_text(encoding="utf-8")

    missing_err = validate_glossary_text(text, tokens | {"__unmapped_future_column__"})
    assert any("__unmapped_future_column__" in err for err in missing_err)

    dash_err = validate_glossary_text(text + "\nBad \u2014 dash\n", tokens)
    assert any("non-plain em or en dash" in err for err in dash_err)

    short_err = validate_glossary_text(TABLE_HEADER + "\n", tokens)
    assert any("outside allowed range" in err for err in short_err)
    assert any("4 bounded-context" in err for err in short_err)
    assert any("negative-definition guard phrases" in err for err in short_err)
