"""Read-only, targeted BankFind corroboration. No warehouse updates."""
import csv
from pathlib import Path
import requests
from banking_pipeline.api import Client
from banking_pipeline.database import connect


def main():
    with connect() as db, requests.Session() as session:
        client = Client(session)
        periods = db.execute("""select report_date,array_agg(distinct cert) from p31_candidate.mart_validation
          where metric in ('income','chargeoff') and discrepancy group by report_date order by report_date""")
        fields = 'CERT REPDTE NETINC NETINCQ NTLNLS NTLNLSQ NTLNLSQR LNLSGR2 EQCMRG EQCREST'.split()
        with Path('docs/phase31/filings.csv').open('x') as out:
            writer = csv.DictWriter(out,fields,extrasaction='ignore')
            writer.writeheader()
            for day,certs in periods:
                filters = 'REPDTE:'+day.strftime('%Y%m%d')+' AND ('+' OR '.join(f'CERT:{c}' for c in certs)+')'
                result = client.request('financials',dict(filters=filters,fields=','.join(fields),limit=1000))
                rows = [r['data'] for r in result['data']]
                if len(rows)!=len(certs) or {r['CERT'] for r in rows}!=set(certs):
                    raise ValueError(day)
                writer.writerows(rows)
                out.flush()


if __name__ == '__main__':
    main()
