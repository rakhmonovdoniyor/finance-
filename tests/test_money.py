from decimal import Decimal

import pytest

from app.services.money import MoneyValidationError, format_money, from_minor_units, to_minor_units


def test_money_converts_supported_currencies_without_float():
    assert to_minor_units("1000", "KRW") == 1000
    assert to_minor_units("12.50", "USD") == 1250
    assert to_minor_units("12.5", "EUR") == 1250
    assert from_minor_units(1250, "USD") == Decimal("12.50")
    assert format_money(1250, "USD") == "$12.50"
    assert format_money(1000, "KRW") == "₩1,000"


@pytest.mark.parametrize("amount,currency", [("12.345", "USD"), ("12.50", "KRW"), ("0", "USD"), ("-5", "EUR"), ("abc", "USD")])
def test_money_rejects_invalid_precision_and_values(amount, currency):
    with pytest.raises(MoneyValidationError):
        to_minor_units(amount, currency)
