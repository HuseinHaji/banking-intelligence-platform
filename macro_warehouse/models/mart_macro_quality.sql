select run_id,vintage,report_date,code,slots,observed,minimum,complete,last_day,
 case when report_date>cutoff then 'open quarter'
      when code in ('CPIAUCSL','UNRATE') and report_date='2025-12-31' and not complete then 'shutdown / delayed'
      when not complete then 'insufficient observations'
      when observed<slots then 'missing source days' else 'covered' end as coverage_status
from {{ ref('int_macro_quarterly') }}
