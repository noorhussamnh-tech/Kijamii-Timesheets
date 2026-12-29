-- Everything the mapping sheet (the control panel) is built from, in one query.
--
-- Returns a single JSON object with "entries" and "people", so the result
-- spills to a file rather than being transcribed: extract it with
-- extract_payload.py and feed it to mapping_sheet.py. Noor's own hours are
-- excluded everywhere, by her standing instruction.
--
-- ptn / ctn / ovl are what let the sheet explain the team on each entry:
-- how many teams the person is staffed to, how many the account is linked to,
-- and how many they have in common.
with me as (select 'noor.hussam@kijamii.com'::text as email),
person_teams as (
  select et.email, count(*) as n, array_agg(et.team_id) as ids
    from ts_employee_teams et group by et.email
),
client_teams as (
  select ct.client_id, count(*) as n, array_agg(ct.team_id) as ids
    from ts_client_teams ct group by ct.client_id
),
ent as (
  select x.work_date::text                              as d,
         coalesce(e.full_name, e.email)                  as p,
         e.email                                         as em,
         coalesce(cl.name, 'Not named')                  as c,
         nullif(btrim(x.client_other), '')               as o,
         x.market::text                                  as mk,
         tm.name                                         as team,
         x.project_type                                  as ptype,
         x.status::text                                  as st,
         x.work_type::text                               as wt,
         x.hours                                         as h,
         coalesce(pt.n, 0)                               as ptn,
         coalesce(cjt.n, 0)                              as ctn,
         coalesce((select count(*) from unnest(pt.ids) a
                    where a = any(cjt.ids)), 0)          as ovl
    from ts_entries x
    join ts_employees e  on e.id = x.employee_id
    left join ts_clients cl on cl.id = x.client_id
    left join ts_teams tm   on tm.id = x.team_id
    left join person_teams pt  on pt.email = e.email
    left join client_teams cjt on cjt.client_id = x.client_id
   where e.email <> (select email from me)
     and x.hours is not null
),
ppl as (
  select e.full_name                                     as display,
         coalesce(d.full_name, e.full_name)               as legal,
         e.email                                          as email,
         e.primary_market::text                           as market,
         e.timesheet_configuration::text                  as config,
         e.department                                     as dept,
         e.job_function                                   as func,
         e.title                                          as title,
         d.business_unit                                  as bu,
         d.sub_unit                                       as sub,
         d.manager                                        as manager_typed,
         e.active                                         as active,
         e.logs_timesheet                                 as logs,
         e.onboarded_at is not null                       as onboarded,
         e.auth_user_id is not null                       as signed_in,
         d.email is not null                              as in_directory,
         (select string_agg(t.name || ' ' || to_char(et.dedication_pct,'FM990.00') || '%',
                            ' + ' order by et.dedication_pct desc, t.name)
            from ts_employee_teams et join ts_teams t on t.id = et.team_id
           where et.email = e.email)                      as teams,
         -- Noor stays in the list so reporting lines still resolve against her,
         -- but her hours are zeroed, by her standing instruction.
         case when e.email = (select email from me) then 0 else
           coalesce((select sum(x.hours) from ts_entries x
                      where x.employee_id = e.id), 0) end                as hours,
         case when e.email = (select email from me) then null else
           (select max(x.work_date)::text from ts_entries x
             where x.employee_id = e.id) end                             as last
    from ts_employees e
    left join ts_employee_directory d on lower(d.email) = lower(e.email)
   where e.active
)
select json_build_object(
         'entries', (select coalesce(json_agg(to_jsonb(ent)), '[]'::json) from ent),
         'people',  (select coalesce(json_agg(to_jsonb(ppl) order by ppl.display), '[]'::json) from ppl)
       )::text as payload;
