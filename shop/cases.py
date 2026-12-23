"""The four cases, in one place, for the benchmark, the web page and the tests."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    key: str
    title: str
    problem: str
    fix: str
    slow_url: str
    fixed_url: str


DEEP_PAGE = 3000

CASES = [
    Case(
        key="catalogue",
        title="Book list",
        problem="Every book on the page asks the database four more questions.",
        fix="Join the author and publisher, and let the database work out the averages.",
        slow_url="/api/slow/catalogue/",
        fixed_url="/api/fixed/catalogue/",
    ),
    Case(
        key="search",
        title="Search",
        problem="One OR across two tables, so the text index on titles can't be used.",
        fix="Search titles and authors separately, so titles can use their index, then combine.",
        slow_url="/api/slow/search/?q=amber+lighthouse+of+lisbon",
        fixed_url="/api/fixed/search/?q=amber+lighthouse+of+lisbon",
    ),
    Case(
        key="new-books",
        title="Deep pages",
        problem=f"Page {DEEP_PAGE:,} reads and throws away every page before it.",
        fix="Remember the last book shown and continue from there.",
        slow_url=f"/api/slow/new-books/?page={DEEP_PAGE}",
        # The cursor depends on the data, so `with_cursor` fills it in.
        fixed_url="/api/fixed/new-books/",
    ),
    Case(
        key="best-sellers",
        title="Best sellers report",
        problem="Loads every sale of the month into Python just to add them up.",
        fix="Group and add up inside PostgreSQL, and send back ten rows.",
        slow_url="/api/slow/best-sellers/",
        fixed_url="/api/fixed/best-sellers/",
    ),
]


def with_cursor(case, page=DEEP_PAGE):
    """Return the fixed URL that shows the same books as the slow URL."""
    from .models import Book
    from .slow import PAGE_SIZE

    if case.key != "new-books" or page < 2:
        return case.fixed_url
    newest_first = Book.objects.order_by("-published_on", "-id").values_list("published_on", "id")
    last_seen = newest_first[(page - 1) * PAGE_SIZE - 1 :].first()
    return f"{case.fixed_url}?after={last_seen[0]}_{last_seen[1]}" if last_seen else case.fixed_url
