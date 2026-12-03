from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from accounts.role_permissions import configure_role_group


class ManagerPanelTests(TestCase):
    def setUp(self):
        manager = User.objects.create_user(
            username="manager",
            email="manager@example.com",
            password="test-password",
        )
        manager.groups.add(configure_role_group("manager"))
        self.client.force_login(manager)

    def test_manager_pages_are_available(self):
        for route_name in (
            "panel:dashboard",
            "panel:medicine_list",
            "panel:medicine_add",
            "panel:pharmacy_list",
        ):
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)
