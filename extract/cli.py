import argparse
import logging
from datetime import UTC, date, datetime, timedelta

import requests

from extract.land import land
from extract.usgs import fetch_day

log = logging.getLogger("extract")


def daterange(start: date, end: date):
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def run(start: date, end: date) -> int:
    session = requests.Session()
    landed = 0
    failures = []

    for day in daterange(start, end):
        try:
            params, response = fetch_day(day, session=session)
            path = land(day, params, response)
            landed += 1
            log.info("landed %s (%d events)", path, len(response["features"]))
        except Exception as e:  # noqa: BLE001 - keep going if one day fails
            failures.append(f"{day}: {e}")
            log.error("failed %s: %s", day, e)

    log.info("landed %d files, %d failures", landed, len(failures))
    if failures:
        raise SystemExit(f"{len(failures)} extract(s) failed:\n" + "\n".join(failures))
    return landed


def main():
    today = datetime.now(UTC).date()
    parser = argparse.ArgumentParser(description="Land USGS earthquake data in bronze.")
    parser.add_argument("--start", type=date.fromisoformat, default=today)
    parser.add_argument("--end", type=date.fromisoformat, default=None)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run(args.start, args.end or args.start)


if __name__ == "__main__":
    main()