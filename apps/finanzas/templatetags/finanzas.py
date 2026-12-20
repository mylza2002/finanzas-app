from django import template

register = template.Library()


@register.filter
def cop(value):
    """Presenta pesos enteros en el formato local, sin conversiones a float."""
    value = int(value or 0)
    sign = "-" if value < 0 else ""
    grouped = f"{abs(value):,}".replace(",", ".")
    return f"{sign}${grouped}"


@register.filter
def get_item(mapping, key):
    return mapping.get(key, [])
