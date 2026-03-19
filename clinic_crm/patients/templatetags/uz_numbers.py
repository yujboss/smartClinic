import re
from decimal import Decimal, ROUND_HALF_UP

from django import template

register = template.Library()


def _format_money_uz(value):
    if value is None:
        return "-"

    try:
        dec = Decimal(str(value)).quantize(Decimal("0.00"), rounding=ROUND_HALF_UP)
    except Exception:
        return str(value)

    s = f"{dec:.2f}"  # e.g. "150000.00"
    int_part, frac_part = s.split(".")

    # Thousands separated by spaces: 150000 -> 150 000
    int_part = re.sub(r"\B(?=(\d{3})+(?!\d))", " ", int_part)

    # Uzbek uses comma as decimal separator
    return f"{int_part},{frac_part}"


@register.filter(name="money_uz")
def money_uz(value):
    return _format_money_uz(value)

