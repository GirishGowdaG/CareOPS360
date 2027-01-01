select site,pos,occupied,
 sum(if(kind='ADMIT',1,0)) over(partition by site order by pos rows between 9 preceding and current row) as recent,
 count(*) over(partition by site order by pos rows between 9 preceding and current row) as seen,
 sum(if(kind='ADMIT',1,0)) over(partition by site order by pos rows between 1 following and 10 following) as future,
 count(*) over(partition by site order by pos rows between 1 following and 10 following) as horizon
from {{ source('operations','silver_ward') }}
