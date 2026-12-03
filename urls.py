from django.urls import path
from . import views

urlpatterns = [
    path("health/", views.health),
    path("scan/", views.scan),
    path("account/", views.account),
    path("trades/", views.trades),
    path("paper/run/", views.paper_run),
    path("hhhl/run/", views.hhhl_run),
]
