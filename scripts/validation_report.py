"""Export every requested exception with separately retrieved FDIC evidence."""
import csv
from collections import Counter
from decimal import Decimal
from pathlib import Path
from banking_pipeline.database import connect

OUT = Path('docs/phase31')


def main():
    with (OUT/'filings.csv').open() as src:
        filings = {(int(r['CERT']),r['REPDTE']):r for r in csv.DictReader(src)}
    totals = Counter()
    with connect() as db, (OUT/'exceptions.csv').open('w') as dst:
        results = db.execute("""select v.cert,v.report_date,metric,calc,official,absolute_difference,
            relative_difference,materiality,suspected_cause,evidence::text,validation_status,
            net_chargeoffs_ytd,net_income_ytd from p31_candidate.mart_validation v
            join p31_candidate.fct_bank_financials using(cert,report_date)
            where discrepancy or (metric='income' and calc is null and official is not null)
            order by metric,cert,report_date""")
        writer = csv.writer(dst)
        writer.writerow([c.name for c in results.description]+['additional_evidence'])
        for values in results:
            cert,day,metric,calc,official = values[:5]
            extra = ''
            row = list(values)
            if calc is not None and metric in ('income','chargeoff'):
                r = filings[cert,day.strftime('%Y%m%d')]
                extra = f"EQCMRG={r['EQCMRG']}, EQCREST={r['EQCREST']}"
                if metric == 'income':
                    if Decimal(r['NETINC']) != row[-1] or Decimal(r['NETINCQ']) != official:
                        totals['changed income'] += 1
                    elif Decimal(r['EQCMRG'] or 0):
                        totals['merger signal'] += 1
                        row[8] = 'merger-related equity movement; accounting treatment unconfirmed'
                else:
                    extra += f", NTLNLSQ={r['NTLNLSQ']}, LNLSGR2={r['LNLSGR2']}"
                    if Decimal(r['NTLNLS']) == row[-2] and Decimal(r['NTLNLSQR']) == official and Decimal(r['LNLSGR2'])>0:
                        if abs(400*Decimal(r['NTLNLSQ'])/Decimal(r['LNLSGR2'])-official)<=Decimal('.005'):
                            row[8] = 'official quarterly charge-offs and source average'
                            row[10] = 'arithmetic reproduced by targeted lookup'
                            totals['chargeoff reproduced'] += 1
            writer.writerow(row+[extra])
    print(totals)


if __name__ == '__main__':
    main()
