"""Единое правило сохранения показаний в целых граммах."""
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation


def rounded_grams(value: str | float) -> int:
    try:
        number = Decimal(str(value).replace(",", "."))
        if not number.is_finite() or number < 0:
            raise ValueError("Ожидается неотрицательный вес")
        return int(number.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except InvalidOperation as error:
        raise ValueError("Некорректный вес") from error
