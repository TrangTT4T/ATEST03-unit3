from decimal import Decimal

import pytest

from framework.domain import Money


@pytest.mark.parametrize(
    ("text", "expected"),
    [("$29.99", "29.99"), ("$1,055.50", "1055.50"), (" $9.99 ", "9.99"), ("Item total: $37.98", "37.98")],
)
def test_parse_reads_the_amount(text: str, expected: str) -> None:
    assert Money.parse(text) == Money(Decimal(expected))


def test_parse_rejects_text_without_digits() -> None:
    with pytest.raises(ValueError, match="no amount"):
        Money.parse("Add to cart")


def test_percent_rounds_to_the_cent() -> None:
    assert Money(Decimal("37.98")).percent(8) == Money(Decimal("3.04"))
    assert Money(Decimal("29.99")).percent(Decimal(8)) == Money(Decimal("2.40"))


def test_arithmetic_is_exact() -> None:
    assert Money(Decimal("0.10")) + Money(Decimal("0.20")) == Money(Decimal("0.30"))
    assert Money(Decimal("39.99")) * 3 == Money(Decimal("119.97"))
    assert 2 * Money(Decimal("29.99")) == Money(Decimal("59.98"))


def test_currencies_do_not_mix() -> None:
    with pytest.raises(ValueError, match="cannot combine"):
        _ = Money(Decimal(1), "GBP") + Money(Decimal(1), "USD")


def test_str_uses_the_currency_symbol() -> None:
    assert str(Money(Decimal("29.99"))) == "$29.99"
    assert str(Money(Decimal("55"), "GBP")) == "£55.00"
    assert str(Money(Decimal("5"), "JPY")) == "5.00 JPY"
