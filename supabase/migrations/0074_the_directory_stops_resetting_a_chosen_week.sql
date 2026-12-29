-- A working week chosen by hand survives the directory.
--
-- ts_apply_directory derived the configuration from the market on every
-- profile load, and ts_my_profile() calls it on every page load. So setting
-- somebody to the new Monday-to-Friday week would have lasted until they next
-- opened the timesheet, and then silently reverted -- the same shape as the
-- market clobber fixed in 0072, which is why it is worth naming here.
--
-- The market still decides for everybody it can: EG and UAE get EG_UAE, KSA
-- gets KSA. MON_FRI is not derivable from a market -- two people in the same
-- market can work different weeks -- so once it has been set deliberately the
-- directory leaves it alone.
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
    -- Provisioned whether or not the sheet names an entity. A blank cell in a
    -- column nobody reads is not a reason to stop somebody logging their hours.
    now()
  )
  on conflict (email) do update set
    -- Nothing the sheet leaves blank may erase what is already on the row.
    markets                 = case when excluded.primary_market is null
                                   then ts_employees.markets
                                   else excluded.markets end,
    primary_market          = coalesce(excluded.primary_market, ts_employees.primary_market),
    department              = coalesce(excluded.department, ts_employees.department),
    title                   = coalesce(excluded.title, ts_employees.title),
    job_function            = coalesce(excluded.job_function, ts_employees.job_function),
    -- A week the market cannot imply is a deliberate choice, so keep it.
    timesheet_configuration = case
                                when ts_employees.timesheet_configuration = 'MON_FRI'
                                  then ts_employees.timesheet_configuration
                                when coalesce(excluded.primary_market,
                                              ts_employees.primary_market) = 'KSA'
                                  then 'KSA'::ts_config
                                else 'EG_UAE'::ts_config
                              end,
    onboarded_at            = coalesce(ts_employees.onboarded_at, excluded.onboarded_at),
    updated_at              = now()
  returning * into emp;

  return emp;
end;
$function$;
