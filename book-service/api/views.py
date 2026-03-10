from rest_framework import viewsets
from .models import Book, Publisher
from .serializers import BookSerializer, PublisherSerializer


class PublisherViewSet(viewsets.ModelViewSet):
    serializer_class = PublisherSerializer

    def get_queryset(self):
        qs = Publisher.objects.all()
        name = self.request.query_params.get('name')
        if name:
            qs = qs.filter(name__icontains=name)
        return qs


class BookViewSet(viewsets.ModelViewSet):
    serializer_class = BookSerializer

    def get_queryset(self):
        qs = Book.objects.select_related('publisher').all()
        qp = self.request.query_params

        # Filter by category
        category_id = qp.get('category_id')
        if category_id:
            qs = qs.filter(category_id=category_id)

        # Filter by publisher
        publisher_id = qp.get('publisher_id')
        if publisher_id:
            qs = qs.filter(publisher_id=publisher_id)

        # Full-text search: title or author
        search = qp.get('search') or qp.get('q')
        if search:
            qs = qs.filter(title__icontains=search) | qs.filter(author__icontains=search)

        # Price range
        min_price = qp.get('min_price')
        max_price = qp.get('max_price')
        if min_price:
            qs = qs.filter(price__gte=min_price)
        if max_price:
            qs = qs.filter(price__lte=max_price)

        # In-stock only
        in_stock = qp.get('in_stock')
        if in_stock and in_stock.lower() in ('true', '1'):
            qs = qs.filter(stock__gt=0)

        # Ordering
        ordering = qp.get('ordering', '-id')
        allowed = ('price', '-price', 'title', '-title', 'stock', '-stock', 'id', '-id')
        if ordering in allowed:
            qs = qs.order_by(ordering)

        return qs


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
            'service': 'book-service',
            'status': 'healthy',
            'database': db_status,
        })

class MetricsView(APIView):
    def get(self, request):
        from rest_framework.response import Response
        return Response({
            'service': 'book-service',
            'status': 'running',
        })
