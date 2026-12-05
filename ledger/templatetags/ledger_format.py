from django import template

register = template.Library()


@register.filter
def usd(amount):
    sign = "−" if amount < 0 else ""
    return f"{sign}${abs(amount):,.2f}"
