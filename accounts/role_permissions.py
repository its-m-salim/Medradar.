from django.contrib.auth.models import Group, Permission


ROLE_PERMISSIONS = {
    "customer": (
        ("reservations", "add_reservation"),
        ("reservations", "view_reservation"),
    ),
    "pharmacist": (
        ("pharmacies", "add_pharmacy"),
        ("pharmacies", "change_pharmacy"),
        ("pharmacies", "view_pharmacy"),
        ("pharmacies", "add_stock"),
        ("pharmacies", "change_stock"),
        ("pharmacies", "delete_stock"),
        ("pharmacies", "view_stock"),
        ("pharmacies", "refresh_stock"),
        ("reservations", "change_reservation"),
        ("reservations", "view_reservation"),
    ),
    "manager": (
        ("pharmacies", "add_medicine"),
        ("pharmacies", "change_medicine"),
        ("pharmacies", "delete_medicine"),
        ("pharmacies", "view_medicine"),
        ("pharmacies", "view_pharmacy"),
        ("pharmacies", "verify_pharmacy"),
    ),
}


def configure_role_group(role):
    permission_names = ROLE_PERMISSIONS[role]
    group, _ = Group.objects.get_or_create(name=role)
    permissions = [
        Permission.objects.get(
            content_type__app_label=app_label,
            codename=codename,
        )
        for app_label, codename in permission_names
    ]
    group.permissions.set(permissions)
    return group
