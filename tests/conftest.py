import pytest
from django.core.management import call_command


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    """Load a small set of the demo data once for all tests."""
    with django_db_blocker.unblock():
        call_command("seed", books=2_000, verbosity=0)
