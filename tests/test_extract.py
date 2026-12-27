from datetime import date

import pytest
import requests

from extract import usgs
from extract.config import MAX_EVENTS
from extract.land import bronze_path, land

DAY = date(2026, 12, 21)


class FakeResponse:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeSession:
    """Returns the given responses in order and counts how many requests were made."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    def get(self, url, params=None, timeout=None):
        self.calls += 1
        return self.responses.pop(0)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    """Skip the real backoff waits so retry tests run instantly."""
    monkeypatch.setattr(usgs.time, "sleep", lambda seconds: None)


def test_bronze_path_is_deterministic(tmp_path):
    assert bronze_path(DAY, root=tmp_path) == tmp_path / "dt=2026-12-21" / "earthquakes.json"


def test_params_cover_one_full_utc_day():
    params = usgs.build_params(DAY)
    assert params["starttime"] == "2026-12-21"
    assert params["endtime"] == "2026-12-22"


def test_retries_temporary_errors_then_succeeds():
    session = FakeSession([
        FakeResponse(429),
        FakeResponse(503),
        FakeResponse(200, {"features": []}),
    ])
    _, payload = usgs.fetch_day(DAY, session=session)
    assert payload == {"features": []}
    assert session.calls == 3


def test_client_errors_are_not_retried():
    session = FakeSession([FakeResponse(400)])
    with pytest.raises(requests.HTTPError):
        usgs.fetch_day(DAY, session=session)
    assert session.calls == 1