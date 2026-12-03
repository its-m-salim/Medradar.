from django.test import TestCase
from django.urls import reverse

from .models import User


class AccountFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="test-password",
        )

    def test_guest_home_redirects_to_public_search(self):
        response = self.client.get(reverse("home"))

        self.assertRedirects(
            response,
            reverse("search"),
            fetch_redirect_response=False,
        )

    def test_role_selection_grants_permissions_for_selected_role(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("choose_role"),
            {"role": "customer"},
        )

        self.user.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.user.has_perm("reservations.add_reservation"))
        self.assertTrue(self.user.groups.filter(name="customer").exists())

    def test_profile_and_password_pages_load(self):
        self.client.force_login(self.user)

        self.assertEqual(self.client.get(reverse("profile")).status_code, 200)
        self.assertEqual(
            self.client.get(reverse("change_password")).status_code,
            200,
        )

    def test_password_reset_page_loads(self):
        response = self.client.get(reverse("password_reset"))

        self.assertEqual(response.status_code, 200)
