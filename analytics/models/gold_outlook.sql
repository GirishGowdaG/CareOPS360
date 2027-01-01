select p.site,p.cutoff,p.target,p.horizon,p.forecast,p.baseline,m.status,
 case when m.status='Review accuracy' then p.baseline else p.forecast end as planning_estimate,
 case when m.status='Review accuracy' then 'Weekly baseline' else 'Random forest' end as method
from {{ source('operations','network_daily') }} p
join {{ source('operations','forecast_monitor') }} m using(site,cutoff)
where p.cutoff=(select max(cutoff) from {{ source('operations','network_daily') }})
