from .views import HealthView, MetricsView
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CartViewSet, CartItemViewSet

router = DefaultRouter()
router.register(r'carts', CartViewSet, basename='cart')
router.register(r'cartitems', CartItemViewSet, basename='cartitem')

urlpatterns = [
    path('', include(router.urls)),
    path('carts/<int:customer_id>/items/<int:pk>/', CartItemViewSet.as_view({'put': 'update', 'delete': 'destroy'})),
    path('health/', HealthView.as_view()),
    path('metrics/', MetricsView.as_view()),
]
