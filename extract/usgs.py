import logging
import random
import time
from datetime import date, timedelta

import requests

from extract.config import API_URL, MAX_EVENTS, MIN_MAGNITUDE

log = logging.getLogger(__name__)

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def build_params(day: date) -> dict:
    return {
        "format": "geojson",
        "starttime": day.isoformat(),
        "endtime": (day + timedelta(days=1)).isoformat(),
        "minmagnitude": MIN_MAGNITUDE,
        "orderby": "time",
    }


def check_not_truncated(data: dict) -> None:
    """Fail loudly if the response hit the API's result limit and may be incomplete."""
    count = len(data.get("features", []))
    if count >= MAX_EVENTS:
        raise RuntimeError(
            f"got {count} events, which hits the API limit of {MAX_EVENTS}; "
            "the day may be incomplete"
        )


def fetch_day(day: date, session=None, max_attempts: int = 5,
              base_delay: float = 1.0) -> tuple[dict, dict]:
    """Fetch one UTC day of earthquakes. Returns (request params, response JSON)."""
    session = session or requests.Session()
    params = build_params(day)
    error = None

    for attempt in range(1, max_attempts + 1):
        try:
            resp = session.get(API_URL, params=params, timeout=30)
        except (requests.ConnectionError, requests.Timeout) as e:
            error = e                                   # network problem: worth retrying
        else:
            if resp.status_code == 200:
                data = resp.json()
                check_not_truncated(data)
                return params, data
            if resp.status_code not in RETRYABLE_STATUS:
                resp.raise_for_status()                 # 400/404 etc: our fault, fail now
            error = f"HTTP {resp.status_code}"

        if attempt < max_attempts:
            delay = base_delay * 2 ** (attempt - 1) + random.uniform(0, 0.5)  # backoff + jitter
            log.warning("%s attempt %d failed (%s); retrying in %.1fs",
                        day, attempt, error, delay)
            time.sleep(delay)

    raise RuntimeError(f"{day}: gave up after {max_attempts} attempts ({error})")