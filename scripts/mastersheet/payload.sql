-- The mastersheet's hours, in one query.
--
-- Returns a single JSON array so the result spills to a file rather than being
-- read back by hand: extract it with extract_payload.py. The org data in
-- data.json -- reporting lines, planned dedication, function, entity -- comes
-- from the OPS list and does not move intraday, so regen.py keeps it and
-- replaces only these rows. Every tab in the workbook then shares one cut.
--
-- `other` carries what was typed into the Other box, which the report payload
-- used to throw away; without it, 1,577 hours collapse into one placeholder
-- client and the agency's second-largest account is invisible.
with src as (
  select to_char(x.work_date,'YYYY-MM') as month,
         coalesce(e.full_name, e.email) as name,
         e.email as email,
         coalesce(cl.name,'Not named') as client,
         nullif(btrim(x.client_other),'') as other,
         x.market::text as market,
         -- Team names carry their market: "AMCC REG EG", "AMCC KSA".
         case when upper(coalesce(tm.name,'')) like '%KSA%' then 'KSA'
              when upper(coalesce(tm.name,'')) like '%UAE%' then 'UAE'
              when upper(coalesce(tm.name,'')) like '%EG%'  then 'EG' end as team_market,
         x.hours as hours,
         case when x.status = 'draft' then x.hours else 0 end as draft,
         case when x.work_type = 'amend' then x.hours else 0 end as amend,
         x.work_date as wd
    from ts_entries x
    join ts_employees e on e.id = x.employee_id
    left join ts_clients cl on cl.id = x.client_id
    left join ts_teams tm on tm.id = x.team_id
   where x.hours is not null
   -- Noor's own hours never appear in the report. Her standing instruction,
   -- and it covers every month: the ones already logged, this one, and
   -- whatever she logs later -- so it is a filter in the build rather than a
   -- one-off tidy of the sheet, which the next refresh would undo.
   --
   -- It filters the REPORT. Nothing is deleted: her 38 entries stay in
   -- ts_entries, she keeps filling her own timesheet, and the app still shows
   -- them to her. Only the mastersheet and everything downstream of it leave
   -- her out.
   and lower(e.email) <> 'noor.hussam@kijamii.com'
)
select json_agg(r order by r.month, r.name, r.client)::text as payload
  from (
    select month, name, email, client, other, market,
           sum(hours) as h,
           sum(draft) as draft,
           sum(amend) as amend,
           count(distinct wd) as days,
           -- The entry says one market, the team on the same entry says another.
           sum(case when market is not null and team_market is not null
                     and market <> team_market then hours else 0 end) as clash
      from src
     group by month, name, email, client, other, market
  ) r;
