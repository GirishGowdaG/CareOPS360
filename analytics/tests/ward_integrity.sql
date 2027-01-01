select 'ward coverage' as problem from {{ ref('gold_ward') }}
having count(distinct site)<>10 or min(free)<0 or min(occupied)<0 or min(staffed)<>10 or max(staffed)<>10
union all
select site from {{ ref('gold_ward_daily') }} where admissions+transfers+discharges<>events
union all
select 'forecast coverage' from {{ ref('gold_outlook') }}
having count(distinct site,horizon)<>70 or count(*)<>70 or count(distinct site)<>10
 or min(horizon)<>1 or max(horizon)<>7 or min(planning_estimate)<0 or count(planning_estimate)<>70
