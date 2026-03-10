from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from .models import Recommendation
from .serializers import RecommendationSerializer
import requests

BOOK_SERVICE_URL = "http://book-service:8000"
ORDER_SERVICE_URL = "http://order-service:8000"
REVIEW_SERVICE_URL = "http://comment-rate-service:8000"

# Minimum average rating to qualify for AI recommendation
MIN_RECOMMEND_RATING = 4.0


class RecommendationViewSet(viewsets.ModelViewSet):
    queryset = Recommendation.objects.all()
    serializer_class = RecommendationSerializer
    lookup_field = 'customer_id'

    def list(self, request):
        # Support ?customer_id= query param for frontend JS fetch calls
        customer_id = request.query_params.get('customer_id')
        if customer_id:
            recs = Recommendation.objects.filter(customer_id=customer_id).order_by('-score')[:10]
            return Response(RecommendationSerializer(recs, many=True).data)
        return Response({"message": "Use /recommendations/<customer_id>/ or ?customer_id=X"})

    def retrieve(self, request, customer_id=None):
        recommendations = Recommendation.objects.filter(customer_id=customer_id).order_by('-score')[:10]
        return Response(RecommendationSerializer(recommendations, many=True).data)

    @action(detail=False, methods=['post'], url_path='generate')
    def generate(self, request):
        """
        AI-powered recommendation generator.
        Only recommends books with average rating >= 4.0 that the customer
        has not yet purchased.
        """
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

            purchased_book_ids = set()
            for order in orders:
                for item in order.get("items", []):
                    purchased_book_ids.add(item["book_id"])

            # 3. Fetch top-rated books from review service (avg >= 4.0)
            top_rated_resp = requests.get(
                f"{REVIEW_SERVICE_URL}/reviews/top-rated/",
                params={"min_rating": MIN_RECOMMEND_RATING, "min_reviews": 1},
                timeout=5,
            )
            top_rated_books = {}
            if top_rated_resp.status_code == 200:
                for entry in top_rated_resp.json():
                    top_rated_books[entry["book_id"]] = entry["avg_rating"]

            # 4. Compute recommendations — only books with rating >= 4
            recs = []
            for book in all_books:
                book_id = book["id"]
                if book_id in purchased_book_ids:
                    continue
                if book_id not in top_rated_books:
                    continue

                avg_rating = top_rated_books[book_id]

                # Generate smart reason based on rating tier
                if avg_rating >= 4.5:
                    reason = f"⭐ Top rated ({avg_rating:.1f}/5) — Highly recommended by readers"
                elif avg_rating >= 4.0:
                    reason = f"👍 Well rated ({avg_rating:.1f}/5) — Popular among readers"
                else:
                    reason = f"Rated {avg_rating:.1f}/5"

                recs.append({
                    "customer_id": customer_id,
                    "book_id": book_id,
                    "score": avg_rating,
                    "reason": reason,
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

    @action(detail=False, methods=['get'], url_path='top-rated')
    def top_rated(self, request):
        """
        Returns top-rated books (rating >= 4) without customer context.
        Useful for homepage "Popular Books" sections.
        """
        try:
            top_rated_resp = requests.get(
                f"{REVIEW_SERVICE_URL}/reviews/top-rated/",
                params={"min_rating": MIN_RECOMMEND_RATING, "min_reviews": 1},
                timeout=5,
            )
            if top_rated_resp.status_code != 200:
                return Response({"error": "Failed to fetch ratings"}, status=503)

            top_books = top_rated_resp.json()

            # Enrich with book details
            enriched = []
            for entry in top_books[:20]:
                try:
                    book_resp = requests.get(
                        f"{BOOK_SERVICE_URL}/books/{entry['book_id']}/", timeout=5
                    )
                    if book_resp.status_code == 200:
                        book_data = book_resp.json()
                        book_data["avg_rating"] = entry["avg_rating"]
                        book_data["total_reviews"] = entry["total_reviews"]
                        enriched.append(book_data)
                except requests.RequestException:
                    continue

            return Response(enriched)

        except requests.RequestException as e:
            return Response({"error": str(e)}, status=503)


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
            'service': 'recommender-ai-service',
            'status': 'healthy',
            'database': db_status,
        })

class MetricsView(APIView):
    def get(self, request):
        from rest_framework.response import Response
        return Response({
            'service': 'recommender-ai-service',
            'status': 'running',
        })
