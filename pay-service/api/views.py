from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.views import APIView
from .models import Payment
from .serializers import PaymentSerializer
import uuid

class PaymentViewSet(viewsets.ModelViewSet):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        order_id = self.request.query_params.get('order_id')
        if order_id:
            qs = qs.filter(order_id=order_id)
        return qs

    @action(detail=True, methods=['put'])
    def confirm(self, request, pk=None):
        payment = self.get_object()
        payment.status = 'success'
        payment.transaction_id = str(uuid.uuid4())
        payment.save()
        return Response(PaymentSerializer(payment).data)

    @action(detail=True, methods=['put'])
    def cancel_reservation(self, request, pk=None):
        """Saga compensation: Cancel a payment reservation."""
        payment = self.get_object()
        payment.status = 'cancelled'
        payment.save()
        return Response(PaymentSerializer(payment).data)


class HealthView(APIView):
    def get(self, request):
        from django.db import connection
        try:
            connection.ensure_connection()
            db_status = 'connected'
        except Exception:
            db_status = 'disconnected'
        return Response({
            'service': 'pay-service',
            'status': 'healthy',
            'database': db_status,
        })


class MetricsView(APIView):
    def get(self, request):
        return Response({
            'service': 'pay-service',
            'total_payments': Payment.objects.count(),
            'pending_payments': Payment.objects.filter(status='pending').count(),
            'successful_payments': Payment.objects.filter(status='success').count(),
            'cancelled_payments': Payment.objects.filter(status='cancelled').count(),
        })
