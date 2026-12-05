from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from ledger.models import Category, Kind, Transaction


ENTRIES = [
    (0, Kind.EXPENSE, Category.FOOD, "Campus café", "12.50"),
    (1, Kind.INCOME, Category.WORK, "Library shift", "145.00"),
    (2, Kind.EXPENSE, Category.STUDY, "Campus bookstore", "68.40"),
    (3, Kind.EXPENSE, Category.TRANSPORT, "Monthly bus pass", "28.00"),
    (4, Kind.INCOME, Category.ALLOWANCE, "Monthly allowance", "300.00"),
    (5, Kind.EXPENSE, Category.SHOPPING, "Groceries", "46.80"),
    (8, Kind.EXPENSE, Category.ENTERTAINMENT, "Movie night", "16.00"),
    (12, Kind.EXPENSE, Category.HOUSING, "Residence fee", "220.00"),
    (16, Kind.INCOME, Category.SCHOLARSHIP, "Student grant", "450.00"),
]


class Command(BaseCommand):
    help = "Create a separate demo account with example transactions."

    @transaction.atomic
    def handle(self, *args, **options):
        user, created = get_user_model().objects.get_or_create(
            username="demo", defaults={"first_name": "Sam"}
        )
        if not created:
            self.stdout.write("The demo username already exists. Its account and data were kept intact.")
            return

        user.set_password("StudyLedger!8001")
        user.save(update_fields=["password"])
        today = timezone.localdate()
        Transaction.objects.bulk_create(
            [
                Transaction(
                    owner=user,
                    date=today - timedelta(days=days_ago),
                    kind=kind,
                    category=category,
                    description=description,
                    amount=Decimal(amount),
                )
                for days_ago, kind, category, description, amount in ENTRIES
            ]
        )
        self.stdout.write(self.style.SUCCESS("Created the demo account and 9 transactions."))
