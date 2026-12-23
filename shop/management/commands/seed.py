from django.core.management.base import BaseCommand
from django.db import connection, transaction

TABLES = "shop_author, shop_publisher, shop_book, shop_review, shop_sale"

FIRST = "Ada Bela Chidi Dalia Emre Farah Goran Hana Ines Jonas Kavya Liam Mira Nils Oona Pavel".split()
LAST = "Abara Brandt Castell Dovic Eklund Ferreira Gupta Hollis Ivanov Jansen Kovac Lindqvist Marsh".split()
ADJECTIVES = (
    "Amber Bitter Crooked Distant Electric Forgotten Gentle Hidden Idle Jagged Kindred Lonely Midnight "
    "Narrow Orchard Paper Quiet Restless Silver Tangled Unlit Velvet Wandering Yellow"
).split()
NOUNS = (
    "Anchor Bridge Compass Doorway Engine Ferry Garden Harbour Island Journal Kitchen Lighthouse Mirror "
    "Notebook Orchestra Pocket Quarry River Staircase Telescope Umbrella Valley Window Workshop"
).split()
PLACES = (
    "Bergen Cusco Dakar Fez Galway Hanoi Izmir Jaipur Kyoto Lisbon Mombasa Naples Oslo Porto Riga".split()
)


class Command(BaseCommand):
    help = "Fill the database with made-up books, reviews and sales. Same data every time."

    def add_arguments(self, parser):
        parser.add_argument("--books", type=int, default=200_000)

    @transaction.atomic
    def handle(self, *args, books, **options):
        sizes = {
            "authors": max(books // 40, 20),
            "publishers": 200,
            "books": books,
            "reviews": books * 5,
            "sales": books * 5,
        }
        words = {
            "first": FIRST,
            "last": LAST,
            "adjectives": ADJECTIVES,
            "nouns": NOUNS,
            "places": PLACES,
        }
        with connection.cursor() as cursor:
            cursor.execute(f"TRUNCATE {TABLES} RESTART IDENTITY")
            cursor.execute("SELECT setseed(0.42)")
            for statement in STATEMENTS:
                cursor.execute(statement, sizes | words)
        # Fresh statistics, so PostgreSQL plans with the real row counts.
        with connection.cursor() as cursor:
            cursor.execute(f"ANALYZE {TABLES}")
        self.stdout.write(self.style.SUCCESS(", ".join(f"{count:,} {name}" for name, count in sizes.items())))


def pick(words):
    return f"(%({words})s::text[])[1 + floor(random() * cardinality(%({words})s::text[]))::int]"


STATEMENTS = [
    f"""INSERT INTO shop_author (name)
        SELECT {pick("first")} || ' ' || {pick("last")} || ' ' || n
        FROM generate_series(1, %(authors)s) n""",
    """INSERT INTO shop_publisher (name)
        SELECT 'Publisher ' || n FROM generate_series(1, %(publishers)s) n""",
    f"""INSERT INTO shop_book (title, author_id, publisher_id, published_on)
        SELECT 'The ' || {pick("adjectives")} || ' ' || {pick("nouns")} || ' of ' || {pick("places")},
               1 + floor(random() * %(authors)s)::int,
               1 + floor(random() * %(publishers)s)::int,
               DATE '2026-11-30' - floor(random() * 9000)::int
        FROM generate_series(1, %(books)s)""",
    """INSERT INTO shop_review (book_id, stars)
        SELECT 1 + floor(random() * %(books)s)::int, 1 + floor(random() * 5)::int
        FROM generate_series(1, %(reviews)s)""",
    # Cubing the random number makes a few books sell a lot and most sell little.
    """INSERT INTO shop_sale (book_id, sold_on, copies)
        SELECT 1 + floor(power(random(), 3) * %(books)s)::int,
               DATE '2026-11-30' - floor(random() * 365)::int,
               1 + floor(random() * 3)::int
        FROM generate_series(1, %(sales)s)""",
]
