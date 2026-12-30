"""Append co-retrieved BankFind revisions through the existing ingestion ledger."""
import argparse
from datetime import date
import requests

from banking_pipeline.api import Client, FIELDS, InvalidExtract
from banking_pipeline.database import connect, ingest

EXTRA = """INSFDIC BKCLASS ACTIVE ASSET2 EQ2 LNLSGRJ LNLSGR2 NETINCQ ROAQ ROEQ
EEFFQ IEFFQ EEFFQR NIMYQ NCLNLSR NTLNLSQR NTLNLSQ EQCMRG EQCREST""".split()


class Combined(Client):
    def params(self, period):
        return dict(super().params(period), fields=','.join(FIELDS + EXTRA))

    def extract(self, period, counts):
        rows = super().extract(period, counts)
        for row in rows:
            d = row['data']
            if not set(EXTRA).issubset(d) or d['INSFDIC'] not in (0, 1) or not d['BKCLASS']:
                counts['rejected'] += 1
                raise InvalidExtract('incomplete supplemental projection')
        return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--period', type=date.fromisoformat)
    parser.add_argument('--refresh', action='store_true')
    args = parser.parse_args()
    with connect() as db, requests.Session() as session:
        client = Combined(session, batch=5000, timeout=120)
        periods = dict(db.execute("""select distinct on(period) period,parameters->>'fields'
            from raw.ingestion_runs where endpoint='financials' and status='success'
            order by period,revision desc""").fetchall())
        if args.period and args.period not in periods:
            parser.error('load the financial period first')
        for day in ([args.period] if args.period else periods):
            if args.refresh or periods[day] != client.params(day)['fields']:
                ingest(client, day, 'refresh')


if __name__ == '__main__':
    main()
