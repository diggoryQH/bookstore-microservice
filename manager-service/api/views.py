from rest_framework import viewsets
from .models import Manager
from .serializers import ManagerSerializer

class ManagerViewSet(viewsets.ModelViewSet):
    queryset = Manager.objects.all()
    serializer_class = ManagerSerializer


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
            'service': 'manager-service',
            'status': 'healthy',
            'database': db_status,
        })

class MetricsView(APIView):
    def get(self, request):
        from rest_framework.response import Response
        return Response({
            'service': 'manager-service',
            'status': 'running',
        })
