"""Keep the fixes fixed. Query counts and plans are steady, timings on a shared machine are not."""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from shop.cases import CASES, with_cursor

pytestmark = pytest.mark.django_db
FIXED_QUERIES = {"catalogue": 1, "search": 1, "new-books": 1, "best-sellers": 3}


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.key)
def test_query_count(client, case, django_assert_num_queries):
    url = with_cursor(case, page=3)
    with django_assert_num_queries(FIXED_QUERIES[case.key]):
        client.get(url)


def test_slow_catalogue_really_is_slow(client, django_assert_num_queries):
    with django_assert_num_queries(1 + 50 * 4):
        client.get("/api/slow/catalogue/")


def plan_for(client, url, without):
    """Return PostgreSQL's plan for the page's query with some scan types switched off.

    The test tables are tiny, so PostgreSQL would rather read them from end to end. Switching
    that off shows whether the query is able to use an index at all.
    """
    with CaptureQueriesContext(connection) as captured:
        client.get(url)
    with connection.cursor() as cursor:
        for scan in without:
            cursor.execute(f"SET LOCAL enable_{scan} = off")
        cursor.execute("EXPLAIN " + captured[0]["sql"])
        return "\n".join(row[0] for row in cursor.fetchall())


ONLY_BITMAPS = ["seqscan", "indexscan", "indexonlyscan"]
SEARCH = "search/?q=amber+lighthouse+of+lisbon"


def test_search_uses_the_title_index(client):
    plan = plan_for(client, f"/api/fixed/{SEARCH}", without=ONLY_BITMAPS)
    assert "book_title_trgm" in plan


def test_slow_search_cannot_use_the_title_index(client):
    plan = plan_for(client, f"/api/slow/{SEARCH}", without=ONLY_BITMAPS)
    assert "book_title_trgm" not in plan


def test_new_books_uses_its_index(client):
    new_books = next(case for case in CASES if case.key == "new-books")
    plan = plan_for(client, with_cursor(new_books, page=3), without=["seqscan"])
    assert "book_newest" in plan
    assert "Sort" not in plan
