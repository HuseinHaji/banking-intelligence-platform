BEGIN;
CREATE TABLE IF NOT EXISTS raw.ingestion_runs (
    run_id uuid PRIMARY KEY,
    revision bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
    endpoint text NOT NULL CHECK (endpoint IN ('institutions','financials')),
    period date,
    parameters jsonb NOT NULL,
    started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    completed_at timestamptz,
    elapsed interval GENERATED ALWAYS AS (completed_at - started_at) STORED,
    expected integer,
    retrieved integer NOT NULL DEFAULT 0,
    rejected integer NOT NULL DEFAULT 0,
    loaded integer NOT NULL DEFAULT 0,
    status text NOT NULL DEFAULT 'running' CHECK (status IN ('running','failed','success')),
    error text,
    CHECK ((endpoint='institutions') = (period IS NULL)),
    CHECK ((status='running') = (completed_at IS NULL)),
    CHECK (status <> 'success' OR (expected IS NOT NULL AND expected=loaded
           AND loaded=retrieved AND loaded>0 AND rejected=0))
);
CREATE INDEX IF NOT EXISTS ingestion_period_idx ON raw.ingestion_runs(endpoint,period,revision DESC);
COMMIT;
