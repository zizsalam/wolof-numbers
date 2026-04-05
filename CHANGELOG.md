# Changelog

All notable changes to `wolof-numbers` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
This project adheres to semantic versioning per the stability note in README.md.

## [0.1.0] - 2026-04-05

### Added
- Recursive-descent cardinal numeral parser, range 1 to 1,000,000,000
- `parse_number(str) -> ParseResult` and `parse_strict(str) -> int` entrypoints
- `parse_currency_amount(str) -> AmountResult` for XOF/FCFA/CFA phrases
- Orthographic alias table (~100 variants) with diacritic-insensitive matching
- Typed Pydantic result models: `ParseResult`, `AmountResult`, `Interpretation`
- Exception hierarchy: `AmbiguityError`, `UnsupportedNumeralForm`
- Code-switched Wolof↔French currency forms (`ñaar mille francs`)

### Known Limitations (v0.2 targets)
- Ordinals (e.g. `ñaaréél`) raise `UnsupportedNumeralForm(kind="ordinal")`
- Fractions (e.g. `genn ci ñaar`) raise `UnsupportedNumeralForm(kind="fraction")`
- Arabic loanwords (e.g. `alfu`) raise `UnsupportedNumeralForm(kind="loanword")`
