from django.urls import path
from .views import*

app_name = "reservations"

urlpatterns = [
    path("reserve/<int:stock_id>/", reserve, name="reserve"),
    path("my/reservations/", my_reservations, name="my_reservations"),
    path( "my/reservations/<int:reservation_id>/cancel/",  cancel_my_reservation, name="cancel_my_reservation"),
    path("pharmacy/reservations/", incoming_reservations, name="incoming_reservations"),
    path("pharmacy/reservations/<int:reservation_id>/<str:action>/", reservation_action, name="reservation_action"),
]