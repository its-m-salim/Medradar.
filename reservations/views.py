from django.contrib import messages
from django.db import transaction
from django.db.models import F
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from accounts.views import get_home_url
from accounts.decorators import permission_required_with_message
from pharmacies.models import Stock

from .models import Reservation

ACTIVE_STATUSES = ("pending", "confirmed")

ALLOWED_TRANSITIONS = {
    "pending": ("confirmed", "rejected", "cancelled"),
    "confirmed": ("picked_up", "cancelled"),
    "picked_up": (),
    "cancelled": (),
    "rejected": (),
}

ACTIONS = {
    "confirm": "confirmed",
    "picked_up": "picked_up",
    "reject": "rejected",
    "cancel": "cancelled",
}


def change_status(reservation, new_status):
    if new_status not in ALLOWED_TRANSITIONS[reservation.status]:
        return False

    with transaction.atomic():
        updated = Reservation.objects.filter( pk = reservation.pk, status = reservation.status ).update(status = new_status)
        if updated == 0:
            return False

        if new_status == "confirmed":
            updated = Stock.objects.filter( pk = reservation.stock_id,  quantity__gte = reservation.quantity).update(quantity = F("quantity") - reservation.quantity)
            if updated == 0:
                transaction.set_rollback(True)
                return False

        elif new_status == "cancelled" and reservation.status == "confirmed":
            Stock.objects.filter(pk = reservation.stock_id).update(quantity = F("quantity") + reservation.quantity)

    return True



@permission_required_with_message("reservations.add_reservation")
@require_POST
def reserve(request, stock_id):
    stock = get_object_or_404(Stock, pk = stock_id, pharmacy__is_verified = True)

    try:
        quantity = int(request.POST.get("quantity", ""))
    except ValueError:
        quantity = 0

    active_count = Reservation.objects.filter(customer = request.user,  status__in=ACTIVE_STATUSES,).count()

    if quantity < 1 or quantity > 10:
        messages.error(request, "Введите целое количество от 1 до 10")
    elif quantity > stock.quantity:
        messages.error(request, f"В наличии только {stock.quantity} шт.")
    elif active_count >= 3:
        messages.error(request, "У вас уже есть 3 активные брони")
    else:
        Reservation.objects.create(
            customer = request.user,
            stock = stock,
            quantity = quantity,
            price_snapshot = stock.price,
            status = "pending",
        )
        messages.success(request, "Бронь отправлена в аптеку")

    return redirect("medicine_detail", medicine_id = stock.medicine_id)





@permission_required_with_message("reservations.add_reservation")
def my_reservations(request):
    reservations = Reservation.objects.filter(customer = request.user).select_related("stock__medicine", "stock__pharmacy").order_by("-created_at")

    status = request.GET.get("status", "")
    if status:
        reservations = reservations.filter(status = status)

    return render(request, "reservations/my_reservations.html", {"reservations": reservations, "selected_status": status})


@permission_required_with_message("reservations.add_reservation")
@require_POST
def cancel_my_reservation(request, reservation_id):
    reservation = get_object_or_404( Reservation, pk = reservation_id, customer = request.user )

    if change_status(reservation, "cancelled"):
        messages.success(request, "Бронь отменена")
    else:
        messages.error(request, "Эту бронь уже нельзя отменить")

    return redirect("reservations:my_reservations")



@permission_required_with_message("reservations.change_reservation")
def incoming_reservations(request):
    reservations = Reservation.objects.filter(stock__pharmacy__owner = request.user,).select_related("customer", "stock__medicine").order_by("created_at")

    status = request.GET.get("status", "")
    if status:
        reservations = reservations.filter(status=status)

    reservations = reservations.values(
        "id",
        "customer__username",
        "stock__medicine__name",
        "stock__medicine__dosage",
        "stock__medicine__form",
        "quantity",
        "price_snapshot",
        "status",
        "created_at",
    )

    return render(request, "reservations/incoming_reservations.html", {"reservations": reservations, "selected_status": status})


@permission_required_with_message("reservations.change_reservation")
@require_POST
def reservation_action(request, reservation_id, action):
    new_status = ACTIONS.get(action)
    if new_status is None:
        return redirect(get_home_url(request.user))

    reservation = get_object_or_404( Reservation, pk = reservation_id, stock__pharmacy__owner = request.user)

    if change_status(reservation, new_status):
        messages.success(request, "Статус брони обновлён")
    else:
        messages.error(request,"Не удалось изменить статус: переход запрещён или не хватает остатка")

    return redirect("reservations:incoming_reservations")