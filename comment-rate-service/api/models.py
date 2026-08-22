from django.db import models


class Review(models.Model):
    customer_id = models.IntegerField()
    product_id = models.IntegerField()
    rating = models.IntegerField()
    comment = models.TextField(blank=True)
    username = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('customer_id', 'product_id')

    def __str__(self):
        return f"Review by {self.customer_id} for product {self.product_id} - {self.rating}★"
