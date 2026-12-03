from django.db import models
from django.conf import settings
from accounts.models import User
from pharmacies.models import Stock


class Reservation(models.Model):
    STATUSES = [
        ("pending", "Ожидает подтверждения"),
        ("confirmed", "Подтверждена"),
        ("picked_up", "Получена"),
        ("cancelled", "Отменена"),
        ("rejected", "Отклонена"),
    ]

    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reservations')
    stock = models.ForeignKey( Stock, on_delete = models.PROTECT, related_name = "reservations")
    quantity = models.PositiveIntegerField(default=1)
    price_snapshot = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField( max_length = 20,choices = STATUSES,default = "pending")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [
            ("process_reservation", "Can process pharmacy reservations"),
        ]

    def __str__(self):
        return (
            f"Бронь #{self.id}: "
            f"{self.customer.username} — {self.stock.medicine}"
        )


class ReservationStatusHistory(models.Model):
    reservation = models.ForeignKey( Reservation, on_delete = models.PROTECT, related_name="status_history")
    old_status = models.CharField(max_length = 20, blank = True)
    new_status = models.CharField(max_length = 20, choices = Reservation.STATUSES)
    changed_by = models.ForeignKey(User, on_delete = models.PROTECT)
    comment = models.CharField(max_length=250, blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["changed_at"]
        default_permissions = ()

    def __str__(self):
        return f"Бронь #{self.reservation_id}: {self.old_status} → {self.new_status}"