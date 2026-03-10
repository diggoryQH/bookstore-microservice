from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import OrderViewSet, FaultSimulationView, HealthView, MetricsView

router = DefaultRouter()
router.register(r'orders', OrderViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('orders/fault-simulation/', FaultSimulationView.as_view()),
    path('health/', HealthView.as_view()),
    path('metrics/', MetricsView.as_view()),
]
