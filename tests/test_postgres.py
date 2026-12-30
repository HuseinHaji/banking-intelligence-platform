"""Opt-in integration test and disposable pilot harness."""
import os
import secrets
import subprocess
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from unittest.mock import patch

import pytest
import requests

from banking_pipeline.api import Client, InvalidExtract, FIELDS
from banking_pipeline.database import connect, ingest


@contextmanager
def sandbox():
    password = secrets.token_hex(16)
    env = dict(POSTGRES_PASSWORD=password, POSTGRES_DB="pilot", POSTGRES_USER="pilot",
               DB_HOST="127.0.0.1", DBT_SCHEMA="pilot")
    with patch.dict(os.environ, env):
        def docker(*args):
            return subprocess.check_output(["docker", *args], text=True).strip()
        cid = docker("run", "--rm", "-d", "-e", "POSTGRES_PASSWORD", "-e", "POSTGRES_DB",
                     "-e", "POSTGRES_USER", "-p", "127.0.0.1::5432", "-v",
                     str(Path("infrastructure/postgres").resolve()) + ":/docker-entrypoint-initdb.d:ro",
                     "postgres:18.1")
        try:
            os.environ["DB_PORT"] = docker("port", cid, "5432/tcp").split(":")[-1]
            docker("exec", cid, "sh", "-c", "until pg_isready -h 127.0.0.1 -U pilot -q; do sleep 1; done")
            yield
        finally:
            docker("stop", cid)


@pytest.mark.skipif(os.getenv("TEST_DOCKER") != "1", reason="requires Docker")
def test_recovery():
    day = date(2025, 12, 31)
    client = Client(None)
    def row(cert):
        return {"data": dict(dict.fromkeys(FIELDS, 5), CERT=cert, REPDTE="20251231", ASSET=10)}

    rows = [row(1)]

    def fake(period, counts):
        counts.update(expected=2 if len(rows) == 1 else len(rows), retrieved=len(rows))
        return rows

    client.extract = fake
    with sandbox(), connect() as db:
        with pytest.raises(InvalidExtract):
            ingest(client, day, "resume")
        assert db.execute("SELECT count(*) FROM raw.bank_financials").fetchone() == (0,)
        db.execute("INSERT INTO raw.ingestion_runs(run_id,endpoint,period,parameters) "
                   "VALUES(gen_random_uuid(),'financials',%s,'{}')", (day,))
        rows.append(row(2))
        ingest(client, day, "resume")
        assert ingest(client, day, "resume") is None
        rows[0]["data"].update(ASSET=20, LIAB=15)
        rows[1] = row(3)
        ingest(client, day, "refresh")
        assert db.execute("SELECT status FROM raw.ingestion_runs ORDER BY revision").fetchall() == [
            ("failed",), ("failed",), ("success",), ("success",)]
        assert db.execute("SELECT payload->'data'->'ASSET' FROM raw.bank_financials WHERE row_number=1 "
                          "ORDER BY ingested_at").fetchall() == [(10,), (20,)]


        import sys
        subprocess.run([str(Path(sys.executable).with_name("dbt")), "run", "--quiet",
                        "--profiles-dir", "profiles"], cwd="banking_warehouse", check=True)
        assert db.execute("SELECT cert,total_assets FROM pilot.fct_bank_financials ORDER BY cert").fetchall() == [
            (1, 20), (3, 10)]


if __name__ == "__main__":
    with sandbox(), connect() as db, requests.Session() as session:
        client = Client(session)
        day = date(2025, 12, 31)
        print(ingest(client, day, "refresh"))
        print(db.execute("SELECT period,status,expected,retrieved,loaded,elapsed FROM raw.ingestion_runs").fetchall())
        records = [r[0] for r in db.execute("SELECT payload->'data' FROM raw.bank_financials")]
        print(len(set(r["CERT"] for r in records)), records[0])
        print({k: sum(r.get(k) is None for r in records) for k in FIELDS})


@pytest.mark.skipif(os.getenv("TEST_DOCKER") != "1", reason="requires Docker")
def test_release_is_atomic_and_reversible():
    from scripts.release import TABLES, switch
    with sandbox(), connect() as db:
        db.execute("create schema p31_candidate")
        for table in TABLES:
            db.execute(f"""create table p31_candidate.{table} as select date '2025-12-31' report_date,
                10 total_assets, 3 net_income_ytd,'critical' severity, 0 affected, 1 marker""")
        db.execute("""insert into raw.ingestion_runs(run_id,endpoint,period,parameters,status,
            expected,retrieved,loaded,completed_at) values(gen_random_uuid(),'financials','2025-12-31',
            '{}','success',1,1,1,now())""")
        db.execute("""insert into raw.bank_financials(ingestion_run_id,row_number,payload)
            select run_id,1,'{"data":{"ASSET":10,"NETINC":3}}' from raw.ingestion_runs""")
        first = switch(db)
        db.execute("update p31_candidate.fct_bank_financials set total_assets=99,marker=2")
        with pytest.raises(ValueError,match='reconciliation'):
            switch(db)
        def marker():
            return db.execute('select marker from p31_preview.fct_bank_financials').fetchone()[0]
        assert marker() == 1
        db.execute("update p31_candidate.fct_bank_financials set total_assets=10")
        switch(db)
        assert marker() == 2
        switch(db,first)
        assert marker() == 1
        assert db.execute('select count(*) from p31_preview.history').fetchone()[0] == 3


@pytest.mark.skipif(os.getenv("TEST_DOCKER") != "1", reason="requires Docker")
def test_combined_revision():
    from scripts.phase3_source import Combined, EXTRA
    client = Combined(None)
    day = date(2025,12,31)
    row = dict(dict.fromkeys(FIELDS+EXTRA,1),CERT=42,REPDTE="20251231",BKCLASS="NM")
    client.request = lambda *a: {"data":[{"data":row}],"meta":{"total":1}}
    with sandbox(), connect() as db:
        ingest(client,day,"refresh")
        del row['NETINCQ']
        with pytest.raises(InvalidExtract):
            ingest(client,day,"refresh")
        row['NETINCQ'] = 7
        ingest(client,day,"refresh")
        assert db.execute("""select payload->'data'->'NETINCQ' from raw.bank_financials
        join raw.ingestion_runs on run_id=ingestion_run_id order by revision""").fetchall()==[(1,),(7,)]


@pytest.mark.skipif(os.getenv("TEST_DOCKER") != "1", reason="requires Docker")
def test_legacy_mismatch_blocks_alignment():
    import sys
    from scripts.phase3_source import Combined, EXTRA
    day = date(2025,12,31)
    row = dict(dict.fromkeys(FIELDS,5),CERT=42,REPDTE="20251231",ASSET=10)
    client = Client(None)
    client.request = lambda *a: {"data":[{"data":row}],"meta":{"total":1}}
    with sandbox(), connect() as db:
        ingest(client,day,"refresh")
        db.execute("""insert into phase3_input.legacy_binding select period,run_id from raw.ingestion_runs""")
        db.execute("""insert into phase3_input.supplement values(42,%s,'{"ASSET":99,"NETINC":5}')""",(day,))
        cmd = [str(Path(sys.executable).with_name('dbt')), 'build','--profiles-dir','profiles',
               '--vars','{historical: true}','--select','+historical_alignment','+dim_bank','--no-use-colors']
        result = subprocess.run(cmd,cwd='banking_warehouse',capture_output=True,text=True)
        assert result.returncode == 1 and 'FAIL 1 historical_alignment' in result.stdout, result.stdout[-900:]
        row.update(dict.fromkeys(EXTRA,1), BKCLASS='NM')
        combined = Combined(None)
        combined.request = client.request
        ingest(combined,day,"refresh")
        subprocess.run(cmd,cwd='banking_warehouse',check=True)
        assert db.execute('select binding from pilot.int_bound_source').fetchone()==('same_payload',)


@pytest.mark.skipif(os.getenv('TEST_DOCKER')!='1',reason='requires Docker')
def test_macro_snapshot_replay():
    from banking_pipeline.fred import load, SourceError
    from unittest.mock import Mock
    client=Mock()
    cutoff=date(2010,6,30)
    def export(code,vintage):
        if code=='T10Y2Y':
            from datetime import timedelta
            days = [date(2010,1,1)+timedelta(days=i) for i in range(90)]
            return [(d.isoformat(),'.' if d.day==1 else ('-0.2' if d.day==4 else '0.5'))
                    for d in days if d.weekday()<5],None
        if code=='GDPC1':
            return ([('2010-01-01','100')] if vintage else [('2010-01-01','102'),('2010-04-01','105')]),None
        return [('2010-01-01','1'),('2010-02-01','.'),('2010-03-01','3')],None
    client.export.side_effect=export
    with sandbox(), connect() as db:
        load(db,client,cutoff)
        load(db,client)
        load(db,client)
        client.export.side_effect=lambda c,v: ([('2010-01-01','1'),('2011-01-01','2')],None)
        with pytest.raises(SourceError):
            load(db,client,cutoff)
        import sys
        subprocess.run([str(Path(sys.executable).with_name('dbt')),'run','--profiles-dir','.',
                        '--select','+mart_macro_quarterly'],cwd='macro_warehouse',check=True)
        assert db.execute('select vintage,gdp,funds from p4_dev.mart_macro_quarterly where report_date=\'2010-03-31\' order by vintage').fetchall()==[(cutoff,100,None),(None,102,None)]
        assert db.execute("select gdp from p4_dev.mart_macro_quarterly where vintage is not null and report_date='2010-06-30'").fetchone()==(None,)
        assert db.execute('select count(*) from p4_input.observations where run_id=4').fetchone()==(0,)

        assert db.execute("""select inverted_days,trading_days from p4_dev.mart_macro_quarterly
            where vintage is null and report_date='2010-03-31'""").fetchone()==(3,61)
