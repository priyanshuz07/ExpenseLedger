from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views

app_name = "ledger"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path(
        "login/",
        LoginView.as_view(template_name="ledger/login.html", redirect_authenticated_user=True),
        name="login",
    ),
    path("register/", views.register, name="register"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("transactions/add/", views.transaction_form, name="transaction_add"),
    path("transactions/<int:pk>/edit/", views.transaction_form, name="transaction_edit"),
    path("transactions/<int:pk>/delete/", views.transaction_delete, name="transaction_delete"),
]
