# Django speed clinic

[![Tests](https://github.com/srathi17/django-speed-clinic/actions/workflows/tests.yml/badge.svg)](https://github.com/srathi17/django-speed-clinic/actions/workflows/tests.yml)

Four Django pages that got slow as the data grew, and the same four pages fixed.
Both versions return the same data from the same PostgreSQL database.

| Page | Before | After | Queries | Faster |
|---|---:|---:|---:|---:|
| Book list | 60.6 ms | 2.3 ms | 201 → 1 | 26× |
| Search | 47.5 ms | 9.1 ms | 1 → 1 | 5× |
| Deep pages (page 3,000) | 34.6 ms | 1.2 ms | 2 → 1 | 29× |
| Best sellers report | 526.5 ms | 15.9 ms | 2 → 3 | 33× |

Median of 20 runs on a laptop, with 200,000 books, 1,000,000 reviews and 1,000,000 sales.
The database runs on the same machine. On a real server every query also has to cross the
network, so a page that makes 201 of them suffers more than it does here.

![The demo page, with before and after bars for each case](docs/screenshot.jpg)

## What was wrong, and the fix

The code is in two files you can read side by side: [`shop/slow.py`](shop/slow.py) and [`shop/fixed.py`](shop/fixed.py).

**Book list.** For each of the 50 books, the page went back to the database for the author, the
publisher, the reviews and the review count. Now one query joins the first two and works out the
rest, so adding books to the page no longer adds queries.

**Search.** It looked for the text in the book title *or* the author's name. Because the two
columns live in different tables, PostgreSQL couldn't use the text index on titles and checked every
book. Now each table is searched separately and the results are combined.

**Deep pages.** To show page 3,000, PostgreSQL read 150,000 books and threw almost all of them away.
Now the page remembers the last book shown and continues from there, straight from an index.

**Best sellers report.** It loaded every sale of the month into Python to add them up. Now
PostgreSQL does the adding and sends back ten rows. It uses one more query than before and is still
33 times faster, which is a good reminder to measure time and not only count queries.

## What the fixes cost

- **Search is slower for very common words.** "lighthouse" matches 8,293 books. The old version finds
  50 of them almost at once and stops (3.4 ms), while the new one collects every match first
  (11.3 ms). Rare words are where it pays off: a search with no match went from 160 ms to 4 ms.
- **Deep pages lose the page numbers.** You get "next", but not "jump to page 3,000" or a total count.
  That suits a feed, not every admin screen.
- **Indexes take disk space and slow down writes a little.** I first added a text index on author names
  too, then removed it: with 5,000 authors, PostgreSQL never used it.

## How I know the pages still work

The [tests](tests) check that:

- the slow and fixed versions return the same data, including empty results, the last page and books without reviews
- each fixed page keeps its query count
- the search and the deep pages can use their indexes

They don't check timings, because those change from one machine to the next.

## Run it

You need Docker and Python 3.12 or newer.

```bash
docker compose up -d --wait
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed        # about 30 seconds
python manage.py runserver
```

Open http://127.0.0.1:8000 and press **Run both now** to time both versions yourself.

```bash
python manage.py benchmark   # measure again and update docs/results.json
pytest                       # run the tests
```

All books, people and sales are made up by [`seed`](shop/management/commands/seed.py).
This is a demo, so the settings are for local use only.

## Built with

Python, Django, Django REST Framework and PostgreSQL. MIT licence.
