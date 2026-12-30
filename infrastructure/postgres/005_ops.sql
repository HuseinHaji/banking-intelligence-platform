create schema if not exists ops;
create table if not exists ops.attempt(
 id bigint generated always as identity primary key,
 run text not null, dag text not null, task text not null, attempt int not null,
 started timestamptz not null default clock_timestamp(), finished timestamptz,
 status text not null default 'running', error text, detail jsonb default '{}', version text);
create index if not exists ops_execution on ops.attempt(run,task);
create table if not exists ops.link(
 attempt_id bigint references ops.attempt, fdic uuid references raw.ingestion_runs,
 fred bigint references p4_input.runs, check(num_nonnulls(fdic,fred)=1));
create table if not exists ops.alert(
 created timestamptz default clock_timestamp(),attempt_id bigint references ops.attempt,
 severity text, message text);
create or replace view ops.execution as
 select a.*,a.attempt-1 retries,coalesce(a.finished,clock_timestamp())-a.started duration,
 coalesce(f.endpoint,m.source) source,f.period,m.vintage,coalesce(f.retrieved,m.loaded) extracted,
 coalesce(f.loaded,m.loaded) loaded,f.rejected,l.fdic,l.fred
 from ops.attempt a left join ops.link l on a.id=l.attempt_id
 left join raw.ingestion_runs f on l.fdic=f.run_id left join p4_input.runs m on l.fred=m.id;
create or replace view ops.reliability as
 select dag,task,count(*) attempts,avg((status='success')::int) success_fraction,
 avg(finished-started) duration,count(*) filter(where attempt>1) retries
 from ops.attempt group by 1,2;
create or replace view ops.freshness as
 with sources as (
 select endpoint dataset,max(period) latest,max(completed_at) refreshed
 from raw.ingestion_runs where status='success' group by endpoint
 union all select 'economic',null,max(finished) from p4_input.runs where vintage is null and status='success'
 union all select 'vintage',max(vintage),max(finished) from p4_input.runs where vintage is not null and status='success')
 select *,coalesce(case dataset when 'financials' then current_date-latest>160
 when 'institutions' then now()-refreshed>interval '9 days'
 when 'economic' then now()-refreshed>interval '4 days'
 else now()-refreshed>interval '40 days' end,true) stale from sources;
create or replace view ops.coverage as
 select period,count(*) revisions,max(completed_at) last_success
 from raw.ingestion_runs where status='success' and endpoint='financials' group by period;
create or replace view ops.incidents as select * from ops.attempt where status='failed' or attempt>1;
create or replace view ops.publications as select * from ops.attempt where version is not null;
create or replace view ops.quality as select run,task,status,detail from ops.attempt where task in ('finance','macro','validate');
create or replace view ops.pipeline_history as
with latest as (
 select distinct on(run,task) * from ops.attempt order by run,task,id desc
)
select run,dag,min(started) started,max(finished) finished,
 case when bool_or(status='failed') then 'failed'
 when count(*) filter(where status='success')=11 then 'success'
 else 'incomplete' end status,
 count(*) filter(where status='success') completed,sum(attempt-1) retries,max(version) version
from latest group by run,dag;
create or replace view ops.availability as
select r.vintage,s.code,s.retrieved,max(o.day) filter(where o.value is not null) latest_observation,
 count(*) filter(where o.value is null) missing,r.id
from p4_input.runs r join p4_input.series s on r.id=s.run_id
join p4_input.observations o on s.run_id=o.run_id and s.code=o.code
where r.status='success' group by r.vintage,s.code,s.retrieved,r.id;
