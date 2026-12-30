begin read only;
select count(*) as rows,count(distinct cert) as banks,count(distinct report_date) as quarters,
 count(*) filter(where not directory_match) as unmatched,
 count(*) filter(where calc_income_q is null) as no_calc,
 count(*) filter(where income_q is null) as no_official,
 count(*) filter(where cet1_pct is null) as no_capital
from research_61.panel;

select count(*) as flagged, count(distinct cert) as banks,
 count(*) filter(where total_equity<0) as negative,
 count(*) filter(where total_deposits>total_assets) as excess,
 count(*) filter(where total_deposits>total_assets and total_equity<0) as overlap,
 count(*) filter(where total_assets is distinct from total_liabilities+total_equity) as unresolved
from p5_finance.mart_bank_kpis where total_equity<0 or total_deposits>total_assets;

select report_date, count(*) as rows, count(distinct cert) as banks
from research_61.features group by report_date having count(*)<>count(distinct cert);
commit;
