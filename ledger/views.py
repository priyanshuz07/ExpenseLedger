import re
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from .forms import TransactionForm
from .models import Kind


def parse_month(value):
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}", value):
        try:
            return date.fromisoformat(f"{value}-01")
        except ValueError:
            pass
    return None


@login_required
def dashboard(request):
    owned = request.user.transactions.all()
    month = parse_month(request.GET.get("month", ""))
    months = set(owned.dates("date", "month"))
    transactions = owned
    if month:
        months.add(month)
        transactions = owned.filter(date__year=month.year, date__month=month.month)

    totals = {Kind.INCOME: Decimal("0.00"), Kind.EXPENSE: Decimal("0.00")}
    for transaction in transactions:
        totals[transaction.kind] += transaction.amount

    return render(
        request,
        "ledger/dashboard.html",
        {
            "transactions": transactions,
            "month": month,
            "months": sorted(months, reverse=True),
            "total_income": totals[Kind.INCOME],
            "total_expenses": totals[Kind.EXPENSE],
            "balance": totals[Kind.INCOME] - totals[Kind.EXPENSE],
        },
    )


@sensitive_post_parameters("password1", "password2")
@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("ledger:dashboard")

    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        login(request, form.save())
        return redirect("ledger:dashboard")
    return render(request, "ledger/register.html", {"form": form})


@login_required
@require_http_methods(["GET", "POST"])
def transaction_form(request, pk=None):
    transaction = None
    if pk is not None:
        transaction = get_object_or_404(request.user.transactions, pk=pk)

    form = TransactionForm(
        request.POST if request.method == "POST" else None,
        instance=transaction,
    )
    if form.is_valid():
        if transaction is None:
            request.user.transactions.create(**form.cleaned_data)
            messages.success(request, "Transaction added.")
        else:
            updated = request.user.transactions.filter(pk=pk).update(**form.cleaned_data)
            if not updated:
                raise Http404("Transaction no longer exists.")
            messages.success(request, "Transaction updated.")
        return redirect("ledger:dashboard")

    return render(
        request,
        "ledger/transaction_form.html",
        {"form": form, "editing": transaction is not None},
    )


@login_required
@require_http_methods(["GET", "POST"])
def transaction_delete(request, pk):
    transaction = get_object_or_404(request.user.transactions, pk=pk)
    if request.method == "POST":
        transaction.delete()
        messages.success(request, "Transaction deleted.")
        return redirect("ledger:dashboard")
    return render(request, "ledger/transaction_delete.html", {"transaction": transaction})
