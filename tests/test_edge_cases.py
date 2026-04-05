import pytest
from wolof_numbers import parse_number, UnsupportedNumeralForm


def test_ordinal_raises() -> None:
    with pytest.raises(UnsupportedNumeralForm) as exc_info:
        parse_number("ñaaréél")
    assert exc_info.value.kind == "ordinal"


def test_fraction_raises() -> None:
    with pytest.raises(UnsupportedNumeralForm) as exc_info:
        parse_number("genn ci ñaar")
    assert exc_info.value.kind == "fraction"


def test_loanword_raises() -> None:
    with pytest.raises(UnsupportedNumeralForm) as exc_info:
        parse_number("alfu")
    assert exc_info.value.kind == "loanword"
