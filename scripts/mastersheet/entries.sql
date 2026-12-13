-- The Entries tab's rows, at entry grain.
--
-- payload.sql returns the aggregate the six original tabs are built from;
-- add_entries_tab.py needs one row per entry instead, so it has its own query.
-- Both return a single JSON array so the result spills to a file and the hours
-- are never retyped -- parse it with extract_payload.py.
--
-- The short keys are what add_entries_tab.py reads: d date, p person, em email,
-- c client, o the Other box as typed, mk market, pt project type, wt work type,
-- st status, h hours.
select json_agg(json_build_object(
         'd', x.work_date::text,
         'p', coalesce(e.full_name, e.email),
         'em', e.email,
         'c', coalesce(cl.name,'Not named'),
         'o', nullif(btrim(x.client_other),''),
         'mk', x.market::text,
         'pt', x.project_type,
         'wt', x.work_type::text,
         'st', x.status::text,
         'h', x.hours
       ) order by x.work_date, coalesce(e.full_name, e.email))::text as payload
  from ts_entries x
  join ts_employees e on e.id = x.employee_id
  left join ts_clients cl on cl.id = x.client_id
 where x.hours is not null;
