from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from accounts.role_permissions import configure_role_group

from .models import City, Medicine, Pharmacy, Stock


class PharmacyFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="pharmacist",
            email="pharmacist@example.com",
            password="test-password",
        )
        self.user.groups.add(configure_role_group("pharmacist"))
        self.city = City.objects.create(name="Душанбе")
        self.pharmacy = Pharmacy.objects.create(
            owner=self.user,
            name="Аптека",
            city=self.city,
            address="Центр",
            phone="+992900000000",
            working_hours="08:00–20:00",
            is_verified=True,
        )
        self.medicine = Medicine.objects.create(
            name="Парацетамол",
            active_substance="Парацетамол",
            form="tablet",
            dosage="500 мг",
        )
        self.client.force_login(self.user)

    def test_search_page_loads_and_medicine_detail_url_resolves(self):
        response = self.client.get(reverse("search"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-fill="Парацетамол"')
        self.assertContains(response, 'list="medicine-suggestions"')
        self.assertEqual(
            reverse("medicine_detail", args=[self.medicine.pk]),
            f"/medicine/{self.medicine.pk}/",
        )

    def test_search_query_renders_matching_results(self):
        Stock.objects.create(
            pharmacy=self.pharmacy,
            medicine=self.medicine,
            price=Decimal("12.50"),
            quantity=5,
        )

        response = self.client.get(
            reverse("search"),
            {"q": "Парацетамол"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'value="Парацетамол"')
        self.assertContains(response, "Найдено: 1")
        self.assertContains(response, self.medicine.name)

    def test_pharmacy_dashboard_redirects_to_profile_creation_when_missing(self):
        self.pharmacy.delete()

        response = self.client.get(reverse("pharmacies:pharmacy_home"))

        self.assertRedirects(
            response,
            reverse("pharmacies:create_pharmacy"),
            fetch_redirect_response=False,
        )

    def test_navigation_shows_pharmacy_creation_without_profile(self):
        self.pharmacy.delete()

        response = self.client.get(reverse("search"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Создать аптеку")

    def test_search_select_and_add_stock_using_post(self):
        response = self.client.post(
            reverse("pharmacies:add_stock"),
            {"action": "search", "q": "парацетамол"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.medicine.name)

        response = self.client.post(
            reverse("pharmacies:add_stock"),
            {
                "action": "select",
                "q": "парацетамол",
                "medicine_id": self.medicine.pk,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="action" value="add"')

        response = self.client.post(
            reverse("pharmacies:add_stock"),
            {
                "action": "add",
                "medicine": self.medicine.pk,
                "price": "12.50",
                "quantity": "5",
            },
        )

        self.assertRedirects(
            response,
            reverse("pharmacies:stock_list"),
            fetch_redirect_response=False,
        )
        stock = Stock.objects.get(pharmacy=self.pharmacy, medicine=self.medicine)
        self.assertEqual(stock.price, Decimal("12.50"))
        self.assertEqual(stock.quantity, 5)

    def test_medicine_detail_renders_available_pharmacy(self):
        Stock.objects.create(
            pharmacy=self.pharmacy,
            medicine=self.medicine,
            price=Decimal("12.50"),
            quantity=5,
        )
        customer = User.objects.create_user(
            username="customer",
            email="customer@example.com",
            password="test-password",
        )
        customer.groups.add(configure_role_group("customer"))
        self.client.force_login(customer)

        response = self.client.get(
            reverse("medicine_detail", args=[self.medicine.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.pharmacy.name)
        self.assertContains(response, "Забронировать")
