select site, to_date(from_utc_timestamp(occurred,'Asia/Kolkata')) as ward_day,
 count_if(kind='ADMIT') as admissions, count_if(kind='DISCHARGE') as discharges,
 count_if(kind='TRANSFER') as transfers, count(*) as events,
 max_by(occupied,pos) as occupied, max_by(staffed,pos) as staffed,
 max_by(occurred,pos) as last_event, max(pos) as last_pos
from {{ source('operations','silver_ward') }}
group by 1,2
