import { useEffect, useState, type ReactNode } from "react";
import { Link, useNavigate, useRouterState } from "@tanstack/react-router";
import { CalendarClock, History, LogOut, Menu, ShieldCheck, Sparkles, Users } from "lucide-react";

import { AuthGate } from "@/components/AuthGate";
import { Avatar } from "@/components/Avatar";
import { KijamiiMark } from "@/components/KijamiiMark";
import { isNewYearSeason } from "@/components/NewYearSparkle";
import { SparkleSoundToggle } from "@/components/SparkleSoundToggle";
import { primeSparkleAudio } from "@/lib/sparkle-sound";
import { ThemeToggle } from "@/components/ThemeToggle";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/utils";

/**
 * `only` is who the entry is for. Everything without one is for everybody;
 * "team" appears for whoever the employee list puts somebody under, whether
 * or not they are an admin, and "admin" only for admins.
 */
const NAV = [
  // "My Week", not "My Timesheet". The word is what people resist, and the
  // page is a week either way.
  { to: "/timesheet", label: "My Week", icon: CalendarClock },
  // A clipboard said "a list"; the page is the weeks behind you.
  { to: "/submissions", label: "Previous Submissions", icon: History },
  { to: "/insights", label: "My Time", icon: Sparkles },
  { to: "/team", label: "My Team", icon: Users, only: "team" },
  { to: "/admin", label: "Admin Overview", icon: ShieldCheck, only: "admin" },
] as const;

function NavLinks({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = useRouterState({ select: (state) => state.location.pathname });
  const { employee, teamScope } = useAuth();
  const isAdmin = employee?.role === "admin";
  const managesSomebody = (teamScope?.reports ?? 0) > 0;

  const visible = NAV.filter((item) => {
    if (!("only" in item)) return true;
    return item.only === "admin" ? isAdmin : managesSomebody;
  });

  return (
    <nav className="flex flex-col gap-0.5">
      {visible.map((item) => {
        const active = pathname.startsWith(item.to);
        return (
          <Link
            key={item.to}
            to={item.to}
            onClick={onNavigate}
            aria-current={active ? "page" : undefined}
            className={cn(
              // Every destination reads white and bold, whether or not you are
              // on it. Dimming the ones you are not on made the rail look
              // half-disabled, and these are five places you are allowed to
              // go, not four greyed-out ones and a live one. The page you are
              // on is still unmistakable -- it carries the filled pill and the
              // lime icon -- so the state is shown by what is added rather
              // than by taking legibility away from everything else.
              "flex items-center gap-2.5 rounded-md px-3 py-2 text-[13px] font-bold transition-colors",
              active
                ? "bg-sidebar-accent text-sidebar-accent-foreground"
                : "text-sidebar-accent-foreground hover:bg-sidebar-accent/60",
            )}
          >
            {/* The icon takes the accent on the page you are on, so the
                sidebar answers "where am I" from the shape as well as the
                fill behind it. */}
            <item.icon className={cn("size-[17px] shrink-0", active && "text-sidebar-primary")} />
            <span className="truncate">{item.label}</span>
          </Link>
        );
      })}
    </nav>
  );
}

function ShellChrome({
  title,
  description,
  actions,
  children,
}: {
  title: string;
  description?: string | undefined;
  actions?: ReactNode | undefined;
  children: ReactNode;
}) {
  const { employee, session, signOut } = useAuth();

  /*
   * The picture on their Google account, which the sign-in already carries --
   * so a face costs no upload, no bucket and no settings page. Absent for
   * anybody whose Google account has none, and the initials take over.
   */
  const photo =
    typeof session?.user.user_metadata?.["avatar_url"] === "string"
      ? (session.user.user_metadata["avatar_url"] as string)
      : null;
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  // Read once on mount, like the sweep itself, so the control cannot appear
  // or vanish mid-session because a clock ticked past midnight.
  const [sparkleSeason] = useState(() => isNewYearSeason());

  /*
   * Unlock audio on the first click or keypress anywhere in the app, which is
   * almost always long before anything wants to make a sound. Done here rather
   * than in the sweep because by the time the sweep exists it is too late: the
   * gesture that would have authorised it has usually already happened on
   * another page.
   */
  useEffect(() => {
    if (sparkleSeason) primeSparkleAudio();
  }, [sparkleSeason]);

  const handleSignOut = async () => {
    await signOut();
    void navigate({ to: "/", replace: true });
  };

  /*
   * Who the company says this person is.
   *
   * Read-only, and shown rather than hidden precisely because it is no longer
   * asked for: if the employee list has somebody in the wrong department, the
   * fastest way for that to be found is for them to see it every day. It used
   * to be a control that reopened the questionnaire; there is no questionnaire
   * to reopen.
   */
  const placement = employee?.department ?? "";

  return (
    <div className="min-h-screen bg-background lg:grid lg:grid-cols-[248px_minmax(0,1fr)]">
      <aside className="rail-gradient sticky top-0 hidden h-screen flex-col justify-between px-4 py-5 lg:flex">
        <div className="space-y-6">
          <KijamiiMark />
          <div>
            <p className="label-xs mb-2 px-3 text-sidebar-foreground/50">Workspace</p>
            <NavLinks />
          </div>
        </div>
        <div className="rounded-lg bg-sidebar-accent/60 p-3">
          <div className="flex items-center gap-2.5">
            <Avatar name={employee?.fullName ?? ""} src={photo} className="size-9" />
            <p className="min-w-0 truncate text-[13px] font-semibold text-sidebar-accent-foreground">
              {employee?.fullName}
            </p>
          </div>
          <p className="truncate text-[11px] text-sidebar-foreground/60">{employee?.email}</p>
          {employee?.title && (
            <p className="mt-1 truncate text-[11px] text-sidebar-foreground/60">{employee.title}</p>
          )}
          {placement && (
            <p className="truncate text-[11px] text-sidebar-foreground/50">{placement}</p>
          )}
          <button
            onClick={() => void handleSignOut()}
            className="mt-2.5 inline-flex items-center gap-1.5 text-[12px] font-medium text-sidebar-foreground/70 transition-colors hover:text-sidebar-primary"
          >
            <LogOut className="size-3.5" /> Sign out
          </button>
        </div>
      </aside>

      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-30 border-b bg-surface/80 backdrop-blur-xl">
          {/* Three pixels of the full gradient, pinned to the top of the
              working area. It is the whole brand statement on this screen and
              it asks for none of the attention the week below it needs. */}
          <div aria-hidden className="brand-hairline h-[3px] w-full" />
          <div className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 px-4 py-3 sm:px-6">
            <div className="flex min-w-0 items-center gap-3">
              <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
                <SheetTrigger asChild>
                  <Button variant="outline" size="icon" className="shrink-0 lg:hidden">
                    <Menu className="size-4" />
                    <span className="sr-only">Open navigation</span>
                  </Button>
                </SheetTrigger>
                <SheetContent side="left" className="rail-gradient w-[260px] p-4">
                  <SheetTitle className="sr-only">Navigation</SheetTitle>
                  <div className="space-y-6">
                    <KijamiiMark />
                    <NavLinks onNavigate={() => setMobileOpen(false)} />
                    <button
                      onClick={() => void handleSignOut()}
                      className="inline-flex items-center gap-1.5 px-3 text-[12px] font-medium text-sidebar-foreground/70"
                    >
                      <LogOut className="size-3.5" /> Sign out
                    </button>
                  </div>
                </SheetContent>
              </Sheet>
              <div className="min-w-0">
                <h1 className="truncate text-base font-bold sm:text-lg">{title}</h1>
                {description && (
                  <p className="truncate text-xs text-muted-foreground">{description}</p>
                )}
              </div>
            </div>
            <div className="flex shrink-0 items-center gap-2">
              {placement && (
                <span
                  title="From the company employee list. Ask People & Culture if it is wrong."
                  className="hidden items-center gap-1.5 rounded-md border px-2.5 py-1.5 text-xs font-semibold sm:inline-flex"
                >
                  {placement}
                </span>
              )}
              {actions}
              {/* Only while the sweep is running. A speaker icon that controls
                  nothing is worse than no speaker icon. */}
              {sparkleSeason && <SparkleSoundToggle />}
              <ThemeToggle />
              <div className="hidden items-center gap-2 border-l pl-3 sm:flex">
                <Avatar name={employee?.fullName ?? ""} src={photo} className="size-8" />
                <div className="hidden leading-tight lg:block">
                  <p className="text-[13px] font-semibold">{employee?.fullName}</p>
                </div>
              </div>
            </div>
          </div>
        </header>
        <main className="min-w-0 flex-1 px-4 py-5 sm:px-6 sm:py-6">{children}</main>
      </div>
    </div>
  );
}

export function AppShell(props: {
  title: string;
  description?: string | undefined;
  actions?: ReactNode | undefined;
  children: ReactNode;
}) {
  return (
    <AuthGate>
      <ShellChrome {...props} />
    </AuthGate>
  );
}
