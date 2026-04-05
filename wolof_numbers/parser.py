"""Recursive-descent Wolof cardinal numeral parser."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from wolof_numbers.models import (
    AmbiguityError,
    ParseResult,
    UnsupportedNumeralForm,
)
from wolof_numbers.normalizer import normalize

_DATA_DIR = Path(__file__).parent / "data"

# Load lexicon
_lex = yaml.safe_load((_DATA_DIR / "lexicon.yaml").read_text(encoding="utf-8"))
ONES: dict[str, int] = dict(_lex["ones"])  # canonical: int
MULTIPLIERS: dict[str, int] = dict(_lex["multipliers"])  # fukk/téeméer/junni
CONNECTOR: str = _lex["connector"]  # "ak"

# Known Arabic loanwords rejected in v0.1.0
LOANWORDS = {"alfu", "alfii"}

# Ordinal suffix detection: -éél, -eel, -réél
_ORDINAL_RE = re.compile(r".+(réél|éél|eel)$", re.IGNORECASE)
# Fraction particle: "ci" between numbers ("genn ci ñaar" = 1/2)
_FRACTION_RE = re.compile(r"\bci\b", re.IGNORECASE)


def _tokenize(text: str) -> list[str]:
    """Split normalized text into token stream, preserving compound-hyphens as joined tokens."""
    # Whitespace-separated; hyphenated compounds kept intact for lexicon lookup
    return [t for t in re.split(r"\s+", text.strip()) if t]


def _lookup_atomic(token: str) -> int | None:
    """Look up a single token in ONES or MULTIPLIERS."""
    if token in ONES:
        return ONES[token]
    if token in MULTIPLIERS:
        return MULTIPLIERS[token]
    return None


def _parse_atom(token: str) -> int | None:
    """Parse an atomic token or hyphenated compound of ones/multipliers.

    Handles: 'ñaar' -> 2, 'juróom-benn' -> 6, 'ñaar-fukk' -> 20,
             'juróom-benn-fukk' -> 60.
    """
    direct = _lookup_atomic(token)
    if direct is not None:
        return direct
    # Hyphenated compound — split and compose
    if "-" in token:
        parts = token.split("-")
        # pattern: <ones> 'fukk' → ones*10;
        # pattern: juróom-<1-4> → 5+digit (6-9 already in ONES so direct match above);
        # pattern: <ones>-fukk → ones*10;
        # pattern: juróom-benn-fukk → 6*10=60
        if parts[-1] in MULTIPLIERS:
            multiplier = MULTIPLIERS[parts[-1]]
            head = "-".join(parts[:-1])
            head_val = _parse_atom(head)
            if head_val is not None:
                return head_val * multiplier
        # juróom-<digit> composition (already stored in ONES but fall-through safety)
        if parts[0] == "juróom" and len(parts) == 2:
            tail = _lookup_atomic(parts[1])
            if tail is not None and 1 <= tail <= 4:
                return 5 + tail
    return None


def _parse_tokens(tokens: list[str]) -> int | None:
    """Compose token stream into integer using Wolof composition rules.

    Grammar (additive + multiplicative):
      <expr>      := <term> (CONNECTOR <expr>)?
      <term>      := <atom> (<multiplier>)?  |  <atom> <multiplier> <...>
      <atom>      := ones | hyphenated-compound

    Simplified: scan left-to-right, accumulate with implicit multiplication
    when atom precedes a multiplier token, and explicit addition on CONNECTOR.
    """
    if not tokens:
        return None

    total = 0
    pending: int | None = None  # last parsed atom awaiting multiplier or addition
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok == CONNECTOR:
            # flush pending as added term
            if pending is None:
                return None
            total += pending
            pending = None
            i += 1
            continue

        val = _parse_atom(tok)
        if val is None:
            return None

        if pending is None:
            pending = val
        else:
            # Two atoms in sequence. If current is a pure multiplier (fukk/téeméer/junni),
            # multiply pending by it. Otherwise, treat as implicit add (shouldn't happen
            # in well-formed Wolof, but handle gracefully).
            if tok in MULTIPLIERS or val in MULTIPLIERS.values() and val > 1:
                pending = pending * val
            else:
                # implicit addition
                total += pending
                pending = val
        i += 1

    if pending is not None:
        total += pending
    return total if total > 0 else None


def parse_number(text: str) -> ParseResult:
    """Parse a Wolof cardinal numeral string.

    Returns ParseResult with value always populated. Confidence=1.0 when
    exactly one interpretation is possible from the input text.

    Raises:
        UnsupportedNumeralForm: input is an ordinal, fraction, or known loanword.
    """
    if not text or not text.strip():
        raise UnsupportedNumeralForm(kind="ordinal", raw_input=text)

    raw = text
    # Loanword detection BEFORE normalization (loanwords are not in alias table)
    stripped_lower = text.lower().strip()
    if stripped_lower in LOANWORDS or any(tok in LOANWORDS for tok in stripped_lower.split()):
        raise UnsupportedNumeralForm(kind="loanword", raw_input=raw)

    # Fraction detection: "X ci Y" pattern
    if _FRACTION_RE.search(text):
        # "ci" must be between two numeral-like tokens; sanity-check
        raise UnsupportedNumeralForm(kind="fraction", raw_input=raw)

    # Ordinal detection: suffix
    for tok in stripped_lower.split():
        if (
            _ORDINAL_RE.match(tok)
            and tok not in ONES
            and tok not in MULTIPLIERS
            and not any(tok.startswith(o) and len(tok) == len(o) for o in ONES)
        ):
            raise UnsupportedNumeralForm(kind="ordinal", raw_input=raw)

    normalized = normalize(text)
    tokens = _tokenize(normalized)
    value = _parse_tokens(tokens)

    if value is None:
        # Fallback: can't parse — still return a best-effort ParseResult with low
        # confidence and empty alternatives. Downstream HITL handles this.
        return ParseResult(
            value=0,
            confidence=0.0,
            alternatives=[],
            raw_input=raw,
        )

    return ParseResult(
        value=value,
        confidence=1.0,
        alternatives=[],
        raw_input=raw,
    )


# D-B1: parse is an alias of parse_number for the both-paths API
parse = parse_number


def parse_strict(text: str) -> int:
    """Strict-contract parser: returns int, raises on ambiguity or unsupported forms."""
    result = parse_number(text)
    if result.confidence < 1.0 and result.alternatives:
        raise AmbiguityError(raw_input=text, alternatives=result.alternatives)
    if result.confidence == 0.0:
        raise AmbiguityError(raw_input=text, alternatives=[])
    return result.value
