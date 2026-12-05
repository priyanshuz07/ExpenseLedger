from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Kind(models.TextChoices):
    EXPENSE = "expense", "Expense"
    INCOME = "income", "Income"


class Category(models.TextChoices):
    FOOD = "food", "Food & drink"
    TRANSPORT = "transport", "Transport"
    STUDY = "study", "Study supplies"
    HOUSING = "housing", "Housing"
    SHOPPING = "shopping", "Shopping"
    ENTERTAINMENT = "entertainment", "Entertainment"
    OTHER_EXPENSE = "other_expense", "Other expense"
    ALLOWANCE = "allowance", "Allowance"
    SCHOLARSHIP = "scholarship", "Scholarship"
    WORK = "work", "Part-time work"
    OTHER_INCOME = "other_income", "Other income"


CATEGORIES = {
    Kind.EXPENSE: (
        Category.FOOD,
        Category.TRANSPORT,
        Category.STUDY,
        Category.HOUSING,
        Category.SHOPPING,
        Category.ENTERTAINMENT,
        Category.OTHER_EXPENSE,
    ),
    Kind.INCOME: (
        Category.ALLOWANCE,
        Category.SCHOLARSHIP,
        Category.WORK,
        Category.OTHER_INCOME,
    ),
}


class Transaction(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="transactions"
    )
    description = models.CharField(max_length=100)
    kind = models.CharField(max_length=7, choices=Kind.choices, default=Kind.EXPENSE)
    category = models.CharField(max_length=16, choices=Category.choices)
    amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    date = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ["-date", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="ledger_transaction_positive_amount",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(kind=Kind.EXPENSE, category__in=CATEGORIES[Kind.EXPENSE])
                    | models.Q(kind=Kind.INCOME, category__in=CATEGORIES[Kind.INCOME])
                ),
                name="ledger_transaction_category_matches_kind",
            ),
        ]

    def __str__(self):
        return self.description
