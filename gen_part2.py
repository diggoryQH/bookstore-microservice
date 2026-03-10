import os

BASE_DIR = r"c:\bookstore-microservice"

SERVICES_DATA = {}

# 6. cart-service
SERVICES_DATA["cart-service"] = {
    "models.py": r"""
from django.db import models

class Cart(models.Model):
    customer_id = models.IntegerField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    book_id = models.IntegerField()
    quantity = models.IntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
""",
    "serializers.py": r"""
from rest_framework import serializers
from .models import Cart, CartItem

class CartItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = CartItem
        fields = '__all__'
        read_only_fields = ['cart', 'unit_price']

class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    class Meta:
        model = Cart
        fields = '__all__'
""",
    "views.py": r"""
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404
from .models import Cart, CartItem
from .serializers import CartSerializer, CartItemSerializer
import requests

BOOK_SERVICE_URL = "http://book-service:8000"

class CartViewSet(viewsets.ModelViewSet):
    queryset = Cart.objects.all()
    serializer_class = CartSerializer
    lookup_field = 'customer_id'

    @action(detail=True, methods=['post'], url_path='items')
    def add_item(self, request, customer_id=None):
        cart, _ = Cart.objects.get_or_create(customer_id=customer_id)
        book_id = request.data.get('book_id')
        quantity = int(request.data.get('quantity', 1))

        if not book_id:
            return Response({"error": "book_id is required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            r = requests.get(f"{BOOK_SERVICE_URL}/books/{book_id}/", timeout=5)
            if r.status_code != 200:
                return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)
            
            book_data = r.json()
            unit_price = book_data["price"]
        except requests.RequestException:
            return Response({"error": "Book service unavailable"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        item, created = CartItem.objects.get_or_create(
            cart=cart, book_id=book_id,
            defaults={'unit_price': unit_price, 'quantity': quantity}
        )
        if not created:
            item.quantity += quantity
            item.save()

        return Response(CartItemSerializer(item).data, status=status.HTTP_201_CREATED)

class CartItemViewSet(viewsets.ModelViewSet):
    queryset = CartItem.objects.all()
    serializer_class = CartItemSerializer
""",
    "urls.py": r"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CartViewSet, CartItemViewSet

router = DefaultRouter()
router.register(r'carts', CartViewSet, basename='cart')

urlpatterns = [
    path('', include(router.urls)),
    path('carts/<int:customer_id>/items/<int:pk>/', CartItemViewSet.as_view({'put': 'update', 'delete': 'destroy'})),
]
"""
}

# 7. order-service
SERVICES_DATA["order-service"] = {
    "models.py": r"""
from django.db import models

class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled')
    ]
    customer_id = models.IntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=50)
    shipping_address = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    book_id = models.IntegerField()
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
""",
    "serializers.py": r"""
from rest_framework import serializers
from .models import Order, OrderItem

class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = '__all__'
        read_only_fields = ['order']

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    class Meta:
        model = Order
        fields = '__all__'
        read_only_fields = ['total_amount', 'status']
""",
    "views.py": r"""
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from .models import Order, OrderItem
from .serializers import OrderSerializer
import requests

CART_SERVICE_URL = "http://cart-service:8000"
PAY_SERVICE_URL = "http://pay-service:8000"
SHIP_SERVICE_URL = "http://ship-service:8000"

class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer

    def get_queryset(self):
        qs = Order.objects.all()
        customer_id = self.request.query_params.get('customer_id')
        if customer_id:
            qs = qs.filter(customer_id=customer_id)
        return qs

    def create(self, request, *args, **kwargs):
        customer_id = request.data.get('customer_id')
        payment_method = request.data.get('payment_method')
        shipping_address = request.data.get('shipping_address')

        try:
            cart_resp = requests.get(f"{CART_SERVICE_URL}/carts/{customer_id}/", timeout=5)
            if cart_resp.status_code != 200:
                return Response({"error": "Cart not found"}, status=400)
            cart_data = cart_resp.json()
            items = cart_data.get('items', [])
            if not items:
                return Response({"error": "Cart is empty"}, status=400)
            
            total_amount = sum(float(item['unit_price']) * item['quantity'] for item in items)

            order = Order.objects.create(
                customer_id=customer_id,
                total_amount=total_amount,
                payment_method=payment_method,
                shipping_address=shipping_address
            )

            for item in items:
                OrderItem.objects.create(
                    order=order,
                    book_id=item['book_id'],
                    quantity=item['quantity'],
                    unit_price=item['unit_price']
                )

            # Trigger Payment
            requests.post(f"{PAY_SERVICE_URL}/payments/", json={
                "order_id": order.id,
                "customer_id": customer_id,
                "amount": total_amount,
                "method": payment_method
            }, timeout=5)

            # Trigger Shipment
            requests.post(f"{SHIP_SERVICE_URL}/shipments/", json={
                "order_id": order.id,
                "customer_id": customer_id,
                "address": shipping_address
            }, timeout=5)

            return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

        except requests.RequestException as e:
            return Response({"error": str(e)}, status=500)

    @action(detail=True, methods=['put'])
    def cancel(self, request, pk=None):
        order = self.get_object()
        order.status = 'cancelled'
        order.save()
        return Response(OrderSerializer(order).data)
""",
    "urls.py": r"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import OrderViewSet

router = DefaultRouter()
router.register(r'orders', OrderViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
"""
}

def write_files():
    for name, files in SERVICES_DATA.items():
        api_dir = os.path.join(BASE_DIR, name, 'api')
        for filename, content in files.items():
            with open(os.path.join(api_dir, filename), "w", encoding="utf-8") as f:
                f.write(content.strip() + "\n")

if __name__ == '__main__':
    write_files()
    print("Part 2 generated")
