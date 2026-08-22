from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404
from .models import Cart, CartItem
from .serializers import CartSerializer, CartItemSerializer
import requests

PRODUCT_SERVICE_URL = "http://product-service:8000"

class CartViewSet(viewsets.ModelViewSet):
    queryset = Cart.objects.all()
    serializer_class = CartSerializer
    lookup_field = 'customer_id'

    @action(detail=True, methods=['post'], url_path='items')
    def add_item(self, request, customer_id=None):
        cart, _ = Cart.objects.get_or_create(customer_id=customer_id)
        product_id = request.data.get('product_id')
        quantity = int(request.data.get('quantity', 1))

        if not product_id:
            return Response({"error": "product_id is required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            r = requests.get(f"{PRODUCT_SERVICE_URL}/products/{product_id}/", timeout=5)
            if r.status_code != 200:
                return Response({"error": "Product not found"}, status=status.HTTP_404_NOT_FOUND)
            
            product_data = r.json()
            unit_price = product_data["price"]
        except requests.RequestException:
            return Response({"error": "Product service unavailable"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        item, created = CartItem.objects.get_or_create(
            cart=cart, product_id=product_id,
            defaults={'unit_price': unit_price, 'quantity': quantity}
        )
        if not created:
            item.quantity += quantity
            item.save()

        return Response(CartItemSerializer(item).data, status=status.HTTP_201_CREATED)

class CartItemViewSet(viewsets.ModelViewSet):
    queryset = CartItem.objects.all()
    serializer_class = CartItemSerializer


from rest_framework.views import APIView

class HealthView(APIView):
    def get(self, request):
        from django.db import connection
        from rest_framework.response import Response
        try:
            connection.ensure_connection()
            db_status = 'connected'
        except Exception:
            db_status = 'disconnected'
        return Response({
            'service': 'cart-service',
            'status': 'healthy',
            'database': db_status,
        })

class MetricsView(APIView):
    def get(self, request):
        from rest_framework.response import Response
        return Response({
            'service': 'cart-service',
            'status': 'running',
        })
