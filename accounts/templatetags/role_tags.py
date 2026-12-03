from django import template

register = template.Library()


@register.simple_tag
def user_role(user):
    """Возвращает роль пользователя для шаблонов:
    'admin', 'manager', 'pharmacist', 'customer' или '' (роль не выбрана / гость).
    Роли в проекте хранятся в группах (Group), как в accounts/views.py.
    """
    if not user.is_authenticated:
        return ""

    if user.is_superuser:
        return "admin"

    names = set(user.groups.values_list("name", flat=True))

    if "manager" in names:
        return "manager"

    if "pharmacist" in names:
        return "pharmacist"

    if "customer" in names:
        return "customer"

    return ""


@register.filter
def role_label(role):
    """Человеческое название роли: {{ role|role_label }}"""
    return {
        "admin": "Администратор",
        "manager": "Менеджер каталога",
        "pharmacist": "Фармацевт",
        "customer": "Покупатель",
    }.get(role, "Роль не выбрана")
