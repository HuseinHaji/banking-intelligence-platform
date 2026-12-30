with fixture as (select date '2015-06-30' as day,220 as ytd,621 as prior)
select * from fixture where
 {{ quarter_flow('ytd','prior','day','true') }} <> -401
 or {{ pct('1','null::numeric') }} is not null or {{ pct('1','-20') }} is not null
 or abs(1.005::numeric-1)>0.005 or abs(1.006::numeric-1)<=0.005
