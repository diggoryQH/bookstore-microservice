from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.views import APIView
from .models import Shipment
from .serializers import ShipmentSerializer

class ShipmentViewSet(viewsets.ModelViewSet):
    queryset = Shipment.objects.all()
    serializer_class = ShipmentSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        order_id = self.request.query_params.get('order_id')
        if order_id:
            qs = qs.filter(order_id=order_id)
        return qs

    @action(detail=True, methods=['put'])
    def update_status(self, request, pk=None):
        shipment = self.get_object()
        new_status = request.data.get('status')
        tracking_code = request.data.get('tracking_code')
        if new_status:
            shipment.status = new_status
        if tracking_code:
            shipment.tracking_code = tracking_code
        shipment.save()
        return Response(ShipmentSerializer(shipment).data)

    @action(detail=True, methods=['put'])
    def cancel_reservation(self, request, pk=None):
        """Saga compensation: Cancel a shipping reservation."""
        shipment = self.get_object()
        shipment.status = 'cancelled'
        shipment.save()
        return Response(ShipmentSerializer(shipment).data)


class HealthView(APIView):
    def get(self, request):
        from django.db import connection
        try:
            connection.ensure_connection()
            db_status = 'connected'
        except Exception:
            db_status = 'disconnected'
        return Response({
            'service': 'ship-service',
            'status': 'healthy',
            'database': db_status,
        })


class MetricsView(APIView):
    def get(self, request):
        return Response({
            'service': 'ship-service',
            'total_shipments': Shipment.objects.count(),
            'pending_shipments': Shipment.objects.filter(status='pending').count(),
            'shipping_shipments': Shipment.objects.filter(status='shipping').count(),
            'delivered_shipments': Shipment.objects.filter(status='delivered').count(),
        })
