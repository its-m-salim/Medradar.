from datetime import timedelta

from django import template
from django.utils import timezone

register = template.Library()

STALE_DAYS = 3  # через сколько дней остаток считается «давно не обновлялось»


@register.filter
def status_label(code):
    """Название статуса брони по коду (нужно для строк-словарей из .values())."""
    from reservations.models import Reservation
    return dict(Reservation.STATUSES).get(code, code)


@register.filter
def status_badge(code):
    """CSS-класс бейджа для статуса брони."""
    return {
        "pending": "badge--wait",
        "confirmed": "badge--dev",
        "picked_up": "badge--ok",
    }.get(code, "badge--off")


@register.filter
def form_label(code):
    """Название формы выпуска лекарства по коду."""
    from pharmacies.models import Medicine
    return dict(Medicine.FORMS).get(code, code)


@register.filter
def is_stale(value):
    """True, если дата обновления старше 3 дней."""
    return bool(value) and value < timezone.now() - timedelta(days=STALE_DAYS)


@register.filter
def reserve_max(quantity):
    """Максимум для поля «количество» в брони: не больше остатка и не больше 10."""
    try:
        return min(int(quantity), 10)
    except (TypeError, ValueError):
        return 1


@register.filter
def mul(value, arg):
    """Умножение: {{ price|mul:quantity }}"""
    try:
        return value * arg
    except TypeError:
        return ""


@register.filter
def ru_plural(number, forms):
    """Склонение: {{ n|ru_plural:"аптека,аптеки,аптек" }}"""
    one, few, many = forms.split(",")
    try:
        n = abs(int(number))
    except (TypeError, ValueError):
        return many
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


@register.simple_tag(takes_context=True)
def page_url(context, number):
    """Ссылка на страницу пагинации с сохранением всех параметров поиска."""
    params = context["request"].GET.copy()
    params["page"] = number
    return "?" + params.urlencode()
