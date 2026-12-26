from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


def format_indian_number(value):
    """Format a number using Indian comma grouping (e.g. 129999 -> 1,29,999)."""
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return str(value)

    negative = dec < 0
    dec = abs(dec)
    quantized = dec.quantize(Decimal('0.01'))
    int_part, dec_part = str(quantized).split('.')

    if len(int_part) > 3:
        last_three = int_part[-3:]
        rest = int_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        formatted_int = ','.join(reversed(groups)) + ',' + last_three
    else:
        formatted_int = int_part

    sign = '-' if negative else ''
    if dec_part == '00':
        return f'{sign}₹{formatted_int}'
    return f'{sign}₹{formatted_int}.{dec_part}'


@register.filter(name='inr')
def inr(value):
    """Django template filter to render prices in Indian Rupee format (₹1,29,999)."""
    return format_indian_number(value)
