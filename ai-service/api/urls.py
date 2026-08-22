from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    RecommendationViewSet,
    InteractionView,
    ChatView,
    PredictNextActionView,
    AIRecommendView,
    HealthView,
    MetricsView,
)

router = DefaultRouter()
router.register(r'recommendations', RecommendationViewSet, basename='recommendation')

urlpatterns = [
    # ── New AI endpoints ──
    path('api/interactions/', InteractionView.as_view(), name='interactions'),
    path('api/chat/', ChatView.as_view(), name='chat'),
    path('api/predict/', PredictNextActionView.as_view(), name='predict-next-action'),
    path('api/ai-recommend/', AIRecommendView.as_view(), name='ai-recommend'),

    # ── Legacy endpoints ──
    path('', include(router.urls)),

    # ── Ops ──
    path('health/', HealthView.as_view(), name='health'),
    path('metrics/', MetricsView.as_view(), name='metrics'),
]
