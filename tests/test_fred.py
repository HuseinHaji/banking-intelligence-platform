from datetime import date
from unittest.mock import Mock
import secrets

import pytest
import requests

from banking_pipeline.fred import Fred, SERIES, SourceError, normalize, load

CUTOFF = date(2025,12,31)


def test_cursor_and_sanitized_failure(monkeypatch):
    monkeypatch.setattr("time.sleep",lambda _: None)
    token = secrets.token_hex(16)
    monkeypatch.setenv('FRED_API_KEY',token)
    session = Mock()
    def page(month,cursor):
        item = dict(series_id='FEDFUNDS',frequency='Monthly',units='Percent',
                    seasonal_adjustment='Not Seasonally Adjusted',last_updated='2025-01-01',
                    observations=[dict(date=f'2010-{month}-01',value='1')])
        response = Mock(status_code=200)
        response.json.return_value = dict(series=[item],release={'release_id':18},next_cursor=cursor)
        return response
    session.get.side_effect = [Mock(status_code=429,headers={}),page('01','next'),page('02',None)]
    assert len(Fred(session).api('FEDFUNDS')[0])==2
    assert all(token not in call.args[0] and token not in str(call.kwargs['params']) for call in session.get.call_args_list)
    session.get.side_effect = requests.Timeout(token)
    with pytest.raises(SourceError) as error:
        Fred(session).api('FEDFUNDS')
    assert token not in str(error.value)


@pytest.mark.parametrize('day',['2010-02-01','2010-01-02','2026-01-01','2010-01-01'])
def test_bad_quarter(day):
    with pytest.raises(SourceError):
        normalize('GDPC1',[('2010-01-01','100'),(day,'200')],CUTOFF)


def test_missing_and_inversion():
    rows = normalize('T10Y2Y',[('2010-01-01','.'),('2010-01-04','-0.25')],CUTOFF)
    assert rows[date(2010,1,1)]==('.',None)
    assert rows[date(2010,1,4)][1]==-0.25


def test_vintage_label():
    session=Mock()
    session.get.return_value=Mock(status_code=200,content=b'observation_date,GDPC1_20260101\n2010-01-01,123')
    with pytest.raises(SourceError):
        Fred(session).export('GDPC1',CUTOFF)
