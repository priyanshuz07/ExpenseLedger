from django import forms

from .models import CATEGORIES, Kind, Transaction


class TransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ["description", "kind", "amount", "category", "date"]
        labels = {"kind": "Type", "amount": "Amount (USD)"}
        widgets = {
            "description": forms.TextInput(attrs={"placeholder": "e.g. Campus bookstore"}),
            "kind": forms.RadioSelect,
            "amount": forms.NumberInput(attrs={"placeholder": "0.00", "inputmode": "decimal"}),
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].choices = [
            ("", "Choose a category"),
            *[
                (kind.label, [(category.value, category.label) for category in categories])
                for kind, categories in CATEGORIES.items()
            ],
        ]

    def clean(self):
        cleaned = super().clean()
        kind = cleaned.get("kind")
        category = cleaned.get("category")
        if kind in Kind.values and category and category not in CATEGORIES[kind]:
            self.add_error("category", "Choose a category that matches the transaction type.")
        return cleaned
