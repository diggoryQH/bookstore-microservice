import os
import textwrap

BASE_DIR = r"c:\bookstore-microservice"

def write_gateway():
    gateway_dir = os.path.join(BASE_DIR, "api-gateway")
    api_dir = os.path.join(gateway_dir, "api")
    tpl_dir = os.path.join(gateway_dir, "templates")
    os.makedirs(tpl_dir, exist_ok=True)
    
    # 12. api-gateway
    views_py = r"""
from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
import requests
from django.views.decorators.csrf import csrf_exempt

SERVICES = {
    "staff":      "http://staff-service:8000",
    "manager":    "http://manager-service:8000",
    "customer":   "http://customer-service:8000",
    "catalog":    "http://catalog-service:8000",
    "book":       "http://book-service:8000",
    "cart":       "http://cart-service:8000",
    "order":      "http://order-service:8000",
    "ship":       "http://ship-service:8000",
    "pay":        "http://pay-service:8000",
    "review":     "http://comment-rate-service:8000",
    "recommend":  "http://recommender-ai-service:8000",
}

@csrf_exempt
def proxy_request(request, service_name, path):
    service_url = SERVICES.get(service_name)
    if not service_url:
        return JsonResponse({"error": "Service not found"}, status=404)
        
    url = f"{service_url}/{path}/"
    method = request.method
    headers = {k: v for k, v in request.headers.items() if k.lower() != 'host'}
    
    try:
        if method == 'GET':
            resp = requests.get(url, params=request.GET, headers=headers, timeout=5)
        elif method == 'POST':
            resp = requests.post(url, json=request.POST or request.body, headers=headers, timeout=5)
        elif method == 'PUT':
            resp = requests.put(url, json=request.body, headers=headers, timeout=5)
        elif method == 'DELETE':
            resp = requests.delete(url, headers=headers, timeout=5)
        else:
            return JsonResponse({"error": "Method not supported"}, status=405)
            
        return HttpResponse(resp.content, status=resp.status_code, content_type=resp.headers.get('content-type', 'application/json'))
    except requests.RequestException as e:
        return JsonResponse({"error": str(e)}, status=500)

def ui_books(request):
    try:
        r = requests.get(f"{SERVICES['book']}/books/", timeout=5)
        books = r.json() if r.status_code == 200 else []
    except:
        books = []
    return render(request, "books.html", {"books": books})

def ui_cart(request, customer_id):
    try:
        r = requests.get(f"{SERVICES['cart']}/carts/{customer_id}/", timeout=5)
        data = r.json() if r.status_code == 200 else {}
        items = data.get("items", [])
    except:
        items = []
    return render(request, "cart.html", {"items": items})

def ui_orders(request, customer_id):
    try:
        r = requests.get(f"{SERVICES['order']}/orders/?customer_id={customer_id}", timeout=5)
        orders = r.json() if r.status_code == 200 else []
    except:
        orders = []
    return render(request, "orders.html", {"orders": orders})

def ui_recommend(request, customer_id):
    try:
        r = requests.get(f"{SERVICES['recommend']}/recommendations/{customer_id}/", timeout=5)
        recs = r.json() if r.status_code == 200 else []
    except:
        recs = []
    return render(request, "recommend.html", {"recommendations": recs})
"""

    urls_py = r"""
from django.urls import path
from . import views

urlpatterns = [
    path('api/<str:service_name>/<path:path>/', views.proxy_request),
    path('ui/books/', views.ui_books),
    path('ui/cart/<int:customer_id>/', views.ui_cart),
    path('ui/orders/<int:customer_id>/', views.ui_orders),
    path('ui/recommendations/<int:customer_id>/', views.ui_recommend),
]
"""

    with open(os.path.join(api_dir, "views.py"), "w", encoding="utf-8") as f:
        f.write(views_py.strip() + "\n")
        
    with open(os.path.join(api_dir, "urls.py"), "w", encoding="utf-8") as f:
        f.write(urls_py.strip() + "\n")
        
    # Create templates
    books_html = r"""
<h2>Book List</h2>
<ul>
  {% for book in books %}
    <li>{{ book.title }} - {{ book.author }} - ${{ book.price }}</li>
  {% endfor %}
</ul>
"""
    with open(os.path.join(tpl_dir, "books.html"), "w", encoding="utf-8") as f:
        f.write(books_html.strip() + "\n")

    cart_html = r"""
<h2>Your Cart</h2>
<ul>
  {% for item in items %}
    <li>Book ID: {{ item.book_id }} | Qty: {{ item.quantity }} | Price: {{ item.unit_price }}</li>
  {% endfor %}
</ul>
"""
    with open(os.path.join(tpl_dir, "cart.html"), "w", encoding="utf-8") as f:
        f.write(cart_html.strip() + "\n")

    orders_html = r"""
<h2>Your Orders</h2>
<ul>
  {% for order in orders %}
    <li>Order ID: {{ order.id }} | Status: {{ order.status }} | Total: ${{ order.total_amount }}</li>
  {% endfor %}
</ul>
"""
    with open(os.path.join(tpl_dir, "orders.html"), "w", encoding="utf-8") as f:
        f.write(orders_html.strip() + "\n")

    recommend_html = r"""
<h2>Book Recommendations</h2>
<ul>
  {% for rec in recommendations %}
    <li>Book ID: {{ rec.book_id }} | Score: {{ rec.score }} | Reason: {{ rec.reason }}</li>
  {% endfor %}
</ul>
"""
    with open(os.path.join(tpl_dir, "recommend.html"), "w", encoding="utf-8") as f:
        f.write(recommend_html.strip() + "\n")

if __name__ == '__main__':
    write_gateway()
    print("Gateway generated")
