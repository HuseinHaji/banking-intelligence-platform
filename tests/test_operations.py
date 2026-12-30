import os
from datetime import date
from unittest.mock import Mock

import pytest
import psycopg
from test_postgres import sandbox
from banking_pipeline.database import connect, ingest
from banking_pipeline.api import Client, FIELDS
from banking_pipeline.fred import Fred, load, SourceError
from scripts.phase3_source import EXTRA, Combined
from scripts.platform_run import execute, switch, LOCK

pytestmark=pytest.mark.skipif(os.getenv('TEST_DOCKER')!='1',reason='requires Docker')


def fixture_response(self,endpoint,params):
    if endpoint=='institutions':
        data=dict(CERT=42,NAME='Example',CITY='Boston',STALP='MA')
    else:
        data=dict(dict.fromkeys(FIELDS+EXTRA,1),CERT=42,ASSET=10,LIAB=9,BKCLASS='NM',
                  REPDTE=params['filters'].split(':')[1])
    return dict(data=[dict(data=data)],meta=dict(total=1))


def test_operational_recovery(monkeypatch,tmp_path):
    a=dict(run='fixture',day='2026-12-28',mode='backfill',start='2010-03-31',end='2010-06-30',
           attempt=1,preview=True)
    def step(task,**kwargs):
        execute(dict(a,task=task,**kwargs))
    monkeypatch.setenv('BANK_ARTIFACTS',str(tmp_path))
    with sandbox(),connect() as db:
        with monkeypatch.context() as m:
            m.setenv('DB_PORT','1')
            with pytest.raises(psycopg.OperationalError):
                step('health')
        db.execute('select pg_advisory_lock(%s)',(LOCK,))
        with pytest.raises(RuntimeError,match='busy'):
            step('health')
        db.execute('select pg_advisory_unlock(%s)',(LOCK,))
        step('health')
        monkeypatch.setattr(Client,'request',Mock(side_effect=TimeoutError()))
        with pytest.raises(RuntimeError):
            step('financials')
        monkeypatch.setattr(Client,'request',fixture_response)
        step('financials',attempt=2)
        step('financials',attempt=3)
        assert db.execute('select count(*) from raw.bank_financials').fetchone()==(2,)
        ingest(Client(None),None,'refresh')
        db.execute("insert into p4_input.runs(source) values('fred')")
        monkeypatch.setattr(Fred,'export',Mock(side_effect=TimeoutError()))
        with pytest.raises(RuntimeError):
            step('economics',mode='check')
        assert db.execute("select count(*) from p4_input.runs where status='failed'").fetchone()==(2,)
        monkeypatch.setattr(Fred,'export',lambda self,c,v: ([('2010-01-01','1')],None))
        step('economics',mode='check',attempt=2)
        step('reconcile')
        db.execute("update raw.bank_financials set payload=jsonb_set(payload,'{data,ASSET}','99')")
        with pytest.raises(RuntimeError):
            step('finance')
        with pytest.raises(RuntimeError):
            step('preview')
        db.execute("update raw.bank_financials set payload=jsonb_set(payload,'{data,ASSET}','10')")
        step('finance',attempt=2)
        step('macro')
        step('validate')
        step('preview',attempt=2)
        first=db.execute('select version from p5_preview.history').fetchone()[0]
        assert db.execute('select count(*) from p5_preview.mart_bank_macro').fetchone()==(2,)
        # Rehearse a second validated build and an atomic return to the first.
        a['run']='second'
        for stage in ('reconcile','finance','macro','validate','preview'):
            step(stage)
        assert switch(db,'restore',first)==first
        assert db.execute('select count(*) from p5_preview.history').fetchone()==(3,)
        assert db.execute("select count(*) from ops.alert where severity='critical'").fetchone()[0]>=4
