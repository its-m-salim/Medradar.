from django.urls import path
from .views import *
from pharmacies.views import medicine_search

from django.contrib.auth import views as auth_views



urlpatterns = [
    path('', home_page, name = 'home'),
    path('search/', medicine_search, name='search'),
    path('register/', registration, name='register'),
    path('verify/<int:id>/', verify_email, name='verify_email'),
    path('verify/<int:id>/resend/', resend_code, name='resend_code'),
    path('choose-role/', choose_role, name='choose_role'),
    path('login/', login_user, name='login'),
    path('logout/', logout_user, name='logout'),
    path("profile/", profile, name="profile"),
    path("change-password/", change_password, name="change_password"),
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(),
        name="password_reset",
        ),
        path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(),
        name="password_reset_done",
        ),
        path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
        ),
        path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(),
        name="password_reset_complete",
        ),
]
