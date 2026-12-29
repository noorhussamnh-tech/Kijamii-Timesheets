/** Shared domain types. These mirror the database enums exactly. */

/**
 * The three entities that employ people.
 *
 * Kept because the database still records one on every person and every
 * entry -- it is what decides a working week, and what breaks a tie when an
 * account belongs to more than one of somebody's teams. It is no longer shown
 * anywhere, filtered on, or exported: the CEO's call is that the company is
 * not managed by market at this stage, and a column nobody manages by is a
 * column that only invites the wrong question.
 */
export type Market = "EG" | "UAE" | "KSA";
export type TimesheetConfigId = "EG_UAE" | "KSA" | "MON_FRI";
export type EmployeeRole = "employee" | "admin";
/** `returned` and `approved` exist in the schema but are not used in v1. */
export type SubmissionStatus = "draft" | "submitted" | "returned" | "approved";
/** What the admin overview shows for someone with no record for a week. */
export type WeekStatus = SubmissionStatus | "missing";

export interface Employee {
  id: string;
  fullName: string;
  email: string;
  department: string | null;
  /** Job title, from the company directory. Not editable in the app. */
  title: string | null;
  /** The craft above the title -- Art, Copywriting, Account Management. */
  jobFunction: string | null;
  configuration: TimesheetConfigId | null;
  expectedWeeklyHours: number;
  role: EmployeeRole;
  active: boolean;
  /**
   * Whether the directory has told us enough to run a timesheet: an entity,
   * and therefore a working week. Everybody in the sheet is; somebody whose
   * entity we could not read is not, and is shown what is missing.
   */
  provisioned: boolean;
}

export interface ReferenceOption {
  id: string;
  name: string;
}

export interface ClientOption extends ReferenceOption {
  sector: string | null;
  /** The single free-text client; selecting it reveals a name input. */
  isOther: boolean;
}

export interface ReferenceData {
  clients: ClientOption[];
  services: ReferenceOption[];
  projectTypes: ReferenceOption[];
  taskTypes: ReferenceOption[];
  departments: ReferenceOption[];
}

/** A single row of the timesheet grid. */
/**
 * Whether a row is work being done for the first time or a revision of work
 * already delivered.
 *
 * This used to be answered inside Project Type, where "Amend" sat beside
 * "Campaign" and "Reels" -- which made a revision of a campaign and a campaign
 * itself two answers to the same question, and forced a choice between them.
 * They are separate questions and are asked separately.
 */
export type WorkType = "new_task" | "amend";

export const WORK_TYPE_LABELS: Record<WorkType, string> = {
  new_task: "New Task",
  amend: "Amend",
};

export interface TimesheetEntry {
  id: string;
  workDate: string;
  clientId: string;
  clientOther: string;
  serviceId: string;
  projectType: string;
  task: string;
  /** Null until the person chooses. Never assumed. */
  workType: WorkType | null;
  /** Which team the hour belongs to. Derived on save from the account and
   *  the teams this person is staffed on -- never typed, never sent. */
  teamId: string;
  projectNote: string;
  /** Empty string while the field is blank; drafts may hold incomplete rows. */
  hours: number | "";
  billable: boolean;
  status: SubmissionStatus;
}

export interface WeekSubmission {
  id: string;
  status: SubmissionStatus;
  revision: number;
  submittedAt: string | null;
  updatedAt: string | null;
  totalHours: number;
  billableHours: number;
  nonBillableHours: number;
  expectedHours: number;
  missingHours: number;
}

export interface WeekData {
  weekStart: string;
  submission: WeekSubmission | null;
  entries: TimesheetEntry[];
  lockedDays: string[];
}

/**
 * One day that has something logged against it.
 *
 * The status is the day's own, not its week's: submitting files every finished
 * row and leaves the rest, so a week can be half sent while a day inside it is
 * wholly sent or wholly waiting.
 */
export interface MyDaySummary {
  date: string;
  status: SubmissionStatus;
  /** The last moment anything on this day was sent. */
  submittedAt: string | null;
  totalHours: number;
  billableHours: number;
  rowCount: number;
}

export interface AdminEmployeeStatus {
  employeeId: string;
  name: string;
  email: string;
  department: string | null;
  manager: string | null;
  /** Every team the OPS list staffs them onto. Empty for the people it
   *  staffs onto none. */
  teams: string[];
  expectedHours: number;
  status: WeekStatus;
  /** Filed hours only, so this ties to every export. */
  totalHours: number;
  /** Logged but not filed. Reported apart rather than folded in, because
   *  "logged nothing" and "has not filed" are different problems. */
  draftHours: number;
  submittedAt: string | null;
}
