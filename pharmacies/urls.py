from django.urls import path
from .views import*


app_name = "pharmacies"

urlpatterns = [
    path("", pharmacy_home, name="pharmacy_home"),
    path("create/", create_pharmacy, name="create_pharmacy"),
    path("edit/", edit_pharmacy, name="edit_pharmacy"),
    path("stock/", stock_list, name="stock_list"),
    path("stock/add/", add_stock, name="add_stock"),
    path("stock/<int:stock_id>/edit/", edit_stock, name="edit_stock"),
    path("stock/<int:stock_id>/delete/", delete_stock, name="delete_stock"),
    path("stock/<int:stock_id>/refresh/", refresh_stock, name="refresh_stock"),
]
