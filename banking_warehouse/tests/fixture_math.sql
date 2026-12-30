with fixture(day,amount,prior,adjacent,expected) as (
 values (date '2025-03-31',10,99,true,10),(date '2025-06-30',25,10,true,15),
 (date '2025-09-30',20,25,true,-5),(date '2025-12-31',30,20,true,10),
 (date '2026-06-30',30,20,false,null),(date '2026-06-30',30,null,true,null)
)
select * from fixture where
 {{ quarter_flow('amount','prior','day','adjacent') }} is distinct from expected
 or {{ pct('15','(900+1100)/2',400) }}<>6
 or {{ pct('12','20') }}<>60 or {{ pct('2','-1') }} is not null or {{ pct('1','0') }} is not null
