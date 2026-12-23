"""Four endpoints written the way they often end up in real projects.

Each one works and looks harmless with a few hundred rows. `fixed.py` has the
same four endpoints, returning the same data, without the problem.
"""

from collections import Counter
from datetime import timedelta

from django.db.models import Max, Q
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Book, Sale

PAGE_SIZE = 50


class BookCardSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.name")
    publisher = serializers.CharField(source="publisher.name")
    stars = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()

    class Meta:
        model = Book
        fields = ["id", "title", "author", "publisher", "stars", "review_count"]

    def get_stars(self, book):
        reviews = book.reviews.all()
        if not reviews:
            return None
        return round(sum(review.stars for review in reviews) / len(reviews), 1)

    def get_review_count(self, book):
        return book.reviews.count()


@api_view()
def catalogue(request):
    """Problem: every book on the page asks the database four more questions."""
    books = Book.objects.order_by("id")[:PAGE_SIZE]
    return Response({"results": BookCardSerializer(books, many=True).data})


@api_view()
def search(request):
    """Problem: one OR across two tables, so the text index on titles can't be used."""
    term = request.query_params.get("q", "")
    books = (
        Book.objects.filter(Q(title__icontains=term) | Q(author__name__icontains=term))
        .select_related("author")
        .order_by("id")[:PAGE_SIZE]
    )
    return Response({"results": [{"id": b.id, "title": b.title, "author": b.author.name} for b in books]})


@api_view()
def new_books(request):
    """Problem: page 3,000 reads and throws away the 2,999 pages before it."""
    page = int(request.query_params.get("page", 1))
    books = Book.objects.order_by("-published_on", "-id")
    start = (page - 1) * PAGE_SIZE
    return Response(
        {
            "count": books.count(),
            "results": list(books.values("id", "title", "published_on")[start : start + PAGE_SIZE]),
        }
    )


@api_view()
def best_sellers(request):
    """Problem: loads every sale of the month into Python just to add them up."""
    last_day = Sale.objects.aggregate(day=Max("sold_on"))["day"]
    copies, titles = Counter(), {}
    for sale in Sale.objects.filter(sold_on__gt=last_day - timedelta(days=30)).select_related("book"):
        copies[sale.book_id] += sale.copies
        titles[sale.book_id] = sale.book.title
    top = sorted(copies.items(), key=lambda item: (-item[1], item[0]))[:10]
    return Response({"results": [{"id": pk, "title": titles[pk], "copies": n} for pk, n in top]})
