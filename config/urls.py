from django.urls import path

from shop import fixed, slow, views

urlpatterns = [
    path("", views.home),
    path("api/slow/catalogue/", slow.catalogue),
    path("api/fixed/catalogue/", fixed.catalogue),
    path("api/slow/search/", slow.search),
    path("api/fixed/search/", fixed.search),
    path("api/slow/new-books/", slow.new_books),
    path("api/fixed/new-books/", fixed.new_books),
    path("api/slow/best-sellers/", slow.best_sellers),
    path("api/fixed/best-sellers/", fixed.best_sellers),
]
