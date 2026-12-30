"""One atomic snapshot per retrieval. Public exports or header-authenticated v2."""
import argparse
import csv
from datetime import date
from decimal import Decimal
import io
import json
import os
import time

import requests

from .database import connect

START = date(2010, 1, 1)
SERIES = {
    'FEDFUNDS': (18,'Monthly','Percent','Not Seasonally Adjusted','Federal Reserve Board'),
    'UNRATE': (50,'Monthly','Percent','Seasonally Adjusted','BLS'),
    'CPIAUCSL': (10,'Monthly','Index 1982-1984=100','Seasonally Adjusted','BLS'),
    'GDPC1': (53,'Quarterly','Billions of Chained 2017 Dollars','Seasonally Adjusted Annual Rate','BEA'),
    'T10Y2Y': (304,'Daily','Percent','Not Seasonally Adjusted','Federal Reserve Bank of St. Louis'),
}


class SourceError(Exception):
    pass


class Fred:
    def __init__(self, session):
        self.session = session
        self.next_call = 0

    def get(self, url, params, keyed=False):
        headers = {}
        if keyed:
            key = os.getenv('FRED_API_KEY')
            if not key:
                raise SourceError('FRED_API_KEY required for v2')
            headers['Authorization'] = 'Bearer ' + key
        for attempt in range(5):
            time.sleep(max(0,self.next_call-time.monotonic()))
            self.next_call = time.monotonic()+1
            delay = 2**attempt
            try:
                response = self.session.get(url, params=params, headers=headers,
                                            timeout=(10,90), allow_redirects=False)
                if response.status_code == 200:
                    return response
                if response.status_code not in (429,500,502,503,504):
                    raise SourceError(f'HTTP {response.status_code}')
                retry = response.headers.get('Retry-After','')
                if retry.isdigit():
                    delay = max(delay,int(retry))
            except requests.RequestException:
                pass
            if attempt < 4:
                time.sleep(delay)
        raise SourceError('retry budget exhausted')

    def export(self, code, vintage):
        params = {'id':code}
        if vintage:
            url = 'https://alfred.stlouisfed.org/graph/alfredgraph.csv'
            params['vintage_date'] = vintage.isoformat()
        else:
            url = 'https://fred.stlouisfed.org/graph/fredgraph.csv'
        response = self.get(url,params)
        reader = csv.reader(io.StringIO(response.content.decode('utf-8-sig')))
        label = code + (vintage.strftime('_%Y%m%d') if vintage else '')
        if next(reader,None) != ['observation_date',label]:
            raise SourceError('wrong series or vintage header')
        return list(reader), None

    def api(self, code):
        release, freq, units, adjustment, _ = SERIES[code]
        params = dict(release_id=release,format='json',limit=100000)
        rows, seen, updated = [], set(), None
        while True:
            page = self.get('https://api.stlouisfed.org/fred/v2/release/observations',params,True).json()
            if page['release']['release_id'] != release:
                raise SourceError('wrong release')
            for item in page['series']:
                if item['series_id'] != code:
                    continue
                if (item['frequency'],item['units'],item['seasonal_adjustment']) != (freq,units,adjustment):
                    raise SourceError('metadata drift')
                if updated and updated != item['last_updated']:
                    raise SourceError('revision during pagination')
                updated = item['last_updated']
                rows.extend((r['date'], r['value']) for r in item['observations'])
            cursor = page.get('next_cursor')
            if not cursor:
                return rows, updated
            if cursor in seen:
                raise SourceError('repeated cursor')
            params['next_cursor'] = cursor
            seen.add(cursor)


def normalize(code, rows, cutoff):
    result = {}
    frequency = SERIES[code][1]
    for label, raw in rows:
        day = date.fromisoformat(label)
        if day < START:
            continue
        if day > cutoff or day in result or (frequency!='Daily' and day.day!=1) or (
                frequency=='Quarterly' and day.month not in (1,4,7,10)):
            raise SourceError('invalid date, duplicate or wrong frequency')
        value = None if raw in ('','.') else Decimal(raw)
        if value is not None and (not value.is_finite() or (code in ('GDPC1','CPIAUCSL') and value<=0)):
            raise SourceError('invalid value')
        result[day] = (raw,value)
    if not result or min(result).year!=2010:
        raise SourceError('missing historical coverage')
    return result


def load(db, client, vintage=None, api=False, *, resume=False, callback=None):
    # The lock covers ledger recovery and the entire five-series transaction.
    db.execute("select pg_advisory_lock(500041)")
    try:
        db.execute("""update p4_input.runs set finished=clock_timestamp(),status='failed',
            error='interrupted' where status='running'""")
        if resume and db.execute("""select 1 from p4_input.runs where status='success'
            and vintage is not distinct from %s and (vintage is not null or finished::date=current_date)
            limit 1""",(vintage,)).fetchone():
            return
        return _load(db, client, vintage, api, callback)
    finally:
        db.execute("select pg_advisory_unlock(500041)")


def _load(db, client, vintage, api, callback):
    if vintage and (api or vintage>date.today() or vintage<START):
        raise SourceError('invalid vintage selection')
    source = 'alfred' if vintage else ('v2' if api else 'fred')
    run = db.execute('insert into p4_input.runs(source,vintage) values(%s,%s) returning id',
                     (source,vintage)).fetchone()[0]
    try:
        code = "ledger"
        if callback:
            callback(run)
        total = 0
        with db.transaction():
            for code,meta in SERIES.items():
                rows,updated = client.api(code) if api else client.export(code,vintage)
                values = normalize(code,rows,vintage or date.today())
                # Earlier GDP releases can use different chained-dollar base years.
                if vintage and vintage < date(2023, 10, 1) and code == 'GDPC1':
                    meta = (meta[0], meta[1], 'Billions of chained dollars (base unverified)', *meta[3:])
                db.execute("""insert into p4_input.series
                    (run_id,code,frequency,units,adjustment,organization,expected,source_updated)
                    values(%s,%s,%s,%s,%s,%s,%s,%s)""",(run,code,*meta[1:],len(values),updated))
                with db.cursor().copy('copy p4_input.observations from stdin') as stream:
                    for day,pair in values.items():
                        stream.write_row((run,code,day,*pair))
                total += len(values)
                print(json.dumps(dict(run=run,series=code,rows=len(values))),flush=True)
            if db.execute('select count(*) from p4_input.observations where run_id=%s',(run,)).fetchone()[0]!=total:
                raise SourceError('count mismatch')
            db.execute("update p4_input.runs set finished=clock_timestamp(),status='success',loaded=%s where id=%s",(total,run))
    except Exception as exc:
        db.execute("update p4_input.runs set finished=clock_timestamp(),status='failed',error=%s where id=%s",
                   (type(exc).__name__,run))
        raise SourceError(f'run {run} failed at {code}: {type(exc).__name__}') from None


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--as-of',type=date.fromisoformat)
    group.add_argument('--api',action='store_true')
    args = parser.parse_args()
    with connect() as db, requests.Session() as session:
        load(db,Fred(session),args.as_of,args.api)
