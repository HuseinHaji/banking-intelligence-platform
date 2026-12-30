"""One independently recoverable transaction per quarter."""
import argparse
import logging
from calendar import monthrange
from datetime import date

import requests

from .api import Client
from .database import connect, ingest


def quarters(start, end):
    for day in (start, end):
        if (day.month, day.day) not in ((3, 31), (6, 30), (9, 30), (12, 31)):
            raise ValueError("expected quarter end")
    if start > end:
        raise ValueError("reversed range")
    while start <= end:
        yield start
        month = start.month % 12 + 3
        year = start.year + (month == 3)
        start = date(year, month, monthrange(year, month)[1])


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["institutions", "quarter", "backfill", "status"])
    parser.add_argument("--report-date", type=date.fromisoformat)
    parser.add_argument("--start", type=date.fromisoformat, default=date(2015, 3, 31))
    parser.add_argument("--end", type=date.fromisoformat)
    parser.add_argument("--batch", type=int, default=1000)
    parser.add_argument("--rate", type=float, default=1)
    parser.add_argument("--timeout", type=float, default=60)
    modes = parser.add_mutually_exclusive_group()
    for flag in ("resume", "refresh", "dry-run"):
        modes.add_argument("--" + flag, dest="mode", action="store_const", const=flag)
    args = parser.parse_args(argv)
    if args.report_date and args.command != "quarter":
        parser.error("--report-date applies only to quarter")
    if args.command != "backfill" and (args.end or args.start != date(2015, 3, 31)):
        parser.error("--start and --end apply only to backfill")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if args.command == "status":
        with connect() as db:
            for row in db.execute("SELECT run_id,endpoint,period,status,expected,retrieved,rejected,loaded,"
                                  "elapsed,error FROM raw.ingestion_runs ORDER BY revision DESC"):
                print(*row)
        return
    with requests.Session() as session:
        client = Client(session, args.batch, args.rate, args.timeout)
        if args.command == "institutions":
            return ingest(client, None, args.mode or "refresh")
        if args.command == "quarter":
            if not args.report_date:
                parser.error("--report-date required")
            start = end = args.report_date
        else:
            start, end = args.start, args.end or client.latest()
        for period in quarters(start, end):
            ingest(client, period, args.mode or "resume")


if __name__ == "__main__":
    main()
