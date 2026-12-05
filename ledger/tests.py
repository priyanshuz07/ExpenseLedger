from datetime import date
from decimal import Decimal
from io import StringIO

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from .models import Category, Kind, Transaction


User = get_user_model()
PASSWORD = "Student-Passphrase!482"


class AuthenticationTests(TestCase):
    def setUp(self):
        self.dashboard = reverse("ledger:dashboard")
        self.login = reverse("ledger:login")

    def test_registration_signs_in_to_a_new_empty_ledger(self):
        response = self.client.post(
            reverse("ledger:register"),
            {"username": "student", "password1": PASSWORD, "password2": PASSWORD},
            follow=True,
        )
        self.assertRedirects(response, self.dashboard)
        self.assertContains(response, "No transactions yet")
        owner = User.objects.get(username="student")
        self.assertTrue(owner.check_password(PASSWORD))
        self.assertEqual(response.wsgi_request.user, owner)

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse("ledger:register"),
            {"username": "student", "password1": PASSWORD, "password2": "different"},
        )
        self.assertFormError(response.context["form"], "password2", "The two password fields didn’t match.")
        self.assertFalse(User.objects.filter(username="student").exists())

    def test_login_and_post_only_logout_use_local_sessions(self):
        owner = User.objects.create_user(username="student", password=PASSWORD)
        client = Client(enforce_csrf_checks=True)
        client.get(self.login)
        csrf = client.cookies["expenseledger_csrf"]
        self.assertEqual(csrf["domain"], "")
        self.assertEqual(client.post(self.login, {"username": owner.username, "password": PASSWORD}).status_code, 403)

        response = client.post(
            self.login,
            {"username": owner.username, "password": PASSWORD, "csrfmiddlewaretoken": csrf.value},
        )
        self.assertRedirects(response, self.dashboard)
        cookie = client.cookies["expenseledger_session"]
        self.assertEqual(cookie["domain"], "")
        self.assertTrue(cookie["httponly"])
        self.assertTrue(Session.objects.filter(session_key=cookie.value).exists())

        logout = reverse("ledger:logout")
        self.assertEqual(client.get(logout).status_code, 405)
        self.assertEqual(client.get(self.dashboard).status_code, 200)
        response = client.post(logout, {"csrfmiddlewaretoken": client.cookies[settings.CSRF_COOKIE_NAME].value})
        self.assertRedirects(response, self.login)
        self.assertFalse(Session.objects.filter(session_key=cookie.value).exists())

    def test_login_rejects_incorrect_credentials(self):
        User.objects.create_user(username="student", password=PASSWORD)
        response = self.client.post(self.login, {"username": "student", "password": "wrong"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertTrue(response.context["form"].non_field_errors())

    def test_anonymous_users_are_redirected_from_private_views(self):
        private_urls = [
            self.dashboard,
            reverse("ledger:transaction_add"),
            reverse("ledger:transaction_edit", args=[1]),
            reverse("ledger:transaction_delete", args=[1]),
        ]
        for url in private_urls:
            with self.subTest(url=url):
                self.assertRedirects(self.client.get(url), f"{self.login}?next={url}")
                self.assertRedirects(self.client.post(url), f"{self.login}?next={url}")


class TransactionTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="student", password=PASSWORD)
        self.other = User.objects.create_user(username="classmate", password=PASSWORD)
        self.client.force_login(self.owner)
        self.dashboard = reverse("ledger:dashboard")
        self.add = reverse("ledger:transaction_add")
        self.expense_data = {
            "description": "Train ticket",
            "kind": Kind.EXPENSE,
            "category": Category.TRANSPORT,
            "date": "2026-11-10",
            "amount": "12.25",
        }

    def test_add_income_and_expense_and_show_totals(self):
        income = {
            "description": "Campus shift",
            "kind": Kind.INCOME,
            "category": Category.WORK,
            "date": "2026-11-08",
            "amount": "100.00",
        }
        self.assertRedirects(self.client.post(self.add, income), self.dashboard)
        self.assertRedirects(
            self.client.post(self.add, {**self.expense_data, "owner": self.other.pk}),
            self.dashboard,
        )

        expense = self.owner.transactions.get(description="Train ticket")
        self.assertEqual(expense.date, date(2026, 11, 10))
        self.assertEqual(expense.category, Category.TRANSPORT)
        self.assertFalse(self.other.transactions.exists())
        response = self.client.get(self.dashboard)
        self.assertEqual(response.context["total_income"], Decimal("100.00"))
        self.assertEqual(response.context["total_expenses"], Decimal("12.25"))
        self.assertEqual(response.context["balance"], Decimal("87.75"))
        self.assertContains(response, "Campus shift")
        self.assertContains(response, "Train ticket")
        self.assertContains(response, "$87.75")

    def test_edit_own_transaction(self):
        self.client.post(self.add, self.expense_data)
        entry = self.owner.transactions.get()
        url = reverse("ledger:transaction_edit", args=[entry.pk])
        self.assertContains(self.client.get(url), "Train ticket")

        updated = {
            "description": "Travel allowance",
            "kind": Kind.INCOME,
            "category": Category.ALLOWANCE,
            "date": "2026-12-01",
            "amount": "30.00",
        }
        self.assertRedirects(self.client.post(url, updated), self.dashboard)
        entry.refresh_from_db()
        self.assertEqual(entry.owner, self.owner)
        self.assertEqual(entry.description, "Travel allowance")
        self.assertEqual(entry.kind, Kind.INCOME)
        self.assertEqual(entry.category, Category.ALLOWANCE)
        self.assertEqual(entry.date, date(2026, 12, 1))
        self.assertEqual(entry.amount, Decimal("30.00"))

    def test_delete_requires_confirmation_post(self):
        self.client.post(self.add, self.expense_data)
        entry = self.owner.transactions.get()
        url = reverse("ledger:transaction_delete", args=[entry.pk])
        self.assertContains(self.client.get(url), "Delete transaction?")
        self.assertTrue(self.owner.transactions.filter(pk=entry.pk).exists())
        self.assertRedirects(self.client.post(url), self.dashboard)
        self.assertFalse(self.owner.transactions.filter(pk=entry.pk).exists())

    def test_cross_user_edits_and_deletes_return_404(self):
        entry = self.other.transactions.create(**self.expense_data)
        for action in ["transaction_edit", "transaction_delete"]:
            url = reverse(f"ledger:{action}", args=[entry.pk])
            with self.subTest(action=action):
                self.assertEqual(self.client.get(url).status_code, 404)
                self.assertEqual(self.client.post(url, {**self.expense_data, "amount": "2.00"}).status_code, 404)
        entry.refresh_from_db()
        self.assertEqual(entry.amount, Decimal("12.25"))

    def test_dashboard_and_month_options_are_isolated_by_owner(self):
        self.other.transactions.create(
            **{**self.expense_data, "description": "Private ride", "date": "2026-10-01"}
        )
        response = self.client.get(self.dashboard)
        self.assertNotContains(response, "Private ride")
        self.assertNotContains(response, "October 2026")
        self.assertEqual(response.context["balance"], Decimal("0.00"))
        self.assertEqual(list(response.context["transactions"]), [])

    def test_month_filter_changes_history_and_totals(self):
        entry = self.owner.transactions.create(**self.expense_data)
        self.owner.transactions.create(
            **{**self.expense_data, "description": "Last year's ride", "date": "2025-11-15"}
        )
        self.owner.transactions.create(
            **{**self.expense_data, "description": "October ride", "date": "2026-10-15"}
        )

        response = self.client.get(self.dashboard, {"month": "2026-11"})
        self.assertEqual(list(response.context["transactions"]), [entry])
        self.assertEqual(response.context["balance"], Decimal("-12.25"))
        self.assertContains(response, "−$12.25")
        self.assertContains(response, "November 2026")
        empty = self.client.get(self.dashboard, {"month": "2026-12"})
        self.assertContains(empty, "No transactions in December 2026")
        invalid = self.client.get(self.dashboard, {"month": "2026-13"})
        self.assertEqual(len(invalid.context["transactions"]), 3)

    def test_amount_date_and_category_validation(self):
        for change, field in [
            ({"amount": "0.00"}, "amount"),
            ({"amount": "-5.50"}, "amount"),
            ({"amount": "2.345"}, "amount"),
            ({"category": Category.WORK}, "category"),
            ({"date": "2026-02-30"}, "date"),
        ]:
            with self.subTest(change=change):
                response = self.client.post(self.add, {**self.expense_data, **change})
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
        self.assertFalse(Transaction.objects.exists())


class SampleDataTests(TestCase):
    def test_demo_seed_is_repeatable_without_duplicate_records(self):
        call_command("seed_demo", stdout=StringIO())
        call_command("seed_demo", stdout=StringIO())
        demo = User.objects.get(username="demo")
        self.assertEqual(demo.transactions.count(), 9)
        self.assertTrue(self.client.login(username="demo", password="StudyLedger!8001"))

    def test_seed_preserves_an_existing_account_and_password(self):
        user = User.objects.create_user(username="demo", password=PASSWORD)
        call_command("seed_demo", stdout=StringIO())
        user.refresh_from_db()
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.transactions.exists())
