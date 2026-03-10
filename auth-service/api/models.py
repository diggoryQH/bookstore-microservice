from django.db import models
import hashlib, os

class User(models.Model):
    ROLE_CHOICES = [
        ('customer', 'Customer'),
        ('manager', 'Manager'),
    ]
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255)
    salt = models.CharField(max_length=64)
    name = models.CharField(max_length=255)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    customer_id = models.IntegerField(null=True, blank=True)  # linked customer-service ID
    created_at = models.DateTimeField(auto_now_add=True)

    def set_password(self, raw_password):
        self.salt = os.urandom(32).hex()
        self.password_hash = hashlib.sha256(
            (self.salt + raw_password).encode()
        ).hexdigest()

    def check_password(self, raw_password):
        return self.password_hash == hashlib.sha256(
            (self.salt + raw_password).encode()
        ).hexdigest()

    def __str__(self):
        return f"{self.name} ({self.email}) [{self.role}]"
