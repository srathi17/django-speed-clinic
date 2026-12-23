import json
import platform
from statistics import median
from time import perf_counter

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext, override_settings

from shop.cases import CASES, with_cursor
from shop.models import Book, Review, Sale

RESULTS = settings.BASE_DIR / "docs" / "results.json"


class Command(BaseCommand):
    help = "Time the slow and fixed endpoints and save the numbers to docs/results.json."

    def add_arguments(self, parser):
        parser.add_argument("--runs", type=int, default=20)

    # With DEBUG on, Django records every query, which would make the slow side look worse than it is.
    @override_settings(DEBUG=False)
    def handle(self, *args, runs, **options):
        if not Book.objects.exists():
            raise CommandError("No data yet. Run `python manage.py seed` first.")
        with connection.cursor() as cursor:
            cursor.execute("SHOW server_version")
            postgres = cursor.fetchone()[0].split()[0]

        results = {
            "runs": runs,
            "python": platform.python_version(),
            "postgres": postgres,
            "machine": f"{platform.system()} {platform.machine()}".replace("Darwin", "macOS"),
            "rows": {
                "books": Book.objects.count(),
                "reviews": Review.objects.count(),
                "sales": Sale.objects.count(),
            },
            "cases": {},
        }
        self.stdout.write(f"{'':22}{'before':>12}{'after':>12}{'queries':>14}")
        for case in CASES:
            slow = self.measure(case.slow_url, runs)
            fixed = self.measure(with_cursor(case), runs)
            results["cases"][case.key] = {"slow": slow, "fixed": fixed}
            self.stdout.write(
                f"{case.title:22}{slow['ms']:>9.1f} ms{fixed['ms']:>9.1f} ms"
                f"{slow['queries']:>8} -> {fixed['queries']}"
            )
        RESULTS.write_text(json.dumps(results, indent=2) + "\n")

    def measure(self, url, runs):
        client = Client()
        with CaptureQueriesContext(connection) as captured:  # also warms the cache
            self.get(client, url)
        queries = len(captured)  # read it now, the next request clears the log
        times = []
        for _ in range(runs):
            start = perf_counter()
            self.get(client, url)
            times.append((perf_counter() - start) * 1000)
        return {"ms": round(median(times), 1), "worst_ms": round(max(times), 1), "queries": queries}

    def get(self, client, url):
        response = client.get(url)
        if response.status_code != 200:
            raise CommandError(f"{url} returned {response.status_code}")
