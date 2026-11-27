from decimal import Decimal


def convert(amount: Decimal, from_currency: str, to_currency: str) -> Decimal:
    """Future extension point for exchange-rate conversion."""
    raise NotImplementedError("Currency conversion is not part of this MVP.")
