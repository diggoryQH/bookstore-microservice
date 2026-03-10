from rest_framework import serializers
from .models import Book, Publisher


class PublisherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Publisher
        fields = '__all__'


class BookSerializer(serializers.ModelSerializer):
    publisher_name = serializers.CharField(
        source='publisher.name', read_only=True, default=None
    )

    class Meta:
        model = Book
        fields = '__all__'
