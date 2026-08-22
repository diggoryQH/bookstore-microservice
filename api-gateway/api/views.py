from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
import requests
import json
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings

def home(request):
    return render(request, "index.html")

SERVICES = {
    "auth":       "http://auth-service:8000",
    "staff":      "http://staff-service:8000",
    "manager":    "http://manager-service:8000",
    "customer":   "http://customer-service:8000",
    "catalog":    "http://catalog-service:8000",
    "product":    "http://product-service:8000",
    "cart":       "http://cart-service:8000",
    "order":      "http://order-service:8000",
    "ship":       "http://ship-service:8000",
    "pay":        "http://pay-service:8000",
    "review":     "http://comment-rate-service:8000",
    "recommend":  "http://ai-service:8000",
}

# Routes that don't require authentication
PUBLIC_ROUTES = [
    ('auth', 'auth/login'),
    ('auth', 'auth/register'),
    ('auth', 'auth/manager/login'),
    ('auth', 'auth/verify'),
    ('product', 'products'),
    ('product', 'suppliers'),
    ('catalog', 'catalogs'),
    ('catalog', 'categories'),
    ('review', 'comments'),
    ('review', 'ratings'),
    ('review', 'reviews'),
    ('recommend', 'recommendations'),
    ('recommend', 'api/ai-recommend'),
    ('recommend', 'api/predict'),
    ('recommend', 'api/chat'),
]

# Routes that require manager role
MANAGER_ROUTES = [
    ('staff', ''),
    ('manager', ''),
]

def _is_public_route(service_name, path):
    for svc, route in PUBLIC_ROUTES:
        if service_name == svc and path.startswith(route):
            return True
    # Health and metrics endpoints are always public
    if path in ('health', 'metrics'):
        return True
    return False

def _requires_manager(service_name, path):
    for svc, route in MANAGER_ROUTES:
        if service_name == svc and (not route or path.startswith(route)):
            return True
    return False

def _validate_token(auth_header):
    """Validate JWT token via auth-service."""
    if not auth_header or not auth_header.startswith('Bearer '):
        return None
    token = auth_header.split(' ', 1)[1]
    try:
        resp = requests.post(
            f"{SERVICES['auth']}/auth/verify/",
            json={'token': token},
            timeout=5
        )
        if resp.status_code == 200:
            return resp.json()
        return None
    except requests.RequestException:
        return None


@csrf_exempt
def proxy_request(request, service_name, path):
    service_url = SERVICES.get(service_name)
    if not service_url:
        return JsonResponse({"error": "Service not found"}, status=404)

    # JWT Authentication check
    if not _is_public_route(service_name, path):
        auth_header = request.headers.get('Authorization', '')
        user_info = _validate_token(auth_header)
        if user_info is None:
            return JsonResponse(
                {"error": "Authentication required", "detail": "Please login to access this resource"},
                status=401
            )
        # Check manager role for protected routes
        if _requires_manager(service_name, path) and user_info.get('role') != 'manager':
            return JsonResponse(
                {"error": "Forbidden", "detail": "Manager access required"},
                status=403
            )

    url = f"{service_url}/{path.strip('/')}/"
    method = request.method
    headers = {
        k: v for k, v in request.headers.items()
        if k.lower() not in ('host', 'content-length')
    }

    # Parse JSON body
    body = None
    if method in ('POST', 'PUT', 'PATCH'):
        content_type = request.content_type or ''
        if 'application/json' in content_type:
            try:
                body = json.loads(request.body)
            except Exception:
                body = {}
        else:
            body = dict(request.POST)

    try:
        kwargs = dict(params=request.GET, headers=headers, timeout=30)
        if method == 'GET':
            resp = requests.get(url, **kwargs)
        elif method == 'POST':
            resp = requests.post(url, json=body, **kwargs)
        elif method == 'PUT':
            resp = requests.put(url, json=body, **kwargs)
        elif method == 'PATCH':
            resp = requests.patch(url, json=body, **kwargs)
        elif method == 'DELETE':
            resp = requests.delete(url, **kwargs)
        else:
            return JsonResponse({"error": "Method not supported"}, status=405)

        return HttpResponse(
            resp.content,
            status=resp.status_code,
            content_type=resp.headers.get('content-type', 'application/json')
        )
    except requests.RequestException as e:
        return JsonResponse({"error": str(e)}, status=503)


# ─── UI Views ─────────────────────────────────────────────────────────────────

def ui_products(request):
    """Product catalog page — data loaded via JS from /api/product/products/"""
    return render(request, "products.html")

def ui_product_detail(request, product_id):
    """Product detail page — data loaded via JS"""
    return render(request, "product_detail.html", {"product_id": product_id})

def ui_cart(request, customer_id):
    """Shopping cart page — data loaded via JS"""
    return render(request, "cart.html", {"customer_id": customer_id})

def ui_orders(request, customer_id):
    """Order history page — data loaded via JS"""
    return render(request, "orders.html", {"customer_id": customer_id})

def ui_recommend(request, customer_id):
    """AI recommendations page — data loaded via JS"""
    return render(request, "recommend.html", {"customer_id": customer_id})

def ui_manager_orders(request):
    """Manager dashboard for viewing and updating system orders"""
    return render(request, "manager_orders.html")

def ui_manager_products(request):
    """Manager dashboard for CRUD operations on products"""
    return render(request, "manager_products.html")

def ui_login(request):
    """User login page"""
    return render(request, "login.html")

def ui_register(request):
    """User registration page"""
    return render(request, "register.html")

def ui_manager_login(request):
    """Manager login page"""
    return render(request, "manager_login.html")

def ui_chat(request, customer_id):
    """AI Shopping Assistant Chat Interface"""
    return render(request, "chat.html", {"customer_id": customer_id})
