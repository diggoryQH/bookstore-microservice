from django.urls import path
from .views import (
    RegisterView, LoginView, ManagerLoginView,
    TokenVerifyView, ProfileView, HealthView, MetricsView
)

urlpatterns = [
    path('auth/register/', RegisterView.as_view()),
    path('auth/login/', LoginView.as_view()),
    path('auth/manager/login/', ManagerLoginView.as_view()),
    path('auth/verify/', TokenVerifyView.as_view()),
    path('auth/profile/', ProfileView.as_view()),
    path('health/', HealthView.as_view()),
    path('metrics/', MetricsView.as_view()),
]
