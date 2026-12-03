import os
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from accounts.role_permissions import configure_role_group
from pharmacies.models import City, Medicine, Pharmacy, Stock
from reservations.models import Reservation, ReservationStatusHistory


DEMO_PASSWORD = os.getenv("MEDRADAR_DEMO_PASSWORD", "DemoPassword123!")


class Command(BaseCommand):
    help = "Создаёт демонстрационные данные MedRadar без удаления существующих"

    def handle(self, *args, **options):
        with transaction.atomic():
            groups = {
                role: configure_role_group(role)
                for role in ("customer", "pharmacist", "manager")
            }

            customer = self._get_user(
                "demo_customer",
                "demo_customer@example.com",
                groups["customer"],
            )
            manager = self._get_user(
                "demo_manager",
                "demo_manager@example.com",
                groups["manager"],
            )
            pharmacists = [
                self._get_user(
                    f"demo_pharmacist{number}",
                    f"demo_pharmacist{number}@example.com",
                    groups["pharmacist"],
                )
                for number in range(1, 4)
            ]

            cities = {
                name: City.objects.get_or_create(name=name)[0]
                for name in ("Душанбе", "Худжанд", "Куляб")
            }
            medicines = self._create_medicines()
            pharmacies = self._create_pharmacies(pharmacists, cities)
            self._create_stocks(pharmacies, medicines)
            self._create_reservation(customer, pharmacies[0], medicines[0])

        self.stdout.write(self.style.SUCCESS("Демо-данные MedRadar готовы"))
        self.stdout.write(
            "Аккаунты: demo_customer, demo_pharmacist1, demo_pharmacist2, "
            "demo_pharmacist3, demo_manager"
        )
        self.stdout.write(
            "Пароль новых demo-аккаунтов: MEDRADAR_DEMO_PASSWORD "
            "или DemoPassword123!"
        )
        self.stdout.write(f"Менеджер: {manager.username}")

    def _get_user(self, username, email, group):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": email,
                "is_active": True,
            },
        )
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save(update_fields=("password",))
        user.groups.set([group])
        return user

    def _create_medicines(self):
        records = (
            ("Парацетамол", "Парацетамол", "tablet", "500 мг", False),
            ("Ибупрофен", "Ибупрофен", "tablet", "200 мг", False),
            ("Амоксициллин", "Амоксициллин", "capsule", "500 мг", True),
            ("Лоратадин", "Лоратадин", "tablet", "10 мг", False),
            ("Аскорбиновая кислота", "Аскорбиновая кислота", "tablet", "100 мг", False),
            ("Омепразол", "Омепразол", "capsule", "20 мг", False),
            ("Амброксол", "Амброксол", "syrup", "15 мг/5 мл", False),
            ("Цетиризин", "Цетиризин", "drops", "10 мг/мл", False),
            ("Азитромицин", "Азитромицин", "tablet", "500 мг", True),
            ("Диклофенак", "Диклофенак", "ointment", "1%", False),
            ("Пантенол", "Декспантенол", "ointment", "5%", False),
            ("Натрия хлорид", "Натрия хлорид", "injection", "0.9%", False),
        )
        medicines = []
        for name, substance, form, dosage, needs_prescription in records:
            medicine, _ = Medicine.objects.get_or_create(
                name=name,
                form=form,
                dosage=dosage,
                defaults={
                    "active_substance": substance,
                    "needs_prescription": needs_prescription,
                },
            )
            medicines.append(medicine)
        return medicines

    def _create_pharmacies(self, pharmacists, cities):
        records = (
            (
                pharmacists[0],
                "Аптека Душанбе",
                cities["Душанбе"],
                "+992900000010",
                True,
                Decimal("38.5598"),
                Decimal("68.7870"),
            ),
            (
                pharmacists[1],
                "Аптека Худжанд",
                cities["Худжанд"],
                "+992900000011",
                True,
                Decimal("40.2826"),
                Decimal("69.6222"),
            ),
            (
                pharmacists[2],
                "Аптека Куляб",
                cities["Куляб"],
                "+992900000012",
                False,
                None,
                None,
            ),
        )
        pharmacies = []
        for owner, name, city, phone, verified, latitude, longitude in records:
            pharmacy, _ = Pharmacy.objects.update_or_create(
                owner=owner,
                name=name,
                defaults={
                    "city": city,
                    "address": "Центральная улица, 1",
                    "phone": phone,
                    "working_hours": "08:00–22:00",
                    "is_verified": verified,
                    "latitude": latitude,
                    "longitude": longitude,
                },
            )
            pharmacies.append(pharmacy)
        return pharmacies

    def _create_stocks(self, pharmacies, medicines):
        for pharmacy_index, pharmacy in enumerate(pharmacies[:2]):
            for medicine_index, medicine in enumerate(medicines[:7]):
                Stock.objects.update_or_create(
                    pharmacy=pharmacy,
                    medicine=medicine,
                    defaults={
                        "price": Decimal("12.50")
                        + Decimal(pharmacy_index * 3 + medicine_index),
                        "quantity": 8 + medicine_index,
                    },
                )

        stale_stock = Stock.objects.get(
            pharmacy=pharmacies[0],
            medicine=medicines[0],
        )
        Stock.objects.filter(pk=stale_stock.pk).update(
            updated_at=timezone.now() - timedelta(days=4)
        )

    def _create_reservation(self, customer, pharmacy, medicine):
        stock = Stock.objects.get(pharmacy=pharmacy, medicine=medicine)
        reservation, created = Reservation.objects.get_or_create(
            customer=customer,
            stock=stock,
            status="pending",
            defaults={
                "quantity": 1,
                "price_snapshot": stock.price,
            },
        )
        if created:
            ReservationStatusHistory.objects.get_or_create(
                reservation=reservation,
                old_status="",
                new_status="pending",
                defaults={
                    "changed_by": customer,
                    "comment": "Бронь создана",
                },
            )
