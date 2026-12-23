from django.contrib.postgres.indexes import GinIndex, OpClass
from django.db import models
from django.db.models.functions import Upper


class Author(models.Model):
    name = models.CharField(max_length=120)


class Publisher(models.Model):
    name = models.CharField(max_length=120)


class Book(models.Model):
    title = models.CharField(max_length=200)
    author = models.ForeignKey(Author, on_delete=models.CASCADE, related_name="books")
    publisher = models.ForeignKey(Publisher, on_delete=models.CASCADE, related_name="books")
    published_on = models.DateField()

    class Meta:
        indexes = [
            # `icontains` runs UPPER(title) LIKE '%...%'. A normal index can't help
            # with a leading %, a trigram index can.
            GinIndex(OpClass(Upper("title"), name="gin_trgm_ops"), name="book_title_trgm"),
            # Matches the "newest first" order exactly, including the tie-breaker.
            models.Index(fields=["-published_on", "-id"], name="book_newest"),
        ]


class Review(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="reviews")
    stars = models.PositiveSmallIntegerField()


class Sale(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="sales")
    sold_on = models.DateField()
    copies = models.PositiveSmallIntegerField()

    class Meta:
        indexes = [
            # `include` lets PostgreSQL answer the best-sellers query from the index alone.
            models.Index(fields=["sold_on"], include=["book", "copies"], name="sale_day_covering"),
        ]
