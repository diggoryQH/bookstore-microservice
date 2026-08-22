from django.db import models


class Recommendation(models.Model):
    """Legacy Postgres model – kept for backward-compatibility with frontend."""
    customer_id = models.IntegerField()
    product_id = models.IntegerField()
    score = models.FloatField()
    reason = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Rec(customer={self.customer_id}, product={self.product_id}, score={self.score})"


class InteractionLog(models.Model):
    """
    Persisted interaction log (Postgres) – serves as audit trail.
    The real-time graph data is in Neo4j.
    """
    user_id = models.IntegerField(db_index=True)
    product_id = models.IntegerField(db_index=True)
    action = models.CharField(max_length=20)  # click | cart | purchase
    weight = models.FloatField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
