"""Serialize writers per dataset and publish raw rows with their success marker."""
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

from .api import InvalidExtract, event
from .config import DatabaseConfig


def connect():
    return psycopg.connect(**DatabaseConfig.from_env().connect_kwargs(), autocommit=True)


def ingest(client, period, mode, *, callback=None):
    endpoint = "financials" if period else "institutions"
    counts = dict(expected=None, retrieved=0, rejected=0)
    if mode == "dry-run":
        client.extract(period, counts)
        return counts
    with connect() as db:
        # Session lock survives commits and is released on disconnect.
        db.execute("SELECT pg_advisory_lock(72193, %s::int)", (period.toordinal() if period else 0,))
        predicate = "endpoint=%s AND period IS NOT DISTINCT FROM %s"
        db.execute("UPDATE raw.ingestion_runs SET status='failed', completed_at=clock_timestamp(), "
                   "error='interrupted' WHERE status='running' AND " + predicate, (endpoint, period))
        if mode == "resume" and db.execute(
            "SELECT status FROM raw.ingestion_runs WHERE " + predicate +
            " ORDER BY revision DESC LIMIT 1", (endpoint, period)
        ).fetchone() == ("success",):
            event(skipped=period)
            return
        run = uuid4()
        db.execute("INSERT INTO raw.ingestion_runs(run_id,endpoint,period,parameters) VALUES (%s,%s,%s,%s)",
                   (run, endpoint, period, Jsonb(client.params(period))))
        try:
            if callback:
                callback(run)
            rows = client.extract(period, counts)
            table = sql.Identifier("raw", "bank_" + endpoint)
            with db.transaction(), db.cursor() as cur:
                with cur.copy(sql.SQL("COPY {} (ingestion_run_id,row_number,payload) FROM STDIN").format(table)) as stream:
                    for index, row in enumerate(rows, 1):
                        stream.write_row((run, index, Jsonb(row)))
                loaded = cur.execute(sql.SQL("SELECT count(*) FROM {} WHERE ingestion_run_id=%s")
                                     .format(table), (run,)).fetchone()[0]
                if loaded != counts["expected"] or loaded != counts["retrieved"]:
                    raise InvalidExtract("source and target counts differ")
                cur.execute("UPDATE raw.ingestion_runs SET status='success', completed_at=clock_timestamp(), "
                            "expected=%s,retrieved=%s,loaded=%s WHERE run_id=%s", (loaded, loaded, loaded, run))
        except BaseException as exc:
            detail = str(exc) if isinstance(exc, InvalidExtract) else type(exc).__name__
            db.execute("UPDATE raw.ingestion_runs SET status='failed', completed_at=clock_timestamp(), "
                       "expected=%s,retrieved=%s,rejected=%s,error=%s WHERE run_id=%s AND status='running'",
                       (counts["expected"], counts["retrieved"], counts["rejected"], detail, run))
            raise
        event(run=run, loaded=loaded, period=period)
        return counts
