import os

BASE_DIR = r"c:\bookstore-microservice"

SERVICES_DATA = {}

# 8. ship-service
SERVICES_DATA["ship-service"] = {
    "models.py": r"""
from django.db import models

class Shipment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('shipping', 'Shipping'),
        ('delivered', 'Delivered')
    ]
    order_id = models.IntegerField()
    customer_id = models.IntegerField()
    address = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    tracking_code = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
""",
    "serializers.py": r"""
from rest_framework import serializers
from .models import Shipment

class ShipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shipment
        fields = '__all__'
""",
    "views.py": r"""
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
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
""",
    "urls.py": r"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ShipmentViewSet

router = DefaultRouter()
router.register(r'shipments', ShipmentViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
"""
}

# 9. pay-service
SERVICES_DATA["pay-service"] = {
    "models.py": r"""
from django.db import models

class Payment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed')
    ]
    order_id = models.IntegerField()
    customer_id = models.IntegerField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=50)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    transaction_id = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
""",
    "serializers.py": r"""
from rest_framework import serializers
from .models import Payment

class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = '__all__'
""",
    "views.py": r"""
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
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
""",
    "urls.py": r"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PaymentViewSet

router = DefaultRouter()
router.register(r'payments', PaymentViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
"""
}

# 10. comment-rate-service
SERVICES_DATA["comment-rate-service"] = {
    "models.py": r"""
from django.db import models

class Review(models.Model):
    customer_id = models.IntegerField()
    book_id = models.IntegerField()
    rating = models.IntegerField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('customer_id', 'book_id')
""",
    "serializers.py": r"""
from rest_framework import serializers
from .models import Review

class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = '__all__'

    def validate_rating(self, value):
        if not (1 <= value <= 5):
            raise serializers.ValidationError("Rating must be between 1 and 5")
        return value
""",
    "views.py": r"""
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db.models import Avg
from .models import Review
from .serializers import ReviewSerializer

class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer

    @action(detail=False, methods=['get'], url_path='book/(?P<book_id>[^/.]+)')
    def get_book_reviews(self, request, book_id=None):
        reviews = self.get_queryset().filter(book_id=book_id)
        return Response(ReviewSerializer(reviews, many=True).data)

    @action(detail=False, methods=['get'], url_path='book/(?P<book_id>[^/.]+)/avg')
    def get_book_avg(self, request, book_id=None):
        avg = self.get_queryset().filter(book_id=book_id).aggregate(avg_rating=Avg('rating'))
        return Response({'avg_rating': avg['avg_rating'] or 0})
""",
    "urls.py": r"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ReviewViewSet

router = DefaultRouter()
router.register(r'reviews', ReviewViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
"""
}

# 11. recommender-ai-service
SERVICES_DATA["recommender-ai-service"] = {
    "models.py": r"""
from django.db import models

class Recommendation(models.Model):
    customer_id = models.IntegerField()
    book_id = models.IntegerField()
    score = models.FloatField()
    reason = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
""",
    "serializers.py": r"""
from rest_framework import serializers
from .models import Recommendation

class RecommendationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Recommendation
        fields = '__all__'
""",
    "views.py": r"""
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from .models import Recommendation
from .serializers import RecommendationSerializer
import requests

BOOK_SERVICE_URL = "http://book-service:8000"
ORDER_SERVICE_URL = "http://order-service:8000"
REVIEW_SERVICE_URL = "http://comment-rate-service:8000"

class RecommendationViewSet(viewsets.ModelViewSet):
    queryset = Recommendation.objects.all()
    serializer_class = RecommendationSerializer
    lookup_field = 'customer_id'

    def list(self, request):
        return Response({"message": "Use /recommendations/<customer_id>/ to get recommendations"})

    def retrieve(self, request, customer_id=None):
        recommendations = Recommendation.objects.filter(customer_id=customer_id).order_by('-score')[:10]
        return Response(RecommendationSerializer(recommendations, many=True).data)

    @action(detail=False, methods=['post'], url_path='generate')
    def generate(self, request):
        customer_id = request.data.get('customer_id')
        if not customer_id:
            return Response({"error": "customer_id required"}, status=400)

        try:
            # 1. Fetch all books
            books_resp = requests.get(f"{BOOK_SERVICE_URL}/books/", timeout=5)
            all_books = books_resp.json() if books_resp.status_code == 200 else []

            # 2. Fetch order history
            orders_resp = requests.get(f"{ORDER_SERVICE_URL}/orders/?customer_id={customer_id}", timeout=5)
            orders = orders_resp.json() if orders_resp.status_code == 200 else []
            
            purchased_book_ids = []
            for order in orders:
                for item in order.get("items", []):
                    purchased_book_ids.append(item["book_id"])

            # 3. Compute recommendations
            recs = []
            for book in all_books:
                if book["id"] not in purchased_book_ids:
                    avg_resp = requests.get(f"{REVIEW_SERVICE_URL}/reviews/book/{book['id']}/avg/", timeout=5)
                    score = 0
                    if avg_resp.status_code == 200:
                        score = avg_resp.json().get("avg_rating", 0)
                    
                    if score > 0:
                        recs.append({
                            "customer_id": customer_id,
                            "book_id": book["id"],
                            "score": score,
                            "reason": "Top rated book you haven't read yet"
                        })
            
            recs.sort(key=lambda x: x["score"], reverse=True)
            top_recs = recs[:10]

            # Clear old and save new
            Recommendation.objects.filter(customer_id=customer_id).delete()
            for r in top_recs:
                Recommendation.objects.create(**r)

            return Response(top_recs, status=status.HTTP_201_CREATED)

        except requests.RequestException as e:
            return Response({"error": str(e)}, status=500)
""",
    "urls.py": r"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RecommendationViewSet

router = DefaultRouter()
router.register(r'recommendations', RecommendationViewSet, basename='recommendation')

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
    print("Part 3 generated")
