from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from accounts.role_permissions import configure_role_group
from pharmacies.models import City, Medicine, Pharmacy, Stock

from .models import Reservation


class ReservationFlowTests(TestCase):
    def setUp(self):
        pharmacist = User.objects.create_user(
            username="pharmacist",
            email="pharmacist@example.com",
            password="test-password",
        )
        pharmacist.groups.add(configure_role_group("pharmacist"))
        customer_group = configure_role_group("customer")
        self.customer = User.objects.create_user(
            username="customer",
            email="customer@example.com",
            password="test-password",
        )
        self.customer.groups.add(customer_group)

        city = City.objects.create(name="Душанбе")
        pharmacy = Pharmacy.objects.create(
            owner=pharmacist,
            name="Аптека",
            city=city,
            address="Центр",
            phone="+992900000000",
            working_hours="08:00–20:00",
            is_verified=True,
        )
        medicine = Medicine.objects.create(
            name="Парацетамол",
            active_substance="Парацетамол",
            form="tablet",
            dosage="500 мг",
        )
        self.stock = Stock.objects.create(
            pharmacy=pharmacy,
            medicine=medicine,
            price=Decimal("12.50"),
            quantity=5,
        )

    def test_customer_can_create_reservation_and_save_price(self):
        self.client.force_login(self.customer)

        response = self.client.post(
            reverse("reservations:reserve", args=[self.stock.pk]),
            {"quantity": "2"},
        )

        reservation = Reservation.objects.get(customer=self.customer)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response["Location"],
            reverse("medicine_detail", args=[self.stock.medicine_id]),
        )
        self.assertEqual(reservation.price_snapshot, Decimal("12.50"))
        self.assertEqual(reservation.quantity, 2)

    def test_incoming_reservations_route_renders_expected_row_data(self):
        pharmacist = self.stock.pharmacy.owner
        reservation = Reservation.objects.create(
            customer=self.customer,
            stock=self.stock,
            quantity=1,
            price_snapshot=self.stock.price,
        )
        self.client.force_login(pharmacist)

        response = self.client.get(
            reverse("reservations:incoming_reservations")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.customer.username)
        self.assertContains(response, self.stock.medicine.name)
        self.assertContains(response, f"№{reservation.pk}")
