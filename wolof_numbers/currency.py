"""Currency phrase parsing (delegates to parser.py)."""

from __future__ import annotations

from pathlib import Path

import yaml

from wolof_numbers.models import AmountResult
from wolof_numbers.parser import parse_number

_DATA_DIR = Path(__file__).parent / "data"
_CURRENCY_RAW = (
    yaml.safe_load((_DATA_DIR / "currency_aliases.yaml").read_text(encoding="utf-8")) or {}
)

# Flatten: alias_lowercase -> canonical_code
CURRENCY_ALIASES: dict[str, str] = {}
for _code, _variants in _CURRENCY_RAW.items():
    CURRENCY_ALIASES[_code.lower()] = _code
    for _v in _variants or []:
        CURRENCY_ALIASES[str(_v).lower()] = _code

# Longest-first for substring matching
_ALIAS_ORDER = sorted(CURRENCY_ALIASES.keys(), key=len, reverse=True)


def parse_currency_amount(text: str) -> AmountResult:
    """Parse a Wolof/French-code-switched currency phrase.

    Examples:
        "ñaar junni franc CFA" -> AmountResult(amount=2000, currency="XOF")
        "ñaar mille francs"    -> AmountResult(amount=2000, currency="XOF")  (code-switched)
        "ñaar junni fcfa"      -> AmountResult(amount=2000, currency="XOF")
    """
    raw = text
    text_lower = text.lower()

    currency = "XOF"  # default in WAEMU / Senegal context
    numeric_portion = text

    for alias in _ALIAS_ORDER:
        if alias in text_lower:
            currency = CURRENCY_ALIASES[alias]
            # Strip the alias from the numeric portion (case-insensitive)
            idx = text_lower.find(alias)
            numeric_portion = (text[:idx] + text[idx + len(alias) :]).strip()
            break

    number_result = parse_number(numeric_portion.strip())

    return AmountResult(
        amount=number_result.value,
        currency=currency,  # type: ignore[arg-type]
        confidence=number_result.confidence,
        alternatives=number_result.alternatives,
        raw_input=raw,
    )
