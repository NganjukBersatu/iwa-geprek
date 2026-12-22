import { api } from '$lib/api';
import type { Assignment, AttendanceRecord, DayOff, DayOvertime, PoolUser, Role, ScheduledLeave, ShiftCode } from '$lib/api/types';
import { userMessage } from '$lib/api/user-message';
import { access } from '$lib/auth/access.svelte';
import { datesIn, type DateRange } from '$lib/date/range';
import { scheduleText } from '$lib/text/schedule';
import type { DaySource } from './day-edit.svelte';
import { isMissed } from './missed';

/** One person's schedule over the range picked on the schedule page; the days are set in the same sheet as there. */
export class PersonSchedule implements DaySource {
	loading = $state(true);
	error = $state('');
	/** This person's days, plus everyone's of a date once a swap asks for them. */
	items = $state.raw<Assignment[]>([]);
	daysOff = $state.raw<DayOff[]>([]);
	private overtime = $state.raw<DayOvertime[]>([]);
	leaves = $state.raw<ScheduledLeave[]>([]);
	codes = $state.raw<ShiftCode[]>([]);
	roles = $state.raw<Role[]>([]);
	attendance = $state.raw<AttendanceRecord[]>([]);
	attendanceFailed = $state(false);
	/** Only a finished read may call a shift missed. */
	private attendanceReady = $state(false);
	pool = $state.raw<PoolUser[]>([]);
	/** One person belongs to one branch, so there is nothing to narrow. */
	readonly branch = null;
	readonly dates: string[];

	constructor(
		readonly userId: string,
		readonly range: DateRange
	) {
		this.dates = datesIn(range);
	}

	readonly person = $derived(this.pool.find((person) => person.id === this.userId));
	readonly name = $derived(this.person?.name || this.person?.username || this.items.find((item) => item.user_id === this.userId)?.user_username || '');
	readonly workCodes = $derived(this.codes.filter((code) => !code.is_day_off));
	readonly dayOffCodes = $derived(this.codes.filter((code) => code.is_day_off));

	get canArrange(): boolean {
		return access.allows('arrange_schedule');
	}

	itemsOn = (date: string): Assignment[] => this.items.filter((item) => item.user_id === this.userId && item.date === date).sort((a, b) => this.startOf(a).localeCompare(this.startOf(b)));
	daysOffOn = (date: string): DayOff[] => this.daysOff.filter((item) => item.user_id === this.userId && item.date === date);
	leaveOn = (date: string): ScheduledLeave | undefined => this.leaves.find((leave) => leave.start_date <= date && date <= leave.end_date);
	overtimeOn = (userId: string, date: string): DayOvertime[] => this.overtime.filter((item) => item.user_id === userId && item.date === date);
	codeOf = (id: string | null | undefined): ShiftCode | undefined => this.codes.find((code) => code.id === id);
	attendanceOf = (item: Assignment): AttendanceRecord | undefined =>
		this.attendance.find((record) => record.schedule_id === item.id) ?? this.attendance.find((record) => record.date === item.date && !!record.shift_code && record.shift_code === this.codeOf(item.shift_code_id)?.code);

	missed = (item: Assignment): boolean => this.attendanceReady && isMissed(item, this.attendanceOf(item), this.leaveOn(item.date));

	/** Only read when asked, because the page itself shows one person. */
	async readEveryone(date: string): Promise<void> {
		const params = { start: date, end: date };
		const [items, daysOff] = await Promise.all([api.schedule.assignments.list(params), api.schedule.daysOff.list(params)]);
		this.items = [...this.items.filter((item) => item.date !== date), ...items];
		this.daysOff = [...this.daysOff.filter((item) => item.date !== date), ...daysOff];
	}

	private startOf(item: Assignment): string {
		return this.codeOf(item.shift_code_id)?.start_clock ?? '';
	}

	async load(): Promise<void> {
		const params = { start: this.range.from, end: this.range.to, user_id: this.userId };
		try {
			const [items, daysOff, leaves, overtime, codes, roles, pool] = await Promise.all([
				api.schedule.assignments.list(params),
				api.schedule.daysOff.list({ start: params.start, end: params.end }),
				api.schedule.leaves({ start: params.start, end: params.end }),
				api.schedule.overtime.list({ start: params.start, end: params.end }),
				api.schedule.codes(),
				api.roles.list(),
				access.allows('arrange_schedule') ? api.schedule.pool() : Promise.resolve<PoolUser[]>([])
			]);
			this.items = items;
			this.daysOff = daysOff.filter((item) => item.user_id === this.userId);
			this.leaves = leaves.filter((item) => item.user_id === this.userId);
			this.overtime = overtime;
			this.codes = codes;
			this.roles = roles;
			this.pool = pool;
			this.error = '';
		} catch (cause) {
			this.error = userMessage(cause, scheduleText.personLoadFailed);
			return;
		} finally {
			this.loading = false;
		}
		if (!access.allows('mark_attendance')) return;
		try {
			this.attendance = await api.attendance.range(params);
			this.attendanceFailed = false;
			this.attendanceReady = true;
		} catch {
			this.attendanceFailed = true;
			this.attendanceReady = false;
		}
	}
}
