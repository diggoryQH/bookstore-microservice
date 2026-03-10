import os

BASE_DIR = r"c:\bookstore-microservice"

SERVICES_DATA = {}

# 1. staff-service
SERVICES_DATA["staff-service"] = {
    "models.py": r"""
from django.db import models

class Staff(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=100, default='librarian')
    is_active = models.BooleanField(default=True)
""",
    "serializers.py": r"""
from rest_framework import serializers
from .models import Staff

class StaffSerializer(serializers.ModelSerializer):
    class Meta:
        model = Staff
        fields = '__all__'
""",
    "views.py": r"""
from rest_framework import viewsets
from .models import Staff
from .serializers import StaffSerializer

class StaffViewSet(viewsets.ModelViewSet):
    queryset = Staff.objects.all()
    serializer_class = StaffSerializer
""",
    "urls.py": r"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import StaffViewSet

router = DefaultRouter()
router.register(r'staffs', StaffViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
"""
}

# 2. manager-service
SERVICES_DATA["manager-service"] = {
    "models.py": r"""
from django.db import models

class Manager(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    department = models.CharField(max_length=100)
""",
    "serializers.py": r"""
from rest_framework import serializers
from .models import Manager

class ManagerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Manager
        fields = '__all__'
""",
    "views.py": r"""
from rest_framework import viewsets
from .models import Manager
from .serializers import ManagerSerializer

class ManagerViewSet(viewsets.ModelViewSet):
    queryset = Manager.objects.all()
    serializer_class = ManagerSerializer
""",
    "urls.py": r"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ManagerViewSet

router = DefaultRouter()
router.register(r'managers', ManagerViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
"""
}

# 3. customer-service
SERVICES_DATA["customer-service"] = {
    "models.py": r"""
from django.db import models

class Customer(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
""",
    "serializers.py": r"""
from rest_framework import serializers
from .models import Customer

class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = '__all__'
""",
    "views.py": r"""
from rest_framework import viewsets
from .models import Customer
from .serializers import CustomerSerializer
import requests

CART_SERVICE_URL = "http://cart-service:8000"

class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    
    def perform_create(self, serializer):
        customer = serializer.save()
        try:
            requests.post(f"{CART_SERVICE_URL}/carts/", json={"customer_id": customer.id}, timeout=5)
        except requests.RequestException:
            pass # Ignore if cart creation fails during customer creation
""",
    "urls.py": r"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CustomerViewSet

router = DefaultRouter()
router.register(r'customers', CustomerViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
"""
}

# 4. catalog-service
SERVICES_DATA["catalog-service"] = {
    "models.py": r"""
from django.db import models

class Category(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)

class Tag(models.Model):
    name = models.CharField(max_length=100)
""",
    "serializers.py": r"""
from rest_framework import serializers
from .models import Category, Tag

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'

class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = '__all__'
""",
    "views.py": r"""
from rest_framework import viewsets
from .models import Category, Tag
from .serializers import CategorySerializer, TagSerializer

class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

class TagViewSet(viewsets.ModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
""",
    "urls.py": r"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CategoryViewSet, TagViewSet

router = DefaultRouter()
router.register(r'categories', CategoryViewSet)
router.register(r'tags', TagViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
"""
}

# 5. book-service
SERVICES_DATA["book-service"] = {
    "models.py": r"""
from django.db import models

class Book(models.Model):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    isbn = models.CharField(max_length=20, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField(default=0)
    category_id = models.IntegerField()
    description = models.TextField(blank=True)
    published_date = models.DateField(null=True, blank=True)
""",
    "serializers.py": r"""
from rest_framework import serializers
from .models import Book

class BookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = '__all__'
""",
    "views.py": r"""
from rest_framework import viewsets
from .models import Book
from .serializers import BookSerializer

class BookViewSet(viewsets.ModelViewSet):
    serializer_class = BookSerializer

    def get_queryset(self):
        queryset = Book.objects.all()
        category_id = self.request.query_params.get('category_id')
        if category_id is not None:
            queryset = queryset.filter(category_id=category_id)
        return queryset
""",
    "urls.py": r"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import BookViewSet

router = DefaultRouter()
router.register(r'books', BookViewSet, basename='book')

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
    print("Part 1 generated")
