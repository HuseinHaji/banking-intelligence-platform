create schema if not exists p4_input;
create table if not exists p4_input.runs(
 id bigint generated always as identity primary key,
 source text not null, vintage date, started timestamptz not null default clock_timestamp(),
 finished timestamptz, status text not null default 'running', error text,
 loaded int, check(status in ('running','failed','success')),
 check(status<>'success' or (loaded>0 and finished is not null)));
create table if not exists p4_input.series(
 run_id bigint references p4_input.runs, code text, frequency text not null,
 units text not null, adjustment text not null, organization text not null,
 retrieved timestamptz not null default clock_timestamp(), source_updated timestamptz,
 expected int not null check(expected>0), primary key(run_id,code));
create table if not exists p4_input.observations(
 run_id bigint,code text,day date,original text not null,value numeric,
 primary key(run_id,code,day),foreign key(run_id,code) references p4_input.series);
