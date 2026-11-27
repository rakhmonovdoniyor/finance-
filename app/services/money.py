from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


@dataclass(frozen=True)
class Currency:
    code: str
    symbol: str
    exponent: int


CURRENCIES: dict[str, Currency] = {
    "KRW": Currency("KRW", "₩", 0),
    "USD": Currency("USD", "$", 2),
    "UZS": Currency("UZS", "so'm", 2),
    "EUR": Currency("EUR", "€", 2),
}


class MoneyValidationError(ValueError):
    """Raised when an amount cannot be represented in a supported currency."""


def get_currency(currency: str) -> Currency:
    try:
        return CURRENCIES[currency.upper()]
    except (AttributeError, KeyError) as exc:
        raise MoneyValidationError("Choose a supported currency.") from exc


def to_minor_units(decimal_str: str, currency: str) -> int:
    """Parse a positive decimal amount without ever using binary floating point."""
    currency_info = get_currency(currency)
    try:
        amount = Decimal(decimal_str.strip())
    except (AttributeError, InvalidOperation) as exc:
        raise MoneyValidationError("Enter a valid amount.") from exc

    if not amount.is_finite() or amount <= 0:
        raise MoneyValidationError("Amount must be greater than zero.")

    scale = Decimal(10) ** currency_info.exponent
    minor_amount = amount * scale
    if minor_amount != minor_amount.to_integral_value(rounding=ROUND_HALF_UP):
        label = "whole numbers" if currency_info.exponent == 0 else f"at most {currency_info.exponent} decimal places"
        raise MoneyValidationError(f"{currency_info.code} accepts {label}.")
    return int(minor_amount)


def from_minor_units(minor_units: int, currency: str) -> Decimal:
    currency_info = get_currency(currency)
    return Decimal(minor_units).scaleb(-currency_info.exponent)


def format_money(minor_units: int, currency: str) -> str:
    currency_info = get_currency(currency)
    amount = from_minor_units(minor_units, currency)
    number = f"{amount:,.{currency_info.exponent}f}"
    return f"{currency_info.symbol}{number}" if currency_info.code != "UZS" else f"{number} {currency_info.symbol}"
