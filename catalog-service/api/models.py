from django.db import models

class Category(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)

class Tag(models.Model):
    name = models.CharField(max_length=100)
