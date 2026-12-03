import secrets
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import (
    login,
    logout,
    update_session_auth_hash,
)
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.core.mail import send_mail
from django.contrib import messages
from django.views.decorators.http import require_POST

from .models import User, EmailConfirm
from .forms import ProfileForm, RegisterForm
from .role_permissions import configure_role_group




def is_pharmacist(user):
    return user.groups.filter(name = 'pharmacist').exists()

def is_customer(user):
    return user.groups.filter(name = 'customer').exists()



def get_home_url(user):
    if user.is_superuser:
        return reverse("admin:index")

    if is_customer(user):
        return reverse("search")

    if is_pharmacist(user):
        return reverse("pharmacies:pharmacy_home")

    return reverse("choose_role")

def home_page(request):
    return redirect("search")


def send_code(user):
    code = str(secrets.randbelow(900000) + 100000)

    EmailConfirm.objects.update_or_create(
        user = user,
        defaults = {"code" : code})

    try:
        send_mail(
            "Код подтверждения",
            f"Ваш код подтверждения: {code}",
            None,
            [user.email]
        )

    except Exception:
        return False

    return True





def registration(request):

    if request.user.is_authenticated:
        return redirect(get_home_url(request.user))

    if request.method == "POST":
        form = RegisterForm(request.POST)

        if form.is_valid():
            user = form.save(commit = False)
            user.is_active = False
            user.save()

            if send_code(user):
                messages.info(request, "Вам отправлен 6-значный код по почте")
            else:
                messages.error(request, "Не удалось отправить письмо. Нажмите «Отправить код ещё раз»")

            return redirect('verify_email', id = user.id)
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})






def verify_email(request, id):
    user = get_object_or_404(User, pk = id, is_active = False)


    if request.method == 'POST':
        code = request.POST.get('code', "").strip()

        record = EmailConfirm.objects.filter(user = user, code = code).first()

        if record is None:
            messages.error(request, "Неверный код!")
            return redirect("verify_email", id = user.id)
        user.is_active = True
        user.save()

        record.delete()

        login(request, user)
        return redirect('choose_role')

    return render(request, 'accounts/verify_email.html', {"user_id": user.id})




def login_user(request):
    if request.user.is_authenticated:
        return redirect(get_home_url(request.user))

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        inactive_user = User.objects.filter(username = username, is_active=False).first()

        if inactive_user is not None and inactive_user.check_password(password):

            if send_code(inactive_user):
                messages.info(request, "Подтвердите email: мы отправили вам новый код")
            else:
                messages.error(request, "Не удалось отправить письмо. Попробуйте позже")

            return redirect("verify_email", id = inactive_user.id)

        form = AuthenticationForm(request, data = request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect(get_home_url(user))

    else:
        form = AuthenticationForm()

    return render(request, "accounts/login.html", {"form": form})


def resend_code(request, id):
    user = get_object_or_404(User, pk = id, is_active = False)

    if request.method == "POST":
        if send_code(user):
            messages.success(request, "Новый код отправлен на почту")
        else:
            messages.error(request, "Не удалось отправить письмо. Попробуйте позже")

    return redirect("verify_email", id = user.id)


@login_required
def choose_role(request):
    if is_pharmacist(request.user) or is_customer(request.user):
        return redirect(get_home_url(request.user))

    if request.method == "POST":
        role = request.POST.get("role", "").strip()

        if not role:
            messages.error(request, "Выберите роль, пожалуйста")
            return redirect("choose_role")

        if role == "pharmacist":
            group = configure_role_group("pharmacist")
            request.user.groups.add(group)

            return redirect("pharmacies:create_pharmacy")

        elif role == "customer":
            group = configure_role_group("customer")
            request.user.groups.add(group)
            return redirect("search")
        else:
            messages.error(request, "Выбрана несуществующая роль")
            return redirect("choose_role")

    return render(request, "choose_role.html")




@login_required
def logout_user(request):
    logout(request)
    return redirect("login")


@login_required
def profile(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Профиль обновлён")
            return redirect("profile")
    else:
        form = ProfileForm(instance=request.user)

    return render(
        request,
        "accounts/profile.html",
        {"form": form, "profile_user": request.user},
    )


@login_required
def change_password(request):
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Пароль изменён")
            return redirect("profile")
    else:
        form = PasswordChangeForm(request.user)

    return render(request, "accounts/change_password.html", {"form": form})
