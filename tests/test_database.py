from datetime import date
from unittest.mock import Mock

import pytest
import requests

from banking_pipeline.api import Client, FIELDS, InvalidExtract
from banking_pipeline.backfill_financials import quarters

DAY = date(2025, 12, 31)


def record(cert):
    return {"data": dict(dict.fromkeys(FIELDS, 12), CERT=cert, REPDTE="20251231")}


def response(code=200, rows=None, total=2):
    result = Mock(status_code=code, headers={"Retry-After": "3"})
    result.json.return_value = {"meta": {"total": total}, "data": rows}
    if code >= 400:
        result.raise_for_status.side_effect = requests.HTTPError()
    return result


def extract(*pages):
    session = Mock()
    session.get.side_effect = pages
    return Client(session, 1).extract(DAY, dict(expected=None, retrieved=0, rejected=0))


@pytest.mark.parametrize("code", [429, 503, 502])
def test_retry_pages(monkeypatch, code):
    sleeps = []
    monkeypatch.setattr("time.sleep", sleeps.append)
    assert len(extract(response(code), response(rows=[record(1)]), response(rows=[record(2)]))) == 2
    assert 3 in sleeps


def test_permanent():
    with pytest.raises(requests.HTTPError):
        extract(response(400))


@pytest.mark.parametrize("last", [[], None, [record(1)], [{}], [{"data": {"CERT": 2}}],
                                  [{"data": {**record(2)["data"], "ASSET": "bad"}}]])
def test_bad_pages(monkeypatch, last):
    monkeypatch.setattr("time.sleep", lambda _: None)
    with pytest.raises(InvalidExtract):
        extract(response(rows=[record(1)]), response(rows=last))


def test_calendar():
    assert len(list(quarters(date(2015, 3, 31), DAY))) == 44
    with pytest.raises(ValueError):
        list(quarters(date(2024, 2, 29), DAY))


def test_institutions_and_discovery():
    session = Mock()
    session.get.side_effect = [
        response(rows=[{"data": {"REPDTE": "20251231"}}], total=1),
        response(rows=[{"data": {"CERT": 12, "NAME": "Test", "CITY": "Boston", "STALP": "MA"}}], total=1),
    ]
    client = Client(session, rate=1000)
    assert client.latest() == DAY
    assert len(client.extract(None, dict(expected=None, retrieved=0, rejected=0))) == 1


def test_empty():
    with pytest.raises(InvalidExtract):
        extract(response(rows=[], total=0))
