from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.views import APIView
from .models import Order, OrderItem, SagaLog
from .serializers import OrderSerializer, OrderItemSerializer
from .saga import OrderSaga, set_fault_simulation, get_fault_simulation
import requests

CART_SERVICE_URL = "http://cart-service:8000"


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
        """Create an order using the Saga orchestrator."""
        customer_id = request.data.get('customer_id')
        payment_method = request.data.get('payment_method')
        shipping_address = request.data.get('shipping_address')

        try:
            # Fetch cart
            cart_resp = requests.get(f"{CART_SERVICE_URL}/carts/{customer_id}/", timeout=5)
            if cart_resp.status_code != 200:
                return Response({"error": "Cart not found"}, status=400)
            cart_data = cart_resp.json()
            items = cart_data.get('items', [])
            if not items:
                return Response({"error": "Cart is empty"}, status=400)

            total_amount = sum(float(item['unit_price']) * item['quantity'] for item in items)

            # Step 1: Create order (pending)
            order = Order.objects.create(
                customer_id=customer_id,
                total_amount=total_amount,
                payment_method=payment_method,
                shipping_address=shipping_address,
                status='pending'
            )

            for item in items:
                OrderItem.objects.create(
                    order=order,
                    product_id=item['product_id'],
                    quantity=item['quantity'],
                    unit_price=item['unit_price']
                )

            # Execute Saga
            saga = OrderSaga(order)
            success, order, message = saga.execute()

            # Get saga logs for response
            saga_logs = list(SagaLog.objects.filter(order=order).values(
                'step', 'status', 'detail', 'created_at'
            ))

            response_data = OrderSerializer(order).data
            response_data['saga_logs'] = saga_logs
            response_data['saga_message'] = message

            if success:
                return Response(response_data, status=status.HTTP_201_CREATED)
            else:
                return Response(response_data, status=status.HTTP_200_OK)

        except requests.RequestException as e:
            return Response({"error": str(e)}, status=500)

    @action(detail=True, methods=['put'])
    def cancel(self, request, pk=None):
        order = self.get_object()
        order.status = 'cancelled'
        order.save()
        return Response(OrderSerializer(order).data)

    @action(detail=True, methods=['get'])
    def saga_logs(self, request, pk=None):
        """Get saga logs for a specific order."""
        order = self.get_object()
        logs = list(SagaLog.objects.filter(order=order).values(
            'step', 'status', 'detail', 'created_at'
        ))
        return Response({'order_id': order.id, 'saga_logs': logs})

    @action(detail=False, methods=['post'], url_path='seed')
    def seed(self, request):
        """Direct order creation for seeding — bypasses cart, allows setting status."""
        data = dict(request.data)
        items = data.pop('items', [])
        order = Order.objects.create(
            customer_id=data['customer_id'],
            status=data.get('status', 'pending'),
            total_amount=data['total_amount'],
            payment_method=data['payment_method'],
            shipping_address=data['shipping_address'],
        )
        for item in items:
            OrderItem.objects.create(
                order=order,
                product_id=item['product_id'],
                quantity=item['quantity'],
                unit_price=item['unit_price']
            )
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class FaultSimulationView(APIView):
    """POST /orders/fault-simulation/ — Toggle fault simulation for saga testing."""

    def post(self, request):
        enabled = request.data.get('enabled', True)
        set_fault_simulation(enabled)
        return Response({
            'fault_simulation': get_fault_simulation(),
            'message': f"Shipping fault simulation {'enabled' if enabled else 'disabled'}"
        })

    def get(self, request):
        return Response({
            'fault_simulation': get_fault_simulation(),
        })


class HealthView(APIView):
    """GET /health/ — Health check."""

    def get(self, request):
        from django.db import connection
        try:
            connection.ensure_connection()
            db_status = 'connected'
        except Exception:
            db_status = 'disconnected'

        return Response({
            'service': 'order-service',
            'status': 'healthy',
            'database': db_status,
        })


class MetricsView(APIView):
    """GET /metrics/ — Basic metrics."""

    def get(self, request):
        return Response({
            'service': 'order-service',
            'total_orders': Order.objects.count(),
            'pending_orders': Order.objects.filter(status='pending').count(),
            'confirmed_orders': Order.objects.filter(status='confirmed').count(),
            'cancelled_orders': Order.objects.filter(status='cancelled').count(),
            'compensated_orders': Order.objects.filter(status='compensation_complete').count(),
        })
