-- A blank cell in the directory erases nothing.
--
-- ts_my_profile() calls ts_apply_directory() on every profile load, and that
-- function used to overwrite market, department, title, job function and
-- working week unconditionally from the directory row. A directory row with
-- no entity -- which was every joiner since the last People & Culture sync --
-- therefore nulled that person's market each time they opened the timesheet.
-- Eight people were sitting at a null market from exactly this, and it is the
-- same mechanism that put the "your record is missing a region" page in front
-- of somebody who was fully set up.
--
-- Two changes. The sub-unit is read for a market when the entity is blank,
-- because People & Culture write it there for the Saudi teams. And a value
-- the directory does not carry no longer overwrites one that is already on
-- the employee row.

-- The sub-unit carries the market for the Saudi teams.
create or replace function public.ts_subunit_market(p_sub_unit text)
returns ts_market
language sql
immutable
set search_path to 'public', 'pg_temp'
as $function$
  -- People & Culture write the market into the sub-unit for the Saudi teams:
  -- 'AMCC KSA', 'Community Management|KSA', 'Accounting|KSA'. Nothing in that
  -- column names Egypt or the Emirates -- 'AMCC REG', 'REG 1', 'Studio' and
  -- the rest are regional or market-less -- so KSA is the only market this
  -- column can settle.
  select case
           when lower(btrim(coalesce(p_sub_unit, ''))) ~ '(^|[^a-z])ksa([^a-z]|$)'
             then 'KSA'::ts_market
           else null::ts_market
         end;
$function$;

create or replace function public.ts_apply_directory(p_email text)
returns ts_employees
language plpgsql
security definer
set search_path to 'public', 'pg_temp'
as $function$
declare
  d    ts_employee_directory;
  addr text := lower(btrim(coalesce(p_email, '')));
  m    ts_market;
  emp  ts_employees;
begin
  select * into d from ts_employee_directory where email = addr;
  if not found then
    return null;
  end if;

  -- The entity names the employing market. Where it is blank the sub-unit
  -- often still carries it, so read that before giving up. The entity always
  -- wins where both are readable: a Cairo-employed designer staffed on a
  -- Saudi account is employed in Egypt.
  m := coalesce(ts_directory_market(d.entity), ts_subunit_market(d.sub_unit));

  insert into ts_employees (
    full_name, email, markets, primary_market, department, title, job_function,
    timesheet_configuration, onboarded_at
  ) values (
    d.full_name,
    d.email,
    case when m is null then '{}'::ts_market[] else array['EG', 'UAE', 'KSA']::ts_market[] end,
    m,
    ts_directory_department(d.business_unit, d.sub_unit),
    d."position",
    d."function",
    (case when m = 'KSA' then 'KSA' else 'EG_UAE' end)::ts_config,
    -- Provisioned whether or not the sheet names an entity.
    --
    -- The entity used to be the gate: nothing readable in that column meant
    -- no market, so no working week, so no timesheet, and the person was
    -- shown a page telling them they were incomplete. That was defensible
    -- while the company was run by market. It is not any more -- market is
    -- gone from every screen and every export -- and a blank cell in a
    -- column nobody reads is not a reason to stop somebody logging their
    -- hours. The entity still picks the working week on the line above when
    -- it is there; Sunday to Thursday applies when it is not.
    now()
  )
  on conflict (email) do update set
    -- Nothing the sheet leaves blank may erase what is already on the row.
    -- A blank cell means the sheet is quiet about a field, not that the
    -- field should be emptied.
    markets                 = case when excluded.primary_market is null
                                   then ts_employees.markets
                                   else excluded.markets end,
    primary_market          = coalesce(excluded.primary_market, ts_employees.primary_market),
    department              = coalesce(excluded.department, ts_employees.department),
    title                   = coalesce(excluded.title, ts_employees.title),
    job_function            = coalesce(excluded.job_function, ts_employees.job_function),
    -- Follows the market the row ends up with, not the one the sheet named.
    timesheet_configuration = (case
                                 when coalesce(excluded.primary_market,
                                               ts_employees.primary_market) = 'KSA'
                                   then 'KSA' else 'EG_UAE'
                               end)::ts_config,
    onboarded_at            = coalesce(ts_employees.onboarded_at, excluded.onboarded_at),
    updated_at              = now()
  returning * into emp;

  return emp;
end;
$function$;
