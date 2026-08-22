from django.db import models

class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('payment_reserved', 'Payment Reserved'),
        ('shipping_reserved', 'Shipping Reserved'),
        ('confirmed', 'Confirmed'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('payment_failed', 'Payment Failed'),
        ('shipping_failed', 'Shipping Failed'),
        ('cancelled', 'Cancelled'),
        ('compensation_complete', 'Compensation Complete'),
    ]
    customer_id = models.IntegerField()
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='pending')
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=50)
    shipping_address = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product_id = models.IntegerField()
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

class SagaLog(models.Model):
    """Tracks each step in the Saga orchestration for auditing and debugging."""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='saga_logs')
    step = models.CharField(max_length=50)
    status = models.CharField(max_length=20)
    detail = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
