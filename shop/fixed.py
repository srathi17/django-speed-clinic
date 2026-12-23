"""The same four endpoints as `slow.py`, returning the same data, faster."""

from datetime import date, timedelta

from django.db.models import Avg, Count, Max, OuterRef, Q, Subquery, Sum
from django.db.models.functions import Coalesce
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import Author, Book, Review, Sale

PAGE_SIZE = 50


class BookCardSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.name")
    publisher = serializers.CharField(source="publisher.name")
    stars = serializers.SerializerMethodField()
    review_count = serializers.IntegerField()

    class Meta:
        model = Book
        fields = ["id", "title", "author", "publisher", "stars", "review_count"]

    def get_stars(self, book):
        return None if book.average_stars is None else round(book.average_stars, 1)


@api_view()
def catalogue(request):
    """Fix: join the author and publisher, and let the database do the averages."""
    reviews = Review.objects.filter(book=OuterRef("pk")).order_by().values("book")
    books = (
        Book.objects.select_related("author", "publisher")
        .annotate(
            average_stars=Subquery(reviews.annotate(value=Avg("stars")).values("value")),
            review_count=Coalesce(Subquery(reviews.annotate(value=Count("id")).values("value")), 0),
        )
        .order_by("id")[:PAGE_SIZE]
    )
    return Response({"results": BookCardSerializer(books, many=True).data})


@api_view()
def search(request):
    """Fix: search titles and authors separately, so titles can use their index, then combine."""
    term = request.query_params.get("q", "")
    by_title = Book.objects.filter(title__icontains=term).values("id")
    by_author = Book.objects.filter(
        author__in=Author.objects.filter(name__icontains=term).values("id")
    ).values("id")
    books = (
        Book.objects.filter(id__in=by_title.union(by_author))
        .select_related("author")
        .order_by("id")[:PAGE_SIZE]
    )
    return Response({"results": [{"id": b.id, "title": b.title, "author": b.author.name} for b in books]})


@api_view()
def new_books(request):
    """Fix: remember the last book shown and continue from there.

    The trade-off: you get "next page" but not "jump to page 3,000", and no total
    count. That suits feeds and infinite scroll, not every screen.
    """
    books = Book.objects.order_by("-published_on", "-id")
    if after := request.query_params.get("after"):
        try:
            day, pk = after.split("_")
            day, pk = date.fromisoformat(day), int(pk)
        except ValueError as error:
            raise ValidationError({"after": "Use the `next` value from the previous page."}) from error
        books = books.filter(Q(published_on__lt=day) | Q(published_on=day, id__lt=pk), published_on__lte=day)
    rows = list(books.values("id", "title", "published_on")[:PAGE_SIZE])
    last = rows[-1] if len(rows) == PAGE_SIZE else None
    return Response({"next": f"{last['published_on']}_{last['id']}" if last else None, "results": rows})


@api_view()
def best_sellers(request):
    """Fix: group and add up inside PostgreSQL, and send back ten rows."""
    last_day = Sale.objects.aggregate(day=Max("sold_on"))["day"]
    top = (
        Sale.objects.filter(sold_on__gt=last_day - timedelta(days=30))
        .values("book_id")
        .annotate(total=Sum("copies"))
        .order_by("-total", "book_id")[:10]
    )
    titles = Book.objects.in_bulk([row["book_id"] for row in top])
    return Response(
        {
            "results": [
                {"id": row["book_id"], "title": titles[row["book_id"]].title, "copies": row["total"]}
                for row in top
            ]
        }
    )
