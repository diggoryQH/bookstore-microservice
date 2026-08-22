from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db.models import Avg, Count, Q
from .models import Review
from .serializers import ReviewSerializer


class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer

    @action(detail=False, methods=['get'], url_path='product/(?P<product_id>[^/.]+)')
    def get_product_reviews(self, request, product_id=None):
        """Get all reviews for a specific product."""
        reviews = self.get_queryset().filter(product_id=product_id).order_by('-created_at')
        return Response(ReviewSerializer(reviews, many=True).data)

    @action(detail=False, methods=['get'], url_path='product/(?P<product_id>[^/.]+)/avg')
    def get_product_avg(self, request, product_id=None):
        """Get average rating for a specific product."""
        result = self.get_queryset().filter(product_id=product_id).aggregate(
            avg_rating=Avg('rating'),
            total_reviews=Count('id'),
        )
        return Response({
            'product_id': int(product_id),
            'avg_rating': round(result['avg_rating'], 2) if result['avg_rating'] else 0,
            'total_reviews': result['total_reviews'],
        })

    @action(detail=False, methods=['get'], url_path='product/(?P<product_id>[^/.]+)/stats')
    def get_product_stats(self, request, product_id=None):
        """Get detailed rating statistics for a specific product."""
        reviews = self.get_queryset().filter(product_id=product_id)
        agg = reviews.aggregate(
            avg_rating=Avg('rating'),
            total_reviews=Count('id'),
            stars_5=Count('id', filter=Q(rating=5)),
            stars_4=Count('id', filter=Q(rating=4)),
            stars_3=Count('id', filter=Q(rating=3)),
            stars_2=Count('id', filter=Q(rating=2)),
            stars_1=Count('id', filter=Q(rating=1)),
        )
        return Response({
            'product_id': int(product_id),
            'avg_rating': round(agg['avg_rating'], 2) if agg['avg_rating'] else 0,
            'total_reviews': agg['total_reviews'],
            'distribution': {
                '5': agg['stars_5'],
                '4': agg['stars_4'],
                '3': agg['stars_3'],
                '2': agg['stars_2'],
                '1': agg['stars_1'],
            },
        })

    @action(detail=False, methods=['get'], url_path='top-rated')
    def top_rated(self, request):
        """Get product IDs with average rating > 4, ordered by rating desc."""
        min_rating = float(request.query_params.get('min_rating', 4.0))
        min_reviews = int(request.query_params.get('min_reviews', 1))

        top_products = (
            Review.objects.values('product_id')
            .annotate(avg_rating=Avg('rating'), total_reviews=Count('id'))
            .filter(avg_rating__gte=min_rating, total_reviews__gte=min_reviews)
            .order_by('-avg_rating')
        )
        return Response(list(top_products))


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
            'service': 'comment-rate-service',
            'status': 'healthy',
            'database': db_status,
        })

class MetricsView(APIView):
    def get(self, request):
        from rest_framework.response import Response
        return Response({
            'service': 'comment-rate-service',
            'status': 'running',
        })
