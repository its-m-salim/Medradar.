from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.urls import reverse


def permission_required_with_message(permission, role=None):

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            user = request.user
            has_role = role is None or user.groups.filter(name=role).exists()

            if user.has_perm(permission) and has_role:
                return view_func(request, *args, **kwargs)

            messages.error(request, "Недостаточно прав")

            if user.is_superuser:
                return redirect("admin:index")
            if user.groups.filter(name="manager").exists():
                target = "panel:dashboard"
            elif user.groups.filter(name="pharmacist").exists():
                target = "pharmacies:pharmacy_home"
            elif user.groups.filter(name="customer").exists():
                target = "search"
            else:
                target = "choose_role"

            if request.path == reverse(target):
                return redirect("search")
            return redirect(target)

        return wrapped

    return decorator
