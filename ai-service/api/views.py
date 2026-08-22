"""
views.py – Recommender AI Service

Endpoints:
  POST /api/interactions/       → Log interaction & update Neo4j graph weight
  POST /api/chat/               → RAG chat (Neo4j context → Gemini)
  GET  /recommendations/<id>/   → Legacy recommendation lookup
  POST /recommendations/generate/ → Legacy generate
  GET  /health/                 → Health check
  GET  /metrics/                → Service metrics
"""

import logging
import requests as http_requests
from google import genai

from django.conf import settings
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Recommendation, InteractionLog
from .serializers import (
    RecommendationSerializer,
    InteractionLogSerializer,
    ChatRequestSerializer,
)
from .graph_db import (
    get_driver,
    ensure_user,
    ensure_product,
    record_view,
    upsert_interaction_weight,
    get_user_interaction_context,
    get_user_search_history,
    ensure_query,
)

import os
import re
import numpy as np

# Try loading the saved DL Model
try:
    from tensorflow.keras.models import load_model
    MODEL_PATH = os.path.join(settings.BASE_DIR, "model_best.h5")
    DL_MODEL = load_model(MODEL_PATH) if os.path.exists(MODEL_PATH) else None
except Exception as e:
    logger.warning("Could not load deep learning model: %s", e)
    DL_MODEL = None

ACTIONS = ["view", "click", "add_to_cart", "remove_from_cart", "purchase", "search", "wishlist", "rate"]
ACT_MAP = {act: i for i, act in enumerate(ACTIONS)}

logger = logging.getLogger(__name__)

# ── Weight coefficients from settings ──
ALPHA = settings.WEIGHT_ALPHA   # click
BETA = settings.WEIGHT_BETA     # add-to-cart
GAMMA = settings.WEIGHT_GAMMA   # purchase

# ── Internal service URLs ──
PRODUCT_SERVICE_URL = settings.PRODUCT_SERVICE_URL
ORDER_SERVICE_URL = settings.ORDER_SERVICE_URL
REVIEW_SERVICE_URL = settings.REVIEW_SERVICE_URL

MIN_RECOMMEND_RATING = 4.0


# ═══════════════════════════════════════════════════════════════════
# 1. INTERACTION LOG  –  POST /api/interactions/
# ═══════════════════════════════════════════════════════════════════

class InteractionView(APIView):
    """
    Receive an interaction log (click / cart / purchase) and:
      1. Persist to Postgres (audit).
      2. Ensure User & Product nodes exist in Neo4j.
      3. Compute cumulative weight  W(u,p) = α·clicks + β·carts + γ·purchases.
      4. Upsert the TUONG_TAC edge in Neo4j.
    """

    def post(self, request):
        serializer = InteractionLogSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user_id = data['user_id']
        product_id = data['product_id']
        action_type = data['action']
        product_name = data.get('product_name', '')
        category = data.get('category', '')

        # ── Compute incremental weight ──
        action_weight_map = {
            'click': ALPHA,
            'cart': BETA,
            'purchase': GAMMA,
        }
        delta_w = action_weight_map[action_type]

        # ── Persist to Postgres ──
        InteractionLog.objects.create(
            user_id=user_id,
            product_id=product_id,
            action=action_type,
            weight=delta_w,
        )

        # ── Aggregate cumulative weight from Postgres ──
        from django.db.models import Sum
        total_weight = (
            InteractionLog.objects
            .filter(user_id=user_id, product_id=product_id)
            .aggregate(total=Sum('weight'))['total'] or 0
        )

        # ── Update Neo4j Graph ──
        try:
            driver = get_driver()
            with driver.session() as session:
                session.execute_write(ensure_user, user_id)
                session.execute_write(ensure_product, product_id, product_name, category)
                session.execute_write(record_view, user_id, product_id)
                session.execute_write(upsert_interaction_weight, user_id, product_id, total_weight)

            logger.info(
                "Interaction logged: user=%s product=%s action=%s W=%.1f",
                user_id, product_id, action_type, total_weight,
            )
        except Exception as e:
            logger.error("Neo4j write failed: %s", e)
            return Response(
                {"error": f"Graph update failed: {e}"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response({
            "status": "ok",
            "user_id": user_id,
            "product_id": product_id,
            "action": action_type,
            "delta_weight": delta_w,
            "total_weight": total_weight,
        }, status=status.HTTP_201_CREATED)


# ═══════════════════════════════════════════════════════════════════
# 2. RAG CHAT  –  POST /api/chat/
# ═══════════════════════════════════════════════════════════════════

# Catalog service URL for fetching category names
CATALOG_SERVICE_URL = os.environ.get('CATALOG_SERVICE_URL', 'http://catalog-service:8000')


def _fetch_real_products():
    """Fetch all products from product-service and enrich with category names."""
    try:
        # Fetch products
        products_resp = http_requests.get(
            f"{PRODUCT_SERVICE_URL}/products/", timeout=5
        )
        products = products_resp.json() if products_resp.status_code == 200 else []

        # Fetch categories for name mapping
        cat_map = {}
        try:
            cat_resp = http_requests.get(
                f"{CATALOG_SERVICE_URL}/categories/", timeout=5
            )
            if cat_resp.status_code == 200:
                for c in cat_resp.json():
                    cat_map[c['id']] = c['name']
        except Exception:
            pass

        # Enrich products with category name
        for p in products:
            p['category_name'] = cat_map.get(p.get('category_id'), '')

        return products
    except Exception as e:
        logger.error("Failed to fetch products from product-service: %s", e)
        return []


def _build_catalog_block(products):
    """Build a text block listing all store products for the LLM prompt."""
    if not products:
        return "Không thể tải danh sách sản phẩm."

    lines = []
    for p in products:
        price_val = float(p['price']) if p.get('price') else 0
        price_str = f"{price_val:,.0f}đ" if price_val else "N/A"
        cat = p.get('category_name', '')
        cat_str = f" | Danh mục: {cat}" if cat else ""
        brand_str = f" | Thương hiệu: {p['brand']}" if p.get('brand') else ""
        desc = (p.get('description', '') or '')[:80]
        stock = p.get('stock', 0)
        lines.append(
            f"  [ID={p['id']}] {p['name']}{brand_str} | Giá: {price_str}"
            f"{cat_str} | Tồn kho: {stock} | Mô tả: {desc}"
        )
    return "\n".join(lines)


class ChatView(APIView):
    """
    RAG-style chat:
      1. Retrieve user's interaction context from Neo4j.
      2. Fetch real product catalog from product-service.
      3. Build a grounded prompt with catalog + user context.
      4. Call Gemini API for a response.
      5. Parse response to extract recommended product IDs.
      6. Return structured data with clickable product info.
    """

    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user_id = data['user_id']
        user_message = data['message']

        # ── Step 1: Retrieve context from Neo4j ──
        try:
            interactions = get_user_interaction_context(user_id, limit=10)
            searches = get_user_search_history(user_id, limit=5)
        except Exception as e:
            logger.error("Neo4j read failed: %s", e)
            interactions, searches = [], []

        # ── Step 2: Fetch real product catalog ──
        all_products = _fetch_real_products()
        products_by_id = {p['id']: p for p in all_products}
        catalog_block = _build_catalog_block(all_products)

        # ── Step 3: Format context for LLM ──
        context_lines = []
        if interactions:
            context_lines.append("=== Sản phẩm người dùng đã tương tác (sắp xếp theo mức độ quan tâm) ===")
            for item in interactions:
                cat_str = f" | Danh mục: {item['category']}" if item.get('category') else ""
                context_lines.append(
                    f"- Product ID: {item['product_id']}, "
                    f"Tên: {item.get('product_name', 'N/A')}{cat_str}, "
                    f"Trọng số: {item.get('weight', 0):.1f}"
                )
        else:
            context_lines.append("Người dùng chưa có lịch sử tương tác nào.")

        if searches:
            context_lines.append("\n=== Lịch sử tìm kiếm gần đây ===")
            for s in searches:
                context_lines.append(f"- \"{s['query_text']}\"")

        context_block = "\n".join(context_lines)

        system_prompt = (
            "Bạn là trợ lý mua sắm AI của cửa hàng sách và sản phẩm trực tuyến. "
            "Hãy tư vấn và trả lời câu hỏi của khách hàng một cách thân thiện, ngắn gọn, và hữu ích.\n\n"
            "QUY TẮC QUAN TRỌNG:\n"
            "1. CHỈ ĐƯỢC gợi ý các sản phẩm CÓ TRONG DANH SÁCH bên dưới. TUYỆT ĐỐI KHÔNG được bịa ra sản phẩm không tồn tại.\n"
            "2. Khi gợi ý sản phẩm, BẮT BUỘC phải ghi tag [PRODUCT_ID:X] (X là ID sản phẩm) ngay sau tên sản phẩm.\n"
            "3. Có thể gợi ý nhiều sản phẩm nếu phù hợp.\n"
            "4. Dựa vào lịch sử tương tác của khách để cá nhân hóa gợi ý.\n"
            "5. Nếu không có sản phẩm phù hợp trong cửa hàng, hãy nói thật và đề xuất sản phẩm gần nhất có sẵn.\n\n"
            f"--- DANH SÁCH SẢN PHẨM TRONG CỬA HÀNG ---\n"
            f"{catalog_block}\n"
            f"--- HẾT DANH SÁCH SẢN PHẨM ---\n\n"
            f"--- DỮ LIỆU HÀNH VI KHÁCH HÀNG (user_id={user_id}) ---\n"
            f"{context_block}\n"
            "--- HẾT DỮ LIỆU ---"
        )

        # ── Step 4: Call Gemini ──
        recommended_products = []
        try:
            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=f"{system_prompt}\n\nCâu hỏi của khách hàng: {user_message}",
            )
            raw_reply = response.text

            # ── Step 5: Parse product IDs from response ──
            product_id_matches = re.findall(r'\[PRODUCT_ID:(\d+)\]', raw_reply)

            # Clean the reply (remove [PRODUCT_ID:X] markers for display)
            reply = re.sub(r'\s*\[PRODUCT_ID:\d+\]', '', raw_reply).strip()

            # Build recommended product list from matched IDs
            seen_ids = set()
            for pid_str in product_id_matches:
                pid = int(pid_str)
                if pid in products_by_id and pid not in seen_ids:
                    seen_ids.add(pid)
                    p = products_by_id[pid]
                    recommended_products.append({
                        'id': p['id'],
                        'name': p['name'],
                        'brand': p.get('brand', ''),
                        'price': float(p['price']) if p.get('price') else 0,
                        'image_url': p.get('image_url', ''),
                        'category': p.get('category_name', ''),
                        'description': (p.get('description', '') or '')[:120],
                    })

        except Exception as e:
            logger.error("Gemini API call failed: %s", e)
            reply = (
                "Xin lỗi, hệ thống AI đang gặp sự cố. "
                f"Lỗi: {str(e)}"
            )

        # ── (Optional) Save query to graph ──
        try:
            driver = get_driver()
            with driver.session() as session:
                session.execute_write(ensure_user, user_id)
                session.execute_write(ensure_query, user_id, user_message)
        except Exception:
            pass  # non-critical

        return Response({
            "user_id": user_id,
            "question": user_message,
            "answer": reply,
            "recommended_products": recommended_products,
            "context_used": {
                "interactions_count": len(interactions),
                "searches_count": len(searches),
                "catalog_size": len(all_products),
            },
        })


# ═══════════════════════════════════════════════════════════════════
# 3. LEGACY RECOMMENDATION (kept for backward-compatible API)
# ═══════════════════════════════════════════════════════════════════

class RecommendationViewSet(viewsets.ModelViewSet):
    queryset = Recommendation.objects.all()
    serializer_class = RecommendationSerializer
    lookup_field = 'customer_id'

    def _auto_generate(self, customer_id):
        """Auto-generate recommendations when none exist for a customer."""
        try:
            # 1. Fetch all products
            products_resp = http_requests.get(f"{PRODUCT_SERVICE_URL}/products/", timeout=5)
            all_products = products_resp.json() if products_resp.status_code == 200 else []
            if not all_products:
                return []

            # 2. Fetch order history to exclude purchased items
            purchased_product_ids = set()
            try:
                orders_resp = http_requests.get(
                    f"{ORDER_SERVICE_URL}/orders/?customer_id={customer_id}", timeout=5,
                )
                orders = orders_resp.json() if orders_resp.status_code == 200 else []
                for order in orders:
                    for item in order.get("items", []):
                        purchased_product_ids.add(item["product_id"])
            except Exception:
                pass

            # 3. Try review-based recommendations first
            recs = []
            try:
                top_rated_resp = http_requests.get(
                    f"{REVIEW_SERVICE_URL}/reviews/top-rated/",
                    params={"min_rating": MIN_RECOMMEND_RATING, "min_reviews": 1},
                    timeout=5,
                )
                if top_rated_resp.status_code == 200:
                    top_rated_products = {}
                    for entry in top_rated_resp.json():
                        top_rated_products[entry["product_id"]] = entry["avg_rating"]

                    for product in all_products:
                        product_id = product["id"]
                        if product_id in purchased_product_ids:
                            continue
                        if product_id not in top_rated_products:
                            continue
                        avg_rating = top_rated_products[product_id]
                        if avg_rating >= 4.5:
                            reason = f"⭐ Top rated ({avg_rating:.1f}/5) — Highly recommended by buyers"
                        elif avg_rating >= 4.0:
                            reason = f"👍 Well rated ({avg_rating:.1f}/5) — Popular among buyers"
                        else:
                            reason = f"Rated {avg_rating:.1f}/5"
                        recs.append({
                            "customer_id": customer_id,
                            "product_id": product_id,
                            "score": avg_rating,
                            "reason": reason,
                        })
            except Exception as e:
                logger.warning("Review-based recs failed: %s", e)

            # 4. If no review-based recs, fall back to popular/all products
            if not recs:
                candidates = [p for p in all_products if p["id"] not in purchased_product_ids]
                if not candidates:
                    candidates = all_products
                # Score by stock availability + recency (use id as proxy)
                candidates.sort(key=lambda p: (p.get("stock", 0), p.get("id", 0)), reverse=True)
                for i, product in enumerate(candidates[:10]):
                    score = round(4.5 - (i * 0.15), 2)
                    recs.append({
                        "customer_id": customer_id,
                        "product_id": product["id"],
                        "score": max(score, 3.0),
                        "reason": "🔥 Sản phẩm phổ biến — Được nhiều người quan tâm",
                    })

            recs.sort(key=lambda x: x["score"], reverse=True)
            top_recs = recs[:10]

            # Persist to DB for future lookups
            Recommendation.objects.filter(customer_id=customer_id).delete()
            for r in top_recs:
                Recommendation.objects.create(**r)

            return top_recs

        except Exception as e:
            logger.error("Auto-generate recommendations failed: %s", e)
            return []

    def _get_recs_data(self, customer_id):
        """Get recommendations for a customer, auto-generating if needed."""
        recs = Recommendation.objects.filter(customer_id=customer_id).order_by('-score')[:10]
        data = [
            {
                "customer_id": r.customer_id,
                "product_id": r.product_id,
                "score": r.score,
                "reason": r.reason,
            }
            for r in recs
        ]
        if not data:
            data = self._auto_generate(customer_id)
        return data

    def list(self, request):
        customer_id = request.query_params.get('customer_id')
        if customer_id:
            return Response(self._get_recs_data(customer_id))
        return Response({"message": "Use /recommendations/<customer_id>/ or ?customer_id=X"})

    def retrieve(self, request, customer_id=None):
        return Response(self._get_recs_data(customer_id))

    @action(detail=False, methods=['post'], url_path='generate')
    def generate(self, request):
        """
        AI-powered recommendation generator.
        Only recommends products with average rating >= 4.0 that the customer
        has not yet purchased.
        """
        customer_id = request.data.get('customer_id')
        if not customer_id:
            return Response({"error": "customer_id required"}, status=400)

        try:
            # 1. Fetch all products
            products_resp = http_requests.get(f"{PRODUCT_SERVICE_URL}/products/", timeout=5)
            all_products = products_resp.json() if products_resp.status_code == 200 else []

            # 2. Fetch order history
            orders_resp = http_requests.get(
                f"{ORDER_SERVICE_URL}/orders/?customer_id={customer_id}", timeout=5,
            )
            orders = orders_resp.json() if orders_resp.status_code == 200 else []

            purchased_product_ids = set()
            for order in orders:
                for item in order.get("items", []):
                    purchased_product_ids.add(item["product_id"])

            # 3. Fetch top-rated products from review service (avg >= 4.0)
            top_rated_resp = http_requests.get(
                f"{REVIEW_SERVICE_URL}/reviews/top-rated/",
                params={"min_rating": MIN_RECOMMEND_RATING, "min_reviews": 1},
                timeout=5,
            )
            top_rated_products = {}
            if top_rated_resp.status_code == 200:
                for entry in top_rated_resp.json():
                    top_rated_products[entry["product_id"]] = entry["avg_rating"]

            # 4. Compute recommendations
            recs = []
            for product in all_products:
                product_id = product["id"]
                if product_id in purchased_product_ids:
                    continue
                if product_id not in top_rated_products:
                    continue

                avg_rating = top_rated_products[product_id]

                if avg_rating >= 4.5:
                    reason = f"⭐ Top rated ({avg_rating:.1f}/5) — Highly recommended by buyers"
                elif avg_rating >= 4.0:
                    reason = f"👍 Well rated ({avg_rating:.1f}/5) — Popular among buyers"
                else:
                    reason = f"Rated {avg_rating:.1f}/5"

                recs.append({
                    "customer_id": customer_id,
                    "product_id": product_id,
                    "score": avg_rating,
                    "reason": reason,
                })

            recs.sort(key=lambda x: x["score"], reverse=True)
            top_recs = recs[:10]

            Recommendation.objects.filter(customer_id=customer_id).delete()
            for r in top_recs:
                Recommendation.objects.create(**r)

            return Response(top_recs, status=status.HTTP_201_CREATED)

        except http_requests.RequestException as e:
            return Response({"error": str(e)}, status=500)

    @action(detail=False, methods=['get'], url_path='top-rated')
    def top_rated(self, request):
        """Top-rated products for homepage."""
        try:
            top_rated_resp = http_requests.get(
                f"{REVIEW_SERVICE_URL}/reviews/top-rated/",
                params={"min_rating": MIN_RECOMMEND_RATING, "min_reviews": 1},
                timeout=5,
            )
            if top_rated_resp.status_code != 200:
                return Response({"error": "Failed to fetch ratings"}, status=503)

            top_products = top_rated_resp.json()
            enriched = []
            for entry in top_products[:20]:
                try:
                    product_resp = http_requests.get(
                        f"{PRODUCT_SERVICE_URL}/products/{entry['product_id']}/", timeout=5,
                    )
                    if product_resp.status_code == 200:
                        product_data = product_resp.json()
                        product_data["avg_rating"] = entry["avg_rating"]
                        product_data["total_reviews"] = entry["total_reviews"]
                        enriched.append(product_data)
                except http_requests.RequestException:
                    continue

            return Response(enriched)

        except http_requests.RequestException as e:
            return Response({"error": str(e)}, status=503)


# ═══════════════════════════════════════════════════════════════════
# 4. GRAPH-BASED RECOMMENDATION (Neo4j powered)
# ═══════════════════════════════════════════════════════════════════

class GraphRecommendView(APIView):
    """
    GET /api/graph-recommend/?user_id=1
    Returns products recommended based on Neo4j interaction weights.
    """

    def get(self, request):
        user_id = request.query_params.get('user_id')
        if not user_id:
            return Response({"error": "user_id is required"}, status=400)

class PredictNextActionView(APIView):
    """
    POST /api/predict/
    Returns the predicted next action for a user based on DL Model.
    """
    def post(self, request):
        user_id = request.data.get('user_id')
        if not DL_MODEL:
            return Response({"error": "DL Model not loaded"}, status=503)
            
        recent_actions = InteractionLog.objects.filter(user_id=user_id).order_by('-created_at')[:5]
        actions_list = [a.action for a in reversed(recent_actions)]
        
        while len(actions_list) < 5:
            # Pad with views if not enough history
            actions_list.insert(0, "view")
            
        seq = [ACT_MAP.get(a, 0) for a in actions_list]
        seq_np = np.array([seq])
        
        pred = DL_MODEL.predict(seq_np, verbose=0)
        pred_class = np.argmax(pred, axis=1)[0]
        next_action = ACTIONS[pred_class]
        
        return Response({
            "user_id": user_id,
            "recent_actions": actions_list,
            "predicted_next_action": next_action
        })

class AIRecommendView(APIView):
    """
    GET /api/ai-recommend/?user_id=1&context=cart
    Returns products recommended combining Knowledge Base Graph + context.
    """
    def get(self, request):
        user_id = request.query_params.get('user_id')
        context_type = request.query_params.get('context', 'general') # cart, search, general
        
        if not user_id:
            return Response({"error": "user_id is required"}, status=400)

        try:
            user_id = int(user_id)
            driver = get_driver()
            
            # Neo4j Graph Query: Collaborative Filtering + Similar Products
            query = """
            MATCH (u:User {user_id: $uid})-[r:TUONG_TAC]->(p:Product)
            WITH u, p, r.weight AS w ORDER BY w DESC LIMIT 5
            
            // Find similar products in same categories
            MATCH (p)-[:THUOC_VE]->(c:Category)<-[:THUOC_VE]-(similar:Product)
            WHERE similar.product_id <> p.product_id
            
            // Also find products that other users who liked 'p' also interacted with
            OPTIONAL MATCH (p)<-[:TUONG_TAC]-(other:User)-[:TUONG_TAC]->(other_prod:Product)
            WHERE other.user_id <> $uid AND other_prod.product_id <> p.product_id
            
            WITH p, similar, other_prod, w
            
            // Collect candidates
            WITH collect(DISTINCT similar) + collect(DISTINCT other_prod) AS candidates, w
            UNWIND candidates AS rec
            WITH rec, w
            WHERE rec IS NOT NULL
            
            RETURN rec.product_id AS product_id,
                   rec.name       AS product_name,
                   sum(w)         AS score
            ORDER BY score DESC
            LIMIT 10
            """
            
            with driver.session() as session:
                result = session.run(query, uid=user_id)
                recs = [dict(record) for record in result]
                
            # Fallback if no graph data
            if not recs:
                query_fallback = """
                MATCH (p:Product)<-[r:TUONG_TAC]-()
                RETURN p.product_id AS product_id, p.name AS product_name, sum(r.weight) AS score
                ORDER BY score DESC LIMIT 10
                """
                with driver.session() as session:
                    result = session.run(query_fallback)
                    recs = [dict(record) for record in result]
                    
            # Tweak score based on context
            for i, r in enumerate(recs):
                r['reason'] = f"Gợi ý từ AI (Knowledge Base Graph) Score: {r['score']:.1f}"
                if context_type == 'cart' and i < 3:
                     r['reason'] = "Thường được mua cùng với các sản phẩm trong giỏ của bạn"
                elif context_type == 'search' and i < 3:
                     r['reason'] = "Xu hướng thịnh hành dựa trên tìm kiếm của bạn"

            return Response({
                "user_id": user_id,
                "context": context_type,
                "recommendations": recs,
            })
        except Exception as e:
            logger.error("AI recommendation failed: %s", e)
            return Response({"error": str(e)}, status=500)


# ═══════════════════════════════════════════════════════════════════
# HEALTH & METRICS
# ═══════════════════════════════════════════════════════════════════

class HealthView(APIView):
    def get(self, request):
        from django.db import connection

        # Postgres
        try:
            connection.ensure_connection()
            db_status = 'connected'
        except Exception:
            db_status = 'disconnected'

        # Neo4j
        try:
            driver = get_driver()
            driver.verify_connectivity()
            neo4j_status = 'connected'
        except Exception:
            neo4j_status = 'disconnected'

        return Response({
            'service': 'recommender-ai-service',
            'status': 'healthy',
            'database': db_status,
            'neo4j': neo4j_status,
        })


class MetricsView(APIView):
    def get(self, request):
        total_interactions = InteractionLog.objects.count()
        total_recommendations = Recommendation.objects.count()
        return Response({
            'service': 'recommender-ai-service',
            'status': 'running',
            'total_interactions': total_interactions,
            'total_recommendations': total_recommendations,
        })
