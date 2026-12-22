import { userMessage } from '$lib/api/user-message';
import { api } from "$lib/api";
import type {
  Assignment,
  AssignmentUpdate,
  AttendanceRecord,
  DayOff,
  DayOvertime,
  PoolUser,
  Role,
  ScheduledLeave,
  ShiftCode,
} from "$lib/api/types";
import { access } from "$lib/auth/access.svelte";
import { toast } from "$lib/components/feedback/toast.svelte";
import { Filters } from "$lib/components/filter/filters.svelte";
import { ListSort, sortKeys } from "$lib/components/table/list-sort.svelte";
import {
  datesIn,
  WEEK_PRESETS,
  DATE_PRESETS,
  type DateRange,
} from "$lib/date/range";
import { ManageState } from "../manage/manage.svelte";
import { branchList } from "$lib/stores/branch";
import { assignmentColumns } from "./columns";
import { isMissed } from "./missed";
import { RANGE_FILTER } from "./params";
import { memoryKey, recall, remember } from "$lib/stores/memory";
import { termText } from '$lib/text/terms';
import { scheduleText } from '$lib/text/schedule';
import { format } from '$lib/text/format';

export type ScheduleQuery = { branch: string | null; range: DateRange | null };
export type ScheduleView = "grid" | "board" | "list";

/** A drop on the board, waiting for the admin to confirm it. */
export type PendingDrop =
  | { kind: "move"; item: Assignment; date: string }
  | { kind: "swap"; first: Assignment; second: Assignment };

const VIEW_KEY = memoryKey.view("jadwal_susunan");

/** The table is the opening view, because it reads the same as the list on a phone. */
function viewOf(stored: unknown): ScheduleView {
  return stored === "board" || stored === "list" ? stored : "grid";
}

function byDate<T extends { date: string }>(rows: T[]): Map<string, T[]> {
  const days = new Map<string, T[]>();
  for (const row of rows) {
    const day = days.get(row.date);
    if (day) day.push(row);
    else days.set(row.date, [row]);
  }
  return days;
}

export class ScheduleState extends ManageState<Assignment> {
  /** An approval given elsewhere shows up here by itself. */
  override readonly tables = ["leave_requests", "overtime_records"];

  readonly filters = new Filters([
    { kind: "select", key: "cabang", label: termText.branch, options: [] },
    {
      kind: "date",
      key: RANGE_FILTER,
      label: termText.range,
      presets: [...WEEK_PRESETS, ...DATE_PRESETS],
      reach: "future",
      empty: "week",
      onPage: true,
    },
    // Peran dibaca dari daftar karyawan, yang hanya dikirim ke pengatur jadwal.
    ...(access.allows("arrange_schedule")
      ? [{ kind: "select" as const, key: "peran", label: termText.role, options: [] }]
      : []),
  ]);

  readonly sort = new ListSort(
    "jadwal",
    sortKeys(assignmentColumns(() => undefined)),
    () => (this.page = 1),
  );

  private get permittedToArrange(): boolean {
    return access.allows("arrange_schedule");
  }

  get canMarkAttendance(): boolean {
    return access.allows("mark_attendance");
  }

  outlets = $state<{ id: string; name: string }[]>([]);
  view = $state<ScheduleView>(viewOf(recall(VIEW_KEY)));
  pool = $state<PoolUser[]>([]);
  codes = $state<ShiftCode[]>([]);
  roles = $state<Role[]>([]);
  daysOff = $state<DayOff[]>([]);
  leaves = $state.raw<ScheduledLeave[]>([]);
  private overtime = $state.raw<DayOvertime[]>([]);
  attendance = $state<AttendanceRecord[]>([]);
  range = $state<DateRange | null>(null);
  working = $state(false);
  /** True when attendance could not be read, so the board shows no marks and the attendance buttons wait for a reload. */
  attendanceFailed = $state(false);
  /** Only a finished read may call a shift missed. */
  private attendanceReady = $state(false);

  dropping = $state<PendingDrop | null>(null);
  releasing = $state<Assignment | null>(null);
  changeOpen = $state(false);
  bulkRemoveOpen = $state(false);

  get canArrange(): boolean {
    return this.permittedToArrange;
  }

  get branch(): string | null {
    return this.filters.get("cabang");
  }

  /** Everyone on screen is already read. */
  readEveryone = (): Promise<void> => Promise.resolve();

  get query(): ScheduleQuery {
    return {
      branch: this.filters.get("cabang"),
      range: this.filters.range(RANGE_FILTER),
    };
  }

  readonly dates = $derived.by((): string[] => {
    const range = this.range;
    return range ? datesIn(range) : [];
  });

  readonly codeById = $derived(
    new Map(this.codes.map((code) => [code.id, code])),
  );
  readonly workCodes = $derived(this.codes.filter((code) => !code.is_day_off));
  readonly dayOffCodes = $derived(this.codes.filter((code) => code.is_day_off));
  /** Only the codes that appear in the range on screen, so the legend stays short. */
  readonly usedCodes = $derived.by(() => {
    const used = new Set([
      ...this.items.map((item) => item.shift_code_id),
      ...this.daysOff.map((item) => item.shift_code_id),
    ]);
    return this.codes
      .filter((code) => used.has(code.id))
      .sort((a, b) => a.code.localeCompare(b.code));
  });
  /** The legend per branch, because the same code text can mean different hours in each branch. */
  readonly legend = $derived.by(() => {
    const groups = new Map<string, ShiftCode[]>();
    for (const code of this.usedCodes)
      groups.set(code.outlet_id, [...(groups.get(code.outlet_id) ?? []), code]);
    return [...groups]
      .map(([outletId, codes]) => ({
        outletId,
        name:
          this.outlets.find((outlet) => outlet.id === outletId)?.name ??
          termText.branch,
        codes,
      }))
      .sort((a, b) => a.name.localeCompare(b.name));
  });
  private readonly personById = $derived(
    new Map(this.pool.map((person) => [person.id, person])),
  );
  /** Only the people the search and the role filter leave; every view reads from these. */
  readonly shownPool = $derived(
    this.pool.filter((person) => this.matches(person.id, person.username)),
  );
  readonly shownItems = $derived(
    this.items.filter((item) => this.matches(item.user_id, item.user_username)),
  );
  private readonly shownDaysOff = $derived(
    this.daysOff.filter((item) =>
      this.matches(item.user_id, item.user_username),
    ),
  );
  /** Active people of a branch without a shift, a day off, or leave in the whole range on screen. */
  readonly unscheduled = $derived.by(() => {
    const planned = new Set(
      [...this.items, ...this.daysOff, ...this.leaves].map((item) => item.user_id),
    );
    return this.pool.filter(
      (person) => person.outlet_id && !planned.has(person.id),
    );
  });
  readonly people = $derived.by(() => {
    const people = new Map<string, string>();
    for (const person of this.shownPool)
      people.set(person.id, person.name || person.username);
    const onLeave = this.leaves.filter((item) =>
      this.matches(item.user_id, item.user_username),
    );
    for (const item of [...this.shownItems, ...this.shownDaysOff, ...onLeave])
      if (!people.has(item.user_id)) people.set(item.user_id, item.user_username);
    return [...people].sort((a, b) => a[1].localeCompare(b[1]));
  });

  private readonly attendanceIndex = $derived.by(() => {
    const bySchedule = new Map<string, AttendanceRecord>();
    const bySlot = new Map<string, AttendanceRecord>();
    for (const record of this.attendance) {
      if (record.schedule_id && !bySchedule.has(record.schedule_id))
        bySchedule.set(record.schedule_id, record);
      if (record.shift_code) {
        const key = `${record.user_id}|${record.date}|${record.shift_code}`;
        if (!bySlot.has(key)) bySlot.set(key, record);
      }
    }
    return { bySchedule, bySlot };
  });

  protected async fetch(): Promise<void> {
    const query = this.query;
    this.range = query.range;
    const outlets = await branchList();
    this.outlets = outlets;
    this.filters.setOptions(
      "cabang",
      outlets.map((outlet) => ({ value: outlet.id, label: outlet.name })),
    );
    const params = {
      start: query.range?.from,
      end: query.range?.to,
      outlet_id: query.branch ?? undefined,
    };
    const [assignments, daysOff, leaves, overtime, codes, roles, pool] = await Promise.all([
      api.schedule.assignments.list(params),
      api.schedule.daysOff.list(params),
      api.schedule.leaves(params),
      api.schedule.overtime.list(params),
      api.schedule.codes(),
      api.roles.list(),
      this.permittedToArrange
        ? api.schedule.pool({ outlet_id: params.outlet_id })
        : Promise.resolve<PoolUser[]>([]),
    ]);
    this.items = assignments;
    this.total = assignments.length;
    this.daysOff = daysOff;
    this.leaves = leaves;
    this.overtime = overtime;
    this.codes = codes;
    this.roles = roles;
    this.pool = pool;
    const present = new Set(pool.map((person) => person.role_name));
    this.filters.setOptions(
      "peran",
      roles
        .filter((role) => present.has(role.name))
        .map((role) => ({ value: role.id, label: role.name })),
    );
    this.attendance = [];
    this.attendanceFailed = false;
    this.attendanceReady = false;
    if (!this.canMarkAttendance) return;
    try {
      this.attendance = await api.attendance.range({
        start: query.range?.from,
        end: query.range?.to,
      });
      this.attendanceReady = true;
    } catch {
      this.attendanceFailed = true;
    }
  }

  /** The full name, or the username of someone outside the pool. */
  nameOf(userId: string, username: string): string {
    return this.personById.get(userId)?.name || username;
  }

  private matches(userId: string, username: string): boolean {
    const roleId = this.filters.get("peran");
    if (roleId) {
      const role = this.roles.find((item) => item.id === roleId);
      if (this.personById.get(userId)?.role_name !== role?.name) return false;
    }
    const term = this.search.toLowerCase();
    return [this.nameOf(userId, username), username].some((text) =>
      text.toLowerCase().includes(term),
    );
  }

  protected label(item: Assignment): string {
    return `${item.user_username} · ${item.date}`;
  }

  private readonly itemsByDate = $derived(
    byDate(this.shownItems),
  );
  private readonly daysOffByDate = $derived(
    byDate(this.shownDaysOff),
  );

  itemsOn = (date: string) => this.itemsByDate.get(date) ?? [];
  daysOffOn = (date: string) => this.daysOffByDate.get(date) ?? [];
  /** Read past the search, so a warning never misses someone who is filtered out. */
  isOff = (userId: string, date: string): boolean =>
    this.daysOff.some((item) => item.user_id === userId && item.date === date);
  /** People shown whose day holds no shift, day off, or leave. */
  unsetOn = (date: string): PoolUser[] => {
    const planned = new Set(
      [...this.itemsOn(date), ...this.daysOffOn(date)].map((item) => item.user_id),
    );
    return this.shownPool.filter(
      (person) =>
        person.outlet_id && !planned.has(person.id) && !this.leaveOn(person.id, date),
    );
  };
  overtimeOn = (userId: string, date: string) =>
    this.overtime.filter((item) => item.user_id === userId && item.date === date);
  leaveOn = (userId: string, date: string) =>
    this.leaves.find(
      (leave) =>
        leave.user_id === userId &&
        leave.start_date <= date &&
        date <= leave.end_date,
    );
  /** Leave on a day that holds nothing else for that person, so no card shows it yet. */
  leavesAloneOn = (date: string) => {
    const planned = new Set(
      [...this.itemsOn(date), ...this.daysOffOn(date)].map((item) => item.user_id),
    );
    return this.leaves.filter(
      (leave) =>
        leave.start_date <= date &&
        date <= leave.end_date &&
        !planned.has(leave.user_id) &&
        this.matches(leave.user_id, leave.user_username),
    );
  };
  codeOf = (id: string | null | undefined) =>
    id ? this.codeById.get(id) : undefined;

  attendanceFor(item: Assignment): AttendanceRecord | undefined {
    const code = this.codeOf(item.shift_code_id)?.code;
    const slot = code
      ? this.attendanceIndex.bySlot.get(`${item.user_id}|${item.date}|${code}`)
      : undefined;
    return this.attendanceIndex.bySchedule.get(item.id) ?? slot;
  }

  missed = (item: Assignment): boolean =>
    this.attendanceReady &&
    isMissed(item, this.attendanceFor(item), this.leaveOn(item.user_id, item.date));

  /** Runs one change, then reloads, because a small board is better always right than quickly stale. */
  private async act(
    work: () => Promise<unknown>,
    success: string,
    failure: string,
    reloadFirst = false,
  ): Promise<boolean> {
    this.working = true;
    try {
      await work();
      await this.load();
      toast.show(success);
      return true;
    } catch (error) {
      toast.show(userMessage(error, failure), "error");
      if (reloadFirst) await this.load();
      return false;
    } finally {
      this.working = false;
    }
  }

  setView(view: ScheduleView): void {
    this.view = view;
    remember(VIEW_KEY, view);
  }

  askMove(item: Assignment, date: string): void {
    if (item.date !== date) this.dropping = { kind: "move", item, date };
  }

  askSwap(first: Assignment, second: Assignment): void {
    if (first.user_id !== second.user_id)
      this.dropping = { kind: "swap", first, second };
  }

  async confirmDrop(): Promise<void> {
    const drop = this.dropping;
    this.dropping = null;
    if (drop?.kind === "move") await this.move(drop.item, drop.date);
    else if (drop?.kind === "swap") await this.swap(drop.first, drop.second);
  }

  private async move(item: Assignment, date: string): Promise<void> {
    await this.act(
      () => api.schedule.assignments.handOver(item.id, { date }),
      format(scheduleText.assignmentMoved, { name: this.nameOf(item.user_id, item.user_username) }),
      scheduleText.moveFailed,
    );
  }

  private async swap(first: Assignment, second: Assignment): Promise<void> {
    await this.act(
      () => api.schedule.assignments.swap(first.id, second.id),
      scheduleText.shiftSwapped,
      scheduleText.swapFailed,
    );
  }

  askRelease(item: Assignment): void {
    this.releasing = item;
  }

  async confirmRelease(): Promise<void> {
    const item = this.releasing;
    if (!item) return;
    this.releasing = null;
    await this.act(
      () => api.schedule.assignments.remove(item.id),
      format(scheduleText.unassigned, { name: this.nameOf(item.user_id, item.user_username) }),
      scheduleText.unassignFailed,
    );
  }

  closeDialogs(): void {
    this.releasing = null;
    this.changeOpen = false;
    this.bulkRemoveOpen = false;
    this.actionError = "";
  }

  async changeSelected(
    changes: Record<string, string | number | boolean>,
  ): Promise<void> {
    await this.bulk(
      "diubah",
      (ids) =>
        api.schedule.assignments.bulk.update(ids, changes as AssignmentUpdate),
      () => (this.changeOpen = false),
    );
  }

  async removeSelected(): Promise<void> {
    await this.bulk(
      "dihapus",
      (ids) => api.schedule.assignments.bulk.remove(ids),
      () => (this.bulkRemoveOpen = false),
    );
  }
}
