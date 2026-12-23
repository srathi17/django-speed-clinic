import pytest

from shop import views

pytestmark = pytest.mark.django_db


def test_home_shows_all_four_cases(client):
    page = client.get("/").content.decode()
    for title in ["Book list", "Search", "Deep pages", "Best sellers report"]:
        assert f"<h2>{title}</h2>" in page


def test_home_before_any_benchmark(client, monkeypatch, tmp_path):
    monkeypatch.setattr(views, "RESULTS", tmp_path / "missing.json")
    assert "No saved numbers yet" in client.get("/").content.decode()


@pytest.mark.parametrize("after", ["nonsense", "2026-13-40_5", "2026-01-01_x", "_"])
def test_bad_cursor_gets_a_clear_error(client, after):
    response = client.get("/api/fixed/new-books/", {"after": after})
    assert response.status_code == 400
    assert "after" in response.json()
