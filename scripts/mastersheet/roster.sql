-- The roster behind "Dedication vs plan" and "Not logging", from the database.
--
-- These two tabs used to be built only from org.json, a snapshot of the OPS
-- employee list taken by hand. Anyone who started logging after that snapshot
-- was simply absent from both: their hours were in Entries, Master data,
-- Account x person and By account, but the "All people" row did not add up and
-- nobody chasing the timesheet could see them. On 27 December that was four
-- people and 30.50 hours.
--
-- The timesheet already knows who everybody is, so it answers here instead.
-- regen.py keeps whatever org.json curates for the people it carries and fills
-- in the rest from this, so somebody who logs an hour is on the report the
-- same day, with no edit to a committed file.
--
-- `pct` is the planned dedication per team; the team name carries the market
-- ("AMCC REG EG", "AMCC KSA"), which is how build_master.py splits the plan.
select json_build_object(
  'people', (
    select coalesce(json_agg(json_build_object(
             'name',      coalesce(e.full_name, e.email),
             'seat',      'Member',
             'email',     lower(e.email),
             'entity',    e.primary_market::text,
             'manager',   d.manager,
             'function',  coalesce(e.job_function, e.department),
             'sub_unit',  d.sub_unit,
             'in_report', true,
             -- The team the person is most staffed onto. org.json labels this
             -- column with a manager's short name; for anyone it does not
             -- carry, the team's own name is the honest answer.
             'pilot_team', (
               select t.name from ts_employee_teams et
                 join ts_teams t on t.id = et.team_id
                where et.email = lower(e.email)
                order by et.dedication_pct desc nulls last, t.name
                limit 1)
           ) order by coalesce(e.full_name, e.email)), '[]'::json)
      from ts_employees e
      left join ts_employee_directory d on d.email = lower(e.email)
     where e.active
       and (e.logs_timesheet
            or exists (select 1 from ts_entries x where x.employee_id = e.id))
       and lower(e.email) <> 'noor.hussam@kijamii.com'
  ),
  'planned', (
    select coalesce(json_agg(json_build_object(
             'email', lower(e.email),
             'team',  t.name,
             'pct',   et.dedication_pct
           ) order by lower(e.email), t.name), '[]'::json)
      from ts_employees e
      join ts_employee_teams et on et.email = lower(e.email)
      join ts_teams t on t.id = et.team_id
     where e.active
       and coalesce(et.dedication_pct, 0) > 0
       and lower(e.email) <> 'noor.hussam@kijamii.com'
  ),
  -- Everybody active, with both the name they are displayed under and the
  -- legal name People & Culture write. The Manager column is free text typed
  -- against the legal name, so resolving it needs both spellings, and it names
  -- people who do not log timesheets themselves -- the CEO, the CFO, the
  -- director of People & Culture -- so this is not limited to loggers.
  'directory', (
    select coalesce(json_agg(json_build_object(
             'email',   lower(e.email),
             'display', coalesce(e.full_name, e.email),
             'legal',   d.full_name
           ) order by lower(e.email)), '[]'::json)
      from ts_employees e
      left join ts_employee_directory d on d.email = lower(e.email)
     where e.active
  ),
  'who', (
    -- Hours, days and last-logged are recomputed by regen.py from the live
    -- entries. Only `signed_in` genuinely belongs here: it cannot be inferred
    -- from entries, and somebody who has never logged must stay on the list at
    -- zero rather than vanish from it.
    select coalesce(json_agg(json_build_object(
             'name',      coalesce(e.full_name, e.email),
             'email',     lower(e.email),
             'signed_in', e.auth_user_id is not null,
             'h', 0, 'days', 0, 'last', null
           ) order by coalesce(e.full_name, e.email)), '[]'::json)
      from ts_employees e
     where e.active
       and (e.logs_timesheet
            or exists (select 1 from ts_entries x where x.employee_id = e.id))
       and lower(e.email) <> 'noor.hussam@kijamii.com'
  )
)::text as payload;
