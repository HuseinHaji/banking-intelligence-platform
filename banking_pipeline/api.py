"""Paginated BankFind reads. A page is never treated as a complete extract."""
import json
import logging
import math
import random
import time
from datetime import date
from email.utils import parsedate_to_datetime

import requests

FIELDS = "CERT REPDTE ASSET LIAB EQTOT DEP LNLSNET NETINC INTINC EINTEXP NONII NONIX ELNATR NCLNLS NTLNLS RBCT1CER".split()
BANK = "CERT NAME CITY STALP".split()
BASE = "https://api.fdic.gov/banks/"


class InvalidExtract(ValueError):
    pass


def event(**values):
    logging.info(json.dumps(values, default=str))


def validate(row, period):
    data = row.get("data") if isinstance(row, dict) else None
    if not isinstance(data, dict):
        raise InvalidExtract("missing record data")
    cert = data.get("CERT")
    if type(cert) is not int or cert <= 0:
        raise InvalidExtract("invalid CERT")
    if period:
        if data.get("REPDTE") not in (period.isoformat(), period.strftime("%Y%m%d")):
            raise InvalidExtract(f"wrong REPDTE for {cert}")
        for key in FIELDS[2:]:
            value = data.get(key)
            if value is None and key != "ASSET":
                continue
            if type(value) not in (float, int) or not math.isfinite(value):
                raise InvalidExtract(f"invalid {key} for {cert}")
    elif any(data.get(k) is not None and not isinstance(data[k], str) for k in BANK[1:]):
        raise InvalidExtract(f"invalid institution attributes for {cert}")
    return cert


class Client:
    def __init__(self, session, batch=1000, rate=1.0, timeout=60):
        if not 1 <= batch <= 10000 or not 0 < rate < math.inf or not 0 < timeout < math.inf:
            raise ValueError("invalid batch size, rate or timeout")
        self.session, self.batch, self.rate, self.timeout = session, batch, rate, timeout
        self.next_request = 0

    def request(self, endpoint, params):
        for attempt in range(5):
            time.sleep(max(0, self.next_request - time.monotonic()))
            self.next_request = time.monotonic() + 1 / self.rate
            delay = 2 ** attempt + random.random()
            try:
                response = self.session.get(BASE + endpoint, params=params, timeout=self.timeout)
                if response.status_code not in (429, 500, 502, 503, 504) or attempt == 4:
                    response.raise_for_status()
                    body = response.json()
                    if not isinstance(body, dict) or not isinstance(body.get("data"), list):
                        raise InvalidExtract("invalid response envelope")
                    return body
                header = response.headers.get("Retry-After", "").strip()
                if header.isdigit():
                    delay = max(delay, int(header))
                elif header:
                    try:
                        delay = max(delay, parsedate_to_datetime(header).timestamp() - time.time())
                    except (ValueError, TypeError, OverflowError):
                        pass
                reason = response.status_code
            except (requests.Timeout, requests.ConnectionError) as exc:
                if attempt == 4:
                    raise
                reason = type(exc).__name__
            event(retry=attempt + 1, reason=reason, delay=delay)
            time.sleep(delay)

    def latest(self):
        rows = self.request("financials", dict(fields="REPDTE", sort_by="REPDTE",
                                              sort_order="DESC", limit=1))["data"]
        if not rows:
            raise InvalidExtract("no published period")
        return date.fromisoformat(rows[0]["data"]["REPDTE"])

    def params(self, period):
        params = dict(fields=",".join(FIELDS if period else BANK), limit=self.batch,
                      sort_by="CERT", sort_order="ASC")
        if period:
            params["filters"] = "REPDTE:" + period.strftime("%Y%m%d")
        return params

    def extract(self, period, counts):
        rows, seen, keys = [], set(), set()
        endpoint = "financials" if period else "institutions"
        while True:
            body = self.request(endpoint, dict(self.params(period), offset=len(rows)))
            meta = body.get("meta")
            total = meta.get("total") if isinstance(meta, dict) else None
            page = body["data"]
            counts["retrieved"] += len(page)
            if type(total) is not int or total < 0 or counts["expected"] not in (None, total):
                raise InvalidExtract("missing or changing meta.total")
            counts["expected"] = total
            if not page or len(page) > self.batch or counts["retrieved"] > total:
                raise InvalidExtract("empty, incomplete or oversized result")
            for row in page:
                try:
                    cert = validate(row, period)
                    if cert in seen:
                        raise InvalidExtract(f"duplicate CERT {cert}")
                except InvalidExtract:
                    counts["rejected"] += 1
                    raise
                seen.add(cert)
                keys.update(row["data"])
            rows.extend(page)
            event(endpoint=endpoint, period=period, **counts)
            if len(rows) == total:
                break
        fields = set(FIELDS if period else BANK)
        if fields - keys:
            raise InvalidExtract(f"missing projected fields {sorted(fields - keys)}")
        missing = {k: sum(r["data"].get(k) is None for r in rows) for k in fields}
        if any(missing.values()) or keys - fields - {"ID"}:
            event(warning="schema or nulls", missing=missing, extra=sorted(keys - fields))
        return rows
