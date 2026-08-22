from django.urls import path
from . import views

urlpatterns = [
    path('', views.home),
    path('api/<str:service_name>/<path:path>/', views.proxy_request),

    # Auth UI pages
    path('ui/login/', views.ui_login),
    path('ui/register/', views.ui_register),
    path('ui/manager/login/', views.ui_manager_login),

    # Existing UI pages
    path('ui/products/', views.ui_products),
    path('ui/products/<int:product_id>/', views.ui_product_detail),
    path('ui/cart/<int:customer_id>/', views.ui_cart),
    path('ui/orders/<int:customer_id>/', views.ui_orders),
    path('ui/recommendations/<int:customer_id>/', views.ui_recommend),
    path('ui/manager/orders/', views.ui_manager_orders),
    path('ui/manager/products/', views.ui_manager_products),
    path('ui/chat/<int:customer_id>/', views.ui_chat),
]
