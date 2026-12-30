-- Executed by the PostgreSQL image only when its data directory is empty.
CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.bank_institutions (
    ingestion_run_id uuid NOT NULL,
    row_number integer NOT NULL CHECK (row_number > 0),
    payload jsonb NOT NULL,
    ingested_at timestamptz NOT NULL DEFAULT current_timestamp,
    PRIMARY KEY (ingestion_run_id, row_number)
);

CREATE TABLE IF NOT EXISTS raw.bank_financials (
    ingestion_run_id uuid NOT NULL,
    row_number integer NOT NULL CHECK (row_number > 0),
    payload jsonb NOT NULL,
    ingested_at timestamptz NOT NULL DEFAULT current_timestamp,
    PRIMARY KEY (ingestion_run_id, row_number)
);

CREATE INDEX IF NOT EXISTS bank_institutions_ingested_at_idx
    ON raw.bank_institutions (ingested_at DESC);
CREATE INDEX IF NOT EXISTS bank_financials_ingested_at_idx
    ON raw.bank_financials (ingested_at DESC);
