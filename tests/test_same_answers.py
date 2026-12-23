"""A fix is only a fix if the page still shows the same thing."""

import pytest

from shop.cases import CASES, with_cursor
from shop.models import Author, Book, Publisher
from shop.slow import PAGE_SIZE

pytestmark = pytest.mark.django_db
NEW_BOOKS = next(case for case in CASES if case.key == "new-books")


def results(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return response.json()["results"]


def test_catalogue(client):
    books = results(client, "/api/fixed/catalogue/")
    assert len(books) == PAGE_SIZE
    assert books == results(client, "/api/slow/catalogue/")


def test_catalogue_with_a_book_nobody_reviewed(client):
    # Id 0 puts it first in the list.
    Book.objects.create(
        id=0,
        title="Brand new",
        author=Author.objects.first(),
        publisher=Publisher.objects.first(),
        published_on="2026-11-30",
    )
    first = results(client, "/api/fixed/catalogue/")[0]
    assert (first["title"], first["stars"], first["review_count"]) == ("Brand new", None, 0)
    assert first == results(client, "/api/slow/catalogue/")[0]


@pytest.mark.parametrize(
    "term", ["lighthouse", "LIGHTHOUSE", "ferreira", "of lisbon", "no such book", "%", ""]
)
def test_search(client, term):
    fixed = client.get("/api/fixed/search/", {"q": term}).json()
    assert fixed == client.get("/api/slow/search/", {"q": term}).json()


def test_search_finds_titles_and_authors(client):
    assert results(client, "/api/fixed/search/?q=lighthouse")
    assert results(client, "/api/fixed/search/?q=ferreira")


@pytest.mark.parametrize("page", [1, 2, 17, 40, 41])
def test_new_books(client, page):
    # 2,000 books make 40 pages, so page 41 is empty.
    slow = results(client, f"/api/slow/new-books/?page={page}")
    assert len(slow) == (0 if page == 41 else PAGE_SIZE)
    assert results(client, with_cursor(NEW_BOOKS, page)) == slow


def test_following_next_shows_every_book_once(client):
    url, seen = "/api/fixed/new-books/", []
    while url:
        body = client.get(url).json()
        seen += [book["id"] for book in body["results"]]
        url = body["next"] and f"/api/fixed/new-books/?after={body['next']}"
    assert len(seen) == len(set(seen)) == 2_000


def test_best_sellers(client):
    top = results(client, "/api/fixed/best-sellers/")
    assert len(top) == 10
    assert top == results(client, "/api/slow/best-sellers/")
