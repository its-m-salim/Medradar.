from django.urls import path
from .views import *

app_name = "panel"

urlpatterns = [
    path("", dashboard, name="dashboard"),
    path("medicines/", medicine_list, name="medicine_list"),
    path("medicines/add/", medicine_add, name="medicine_add"),
    path("medicines/<int:medicine_id>/edit/", medicine_edit, name="medicine_edit"),
    path(
        "medicines/<int:medicine_id>/delete/",
        medicine_delete,
        name="medicine_delete",
    ),
    path("pharmacies/", pharmacy_list, name="pharmacy_list"),
    path(
        "pharmacies/<int:pharmacy_id>/verify/",
        verify_pharmacy,
        name="verify_pharmacy",
    ),
]
