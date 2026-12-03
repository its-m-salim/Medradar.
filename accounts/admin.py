from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import RegisterForm
from .models import User, EmailConfirm


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    add_form = RegisterForm
    list_display = ('username', 'email', 'is_active', 'is_staff')
    list_filter = ('groups', 'is_staff', 'is_active')
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2'),
        }),
    )


admin.site.register(EmailConfirm)
