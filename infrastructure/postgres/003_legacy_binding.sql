-- Only the original single-revision installation can bind a legacy extract.
create schema if not exists phase3_input;
create table if not exists phase3_input.supplement(
 cert bigint, report_date date,d jsonb,primary key(cert,report_date));
create table if not exists phase3_input.legacy_binding(
 period date primary key, run_id uuid unique references raw.ingestion_runs(run_id));
insert into phase3_input.legacy_binding
select period,run_id from raw.ingestion_runs r
where endpoint='financials' and status='success'
and exists(select from phase3_input.supplement where report_date=r.period)
and not exists(select from raw.ingestion_runs x where x.period=r.period
 and x.status='success' and x.run_id<>r.run_id)
on conflict do nothing;
