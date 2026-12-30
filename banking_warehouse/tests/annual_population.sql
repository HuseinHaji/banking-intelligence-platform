{{ config(severity='warn') }}
with reference(yr,published) as (values
 (2015,6182),(2016,5913),(2017,5670),(2018,5406),(2019,5177),(2020,5002),
 (2021,4839),(2022,4706),(2023,4587),(2024,4487),(2025,4336))
select yr,published,banks from reference join {{ ref('mart_population') }}
 on report_date=make_date(yr,12,31) and population='insured_candidate'
where banks<>published
