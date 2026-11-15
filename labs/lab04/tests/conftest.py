import pytest


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch):
    """Видаляє ключ API та забороняє справжні мережеві запити Requests."""
    monkeypatch.delenv("NVD_API_KEY", raising=False)
    monkeypatch.delattr("requests.sessions.Session.request")
