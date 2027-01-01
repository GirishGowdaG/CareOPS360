select w.*, w.staffed-w.occupied as free, s.on_shift,s.due,s.stock,s.as_of as support_day
from {{ ref('gold_ward_daily') }} w
join {{ source('operations','silver_ward_support') }} s on w.site=s.site and w.staffed=s.staffed
qualify row_number() over(partition by w.site order by last_pos desc)=1
