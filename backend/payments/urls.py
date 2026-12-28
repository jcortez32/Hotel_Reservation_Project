from django.urls import path
from . import views

urlpatterns = [
    path("start/", views.StartPaymentView.as_view(), name="payment-start"),
    path("webhook/", views.StripeWebhookView.as_view(), name="payment-webhook"),
    path("<int:pk>/", views.PaymentDetailView.as_view(), name="payment-detail"),
]

