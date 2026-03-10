from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PaymentViewSet, HealthView, MetricsView

router = DefaultRouter()
router.register(r'payments', PaymentViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('health/', HealthView.as_view()),
    path('metrics/', MetricsView.as_view()),
]
