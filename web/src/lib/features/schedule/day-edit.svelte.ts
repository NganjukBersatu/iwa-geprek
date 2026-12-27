import { SvelteSet } from 'svelte/reactivity';
import { api } from '$lib/api';
import type { Assignment, AttendanceRecord, DayOff, DayOvertime, PoolUser, RegularShift, RegularShiftOwnDays, RegularShiftPlan, Role, ScheduledLeave, ShiftCode } from '$lib/api/types';
import { userMessage } from '$lib/api/user-message';
import { toast } from '$lib/components/feedback/toast.svelte';
import { datesIn, formatDate, formatRange, shiftDays, todayIso, type DateRange } from '$lib/date/range';
import { fromWibInput } from '$lib/date/wib';
import { assignableRoles } from '$lib/features/roles/assignable';
import { clockMinutes, formatClockRange } from '$lib/format/datetime';
import { format } from '$lib/text/format';
import { scheduleText } from '$lib/text/schedule';
import { weekdayOf } from './weekday';

const WEEK = scheduleText.weekdays.length;

type Target = { userId: string; date: string };
/** How long the choice holds: the dates picked, or every week until it is changed. */
export type Reach = 'dates' | 'weekly';

/** What the sheet reads from the page it is on. */
export interface DaySource {
	readonly canArrange: boolean;
	/** The branch the page is narrowed to, if any. */
	readonly branch: string | null;
	readonly pool: PoolUser[];
	readonly roles: Role[];
	readonly workCodes: ShiftCode[];
	readonly dayOffCodes: ShiftCode[];
	readonly items: Assignment[];
	readonly daysOff: DayOff[];
	readonly leaves: ScheduledLeave[];
	codeOf(id: string | null | undefined): ShiftCode | undefined;
	overtimeOn(userId: string, date: string): DayOvertime[];
	attendanceFor(item: Assignment): AttendanceRecord | undefined;
	/** True once attendance was read; stays false without the permission to see it. */
	readonly attendanceReady: boolean;
	readonly attendanceFailed: boolean;
	/** Makes sure everyone's shifts of that date are read, for swapping with someone else. */
	readEveryone(date: string): Promise<void>;
	load(): Promise<void>;
}

/** The one sheet that sets schedules: opened from a day of one person, or for anyone from the page's main button. */
export class DayEdit {
	target = $state.raw<Target | null>(null);
	/** The shifts tapped; with `off` the day is a day off instead. */
	codeIds = $state<string[]>([]);
	off = $state(false);
	/** Everyone's regular shift by person; undefined while it is being read. */
	private rules = $state.raw<Map<string, RegularShift> | undefined>(undefined);
	/** True while the sheet is open without a day tapped first. */
	arranging = $state(false);
	branch = $state('');
	readonly people = new SvelteSet<string>();
	readonly weekdays = new SvelteSet<number>();
	reach = $state<Reach>('dates');
	range = $state.raw<DateRange | null>(null);
	/** The days set by hand that wait for an answer before saving; null while nothing is asked. */
	asked = $state.raw<RegularShiftOwnDays[] | null>(null);
	/** What the sheet is doing: picking people, setting the day, giving the shift away, or recording overtime. */
	mode = $state<'people' | 'day' | 'trade' | 'overtime'>('day');
	overtimeFrom = $state('');
	overtimeTo = $state('');
	overtimeNote = $state('');
	tradeId = $state('');
	partner = $state('');
	toDate = $state('');
	saving = $state(false);
	error = $state('');

	constructor(private readonly schedule: DaySource) {}

	private readonly person = $derived.by(() => this.schedule.pool.find((person) => person.id === this.target?.userId));
	readonly name = $derived(this.person?.name || this.person?.username || '');
	readonly choices = $derived.by(() =>
		this.schedule.workCodes.filter((code) => code.outlet_id === this.branch).sort((a, b) => (a.start_clock ?? '').localeCompare(b.start_clock ?? ''))
	);
	readonly staff = $derived.by(() => this.schedule.pool.filter((person) => person.outlet_id === this.branch).sort((a, b) => this.nameOf(a).localeCompare(this.nameOf(b))));
	/** Everyone picked, by name. */
	readonly who = $derived.by(() => this.staff.filter((person) => this.people.has(person.id)).map(this.nameOf));
	/** Up to a week every date picked changes, so there are no weekdays to pick. */
	readonly picksDays = $derived(this.reach === 'weekly' || (this.range !== null && datesIn(this.range).length > WEEK));
	readonly ready = $derived(
		this.people.size > 0 && (this.off || this.codeIds.length > 0) && this.weekdays.size > 0 && (this.reach === 'weekly' ? this.rules !== undefined : this.range !== null)
	);
	readonly dayName = $derived(this.target ? scheduleText.weekdays[weekdayOf(this.target.date)]! : '');
	/** A weekly shift only counts from today on. */
	readonly mayRepeat = $derived(!this.target || this.target.date >= todayIso());

	nameOf = (person: PoolUser): string => person.name || person.username;

	/** Codes belong to a branch, so only an active person placed at one can be set here. */
	mayEdit = (userId: string): boolean => this.schedule.canArrange && this.schedule.pool.some((person) => person.id === userId && person.outlet_id);

	readonly current = $derived.by(() => {
		if (!this.target) return '';
		const codes = this.held(this.target).map((item) => this.schedule.codeOf(item.shift_code_id)?.code ?? scheduleText.noCode);
		if (codes.length > 0) return codes.join(' + ');
		return this.isOff(this.target) ? scheduleText.dayOffLower : scheduleText.notSet;
	});

	readonly heldItems = $derived.by(() => (this.target ? this.held(this.target) : []));
	/** Everyone else of the branch on that date: one entry per shift to swap with, or one to take over. */
	readonly partners = $derived.by(() => {
		const target = this.target;
		if (!target) return [];
		const given = this.heldItems.find((item) => item.id === this.tradeId)?.shift_code_id;
		return this.schedule.pool
			.filter((person) => person.outlet_id === this.person?.outlet_id && person.id !== target.userId)
			.sort((a, b) => (a.name || a.username).localeCompare(b.name || b.username))
			.flatMap((person) => {
				const name = person.name || person.username;
				const slot = { userId: person.id, date: target.date };
				const held = this.held(slot);
				// Shift yang sama tidak ditawarkan, karena tidak ada yang berubah.
				if (held.length > 0) return held.filter((item) => item.shift_code_id !== given).map((item) => ({ value: `swap:${item.id}`, name, label: format(scheduleText.tradeSwap, { name, shift: this.schedule.codeOf(item.shift_code_id)?.code ?? scheduleText.noCode }) }));
				const state = this.isOff(slot) ? scheduleText.dayOffLower : scheduleText.notSet.toLowerCase();
				return [{ value: `cover:${person.id}`, name, label: format(scheduleText.tradeCover, { name, state }) }];
			});
	});
	readonly tradeReady = $derived(this.tradeId !== '' && (this.partner !== '' || (this.toDate !== '' && this.toDate !== this.target?.date)));

	private readonly lastCode = $derived.by(() => this.heldItems.map((item) => this.schedule.codeOf(item.shift_code_id)).sort((a, b) => (a?.start_clock ?? '').localeCompare(b?.start_clock ?? '')).at(-1));
	readonly overtime = $derived.by(() => (this.target ? this.schedule.overtimeOn(this.target.userId, this.target.date) : []));
	/** The shifts of the tapped day with their hours and what was clocked. */
	readonly shifts = $derived.by(() =>
		this.heldItems.map((item) => {
			const code = this.schedule.codeOf(item.shift_code_id);
			return { id: item.id, code: code?.code ?? scheduleText.noCode, hours: formatClockRange(code?.start_clock, code?.end_clock), record: this.schedule.attendanceFor(item) };
		})
	);
	readonly offDays = $derived.by(() => this.schedule.daysOff.filter((item) => item.user_id === this.target?.userId && item.date === this.target.date));
	/** Approved leave of the tapped day that no shift line already states. */
	readonly leaves = $derived.by(() => {
		const target = this.target;
		if (!target) return [];
		return this.schedule.leaves.filter(
			(leave) => leave.user_id === target.userId && leave.start_date <= target.date && target.date <= leave.end_date && !this.shifts.some((shift) => shift.record?.status === leave.type)
		);
	});
	readonly attendanceReady = $derived.by(() => this.schedule.attendanceReady);
	readonly attendanceFailed = $derived.by(() => this.schedule.attendanceFailed);
	readonly overtimeReady = $derived(this.overtimeFrom !== '' && this.overtimeTo !== '' && this.overtimeFrom !== this.overtimeTo);

	private held = ({ userId, date }: Target) => this.schedule.items.filter((item) => item.user_id === userId && item.date === date);
	private isOff = ({ userId, date }: Target): boolean => this.schedule.daysOff.some((item) => item.user_id === userId && item.date === date);

	open(userId: string, date: string): void {
		this.start({ userId, date }, [userId]);
		this.range = { from: date, to: date };
		this.branch = this.person?.outlet_id ?? '';
		this.reach = 'dates';
		this.mode = 'day';
	}

	/** Without a tapped day: the people first, then every day of the week unless a date is given. */
	arrange(userIds: string[] = [], date?: string): void {
		const branches = new Set((userIds.length > 0 ? this.schedule.pool.filter((person) => userIds.includes(person.id)) : this.schedule.pool).map((person) => person.outlet_id));
		const [only] = branches;
		const known = this.schedule.branch ?? (branches.size === 1 ? only : null) ?? '';
		this.start(null, known ? userIds : []);
		this.branch = known;
		this.reach = date ? 'dates' : 'weekly';
		if (date) this.range = { from: date, to: date };
		this.mode = this.people.size > 0 ? 'day' : 'people';
		this.arranging = true;
	}

	private start(target: Target | null, userIds: string[]): void {
		this.target = target;
		this.codeIds = [];
		this.off = false;
		this.range = null;
		this.asked = null;
		this.error = '';
		this.people.clear();
		userIds.forEach((id) => this.people.add(id));
		this.pickEveryDay();
		this.rules = undefined;
		void this.readRules();
	}

	/** Shifts and people belong to one branch, so another branch starts over. */
	changeBranch(): void {
		this.people.clear();
		this.codeIds = [];
	}

	togglePerson(id: string): void {
		if (!this.people.delete(id)) this.people.add(id);
	}

	toggleEveryone(people: PoolUser[]): void {
		const everyone = people.every((person) => this.people.has(person.id));
		for (const person of people) {
			if (everyone) this.people.delete(person.id);
			else this.people.add(person.id);
		}
	}

	private pickEveryDay(): void {
		scheduleText.weekdays.forEach((_, day) => this.weekdays.add(day));
	}

	setRange(range: DateRange): void {
		this.range = range;
		this.pickEveryDay();
	}

	/** Weekly from a tapped day starts with that day of the week. */
	setReach(reach: Reach): void {
		if (reach === this.reach) return;
		this.reach = reach;
		this.pickEveryDay();
		if (reach !== 'weekly' || !this.target) return;
		this.weekdays.clear();
		this.weekdays.add(weekdayOf(this.target.date));
	}

	toggleWeekday(day: number): void {
		if (!this.weekdays.delete(day)) this.weekdays.add(day);
	}

	async startTrade(): Promise<void> {
		const target = this.target;
		if (!target || this.saving) return;
		this.saving = true;
		this.error = '';
		try {
			await this.schedule.readEveryone(target.date);
		} catch (cause) {
			this.error = userMessage(cause, scheduleText.contextLoadFailed);
			return;
		} finally {
			this.saving = false;
		}
		this.mode = 'trade';
		this.tradeId = this.heldItems[0]?.id ?? '';
		this.partner = '';
		this.toDate = '';
		this.error = '';
	}

	/** One answer at a time: a person or a date. */
	pickPartner(): void {
		if (this.partner) this.toDate = '';
	}

	pickDate(): void {
		if (this.toDate) this.partner = '';
	}

	saveTrade = (): Promise<void> =>
		this.run(async (target) => {
			if (!target) return null;
			const [kind, id = ''] = this.partner.split(':');
			const other = this.partners.find((item) => item.value === this.partner)?.name ?? '';
			if (kind === 'swap') {
				await api.schedule.assignments.swap(this.tradeId, id);
				return format(scheduleText.tradeSwapped, { first: this.name, second: other });
			}
			if (kind === 'cover') {
				await api.schedule.assignments.handOver(this.tradeId, { user_id: id });
				return format(scheduleText.tradeCovered, { name: other, from: this.name, date: formatDate(target.date) });
			}
			await api.schedule.assignments.handOver(this.tradeId, { date: this.toDate });
			return format(scheduleText.tradeMoved, { name: this.name, date: formatDate(this.toDate) });
		});

	startOvertime(): void {
		this.mode = 'overtime';
		this.error = '';
		// Lembur biasanya menyambung jam pulang shift terakhir hari itu.
		this.overtimeFrom = (this.lastCode?.end_clock ?? '').slice(0, 5);
		this.overtimeTo = '';
		this.overtimeNote = '';
	}

	/** After a shift that runs past midnight, a start nearer to its end than to its start is already the next day. */
	private get overtimeStartsNextDay(): boolean {
		const [start, end, from] = [this.lastCode?.start_clock, this.lastCode?.end_clock, this.overtimeFrom].map((clock) => (clock ? clockMinutes(clock) : NaN)) as [number, number, number];
		return end <= start && from < start && Math.abs(from - end) < start - from;
	}

	/** An end before the start is on the next day. */
	saveOvertime = (): Promise<void> =>
		this.run(async (target) => {
			if (!target) return null;
			const firstDay = this.overtimeStartsNextDay ? shiftDays(target.date, 1) : target.date;
			const lastDay = this.overtimeTo < this.overtimeFrom ? shiftDays(firstDay, 1) : firstDay;
			await api.schedule.overtime.create({
				user_id: target.userId,
				started_at: fromWibInput(`${firstDay}T${this.overtimeFrom}`)!,
				ended_at: fromWibInput(`${lastDay}T${this.overtimeTo}`)!,
				note: this.overtimeNote
			});
			return format(scheduleText.overtimeSaved, { name: this.name, date: formatDate(target.date) });
		});

	async removeOvertime(id: string): Promise<void> {
		if (this.saving) return;
		this.saving = true;
		this.error = '';
		try {
			await api.schedule.overtime.remove(id);
			await this.schedule.load();
			toast.show(scheduleText.overtimeRemoved);
		} catch (cause) {
			this.error = userMessage(cause, scheduleText.saveFailed);
		} finally {
			this.saving = false;
		}
	}

	close(): void {
		this.target = null;
		this.arranging = false;
	}

	private async readRules(): Promise<void> {
		try {
			this.rules = new Map((await api.schedule.regular.list()).map((rule) => [rule.user_id, rule]));
		} catch (cause) {
			this.error = userMessage(cause, scheduleText.contextLoadFailed);
		}
	}

	toggle(code: ShiftCode): void {
		this.off = false;
		this.codeIds = this.codeIds.includes(code.id) ? this.codeIds.filter((id) => id !== code.id) : [...this.codeIds, code.id];
	}

	toggleOff(): void {
		this.off = !this.off;
		this.codeIds = [];
	}

	private get chosen(): string {
		return this.off ? scheduleText.dayOffLower : this.choices.filter((code) => this.codeIds.includes(code.id)).map((code) => code.code).join(' + ');
	}

	/** The label the day already has, else the person's own role: the tablet reads the work of the day from it. */
	private roleFor(target: Target): string | null {
		const held = this.held(target).find((item) => item.role_id)?.role_id;
		return held ?? assignableRoles(this.schedule.roles).find((role) => role.name === this.person?.role_name)?.id ?? null;
	}

	private async saveDate(target: Target): Promise<void> {
		if (this.off && this.isOff(target) && this.held(target).length === 0) return;
		if (!this.off) return this.write(target, this.codeIds, this.roleFor(target));
		const offCode = this.schedule.dayOffCodes.find((code) => code.outlet_id === this.person?.outlet_id)?.id ?? null;
		await this.write(target, [offCode], null);
		// Cabang tanpa kode libur mencatat liburnya terpisah setelah harinya kosong.
		if (!offCode) await api.schedule.daysOff.create({ user_id: target.userId, date: target.date });
	}

	/** Sets one day of one person; a missing code empties it. */
	private async write(target: Target, codeIds: (string | null)[], roleId: string | null): Promise<void> {
		const result = await api.schedule.ranges.save({
			user_id: target.userId,
			role_id: roleId,
			days: codeIds.map((id) => ({ date: target.date, shift_code_id: id })),
			mode: 'set',
			// Isi hari itu tertulis di lembarnya, jadi tidak ditanya lagi.
			replace_dates: [target.date]
		});
		const [kept] = result.kept;
		if (kept) throw new KeptDay(kept.kept_reason ?? scheduleText.saveFailed);
	}

	/** Whether the tapped day holds anything to empty. */
	readonly filled = $derived.by(() => !!this.target && (this.heldItems.length > 0 || this.isOff(this.target)));

	async empty(): Promise<void> {
		const target = this.target;
		if (!target || this.saving) return;
		await this.finish(async () => {
			await this.write(target, [null], null);
			return format(scheduleText.dayEmptied, { name: this.name, date: formatDate(target.date) });
		});
	}

	/** The dates that change; a weekly choice has none. */
	private get dates(): DateRange | null {
		return this.reach === 'weekly' ? null : this.range;
	}

	/** Weekly, the days that are not picked keep what each person already has; on dates the server leaves them alone. */
	private get plan(): RegularShiftPlan {
		const free = scheduleText.weekdays.map((): string[] => []);
		return {
			people: [...this.people].map((id) => {
				const days = this.reach === 'weekly' ? (this.rules?.get(id)?.days ?? free) : free;
				return { user_id: id, days: days.map((codes, index) => (this.weekdays.has(index % WEEK) ? [...this.codeIds] : codes)) };
			})
		};
	}

	private get when(): string {
		const days = this.weekdays.size === WEEK ? scheduleText.everyDay : format(scheduleText.everyOf, { days: scheduleText.weekdays.filter((_, day) => this.weekdays.has(day)).join(', ') });
		if (this.reach === 'weekly') return days;
		return this.picksDays ? `${formatRange(this.range!)}, ${days}` : formatRange(this.range!);
	}

	private get done(): string {
		const who = this.who.length === 1 ? this.who[0]! : format(scheduleText.groupSize, { count: this.who.length });
		return format(scheduleText.scheduleSet, { who, shift: this.chosen, when: this.when });
	}

	/** Saves at once; a weekly choice asks first when other days set by hand are in the way. */
	save = (): Promise<void> =>
		this.run(async (target) => {
			// Isi hari itu tertulis di lembarnya, jadi tidak ditanya lagi.
			const onlyTapped = this.reach === 'dates' && this.range?.from === target?.date && this.range?.to === target?.date;
			if (target && onlyTapped && this.people.size === 1 && this.people.has(target.userId)) {
				await this.saveDate(target);
				return this.done;
			}
			// Tanggal yang dipilih sendiri langsung diganti; hanya pilihan mingguan yang bisa menyentuh hari yang tidak terlihat.
			if (this.reach === 'dates') return this.apply(true);
			const own = (await api.schedule.regular.check(this.plan))
				.map((person) => ({ ...person, dates: person.dates.filter((date) => this.weekdays.has(weekdayOf(date))) }))
				.filter((person) => person.dates.length > 0);
			const others = own.some((person) => person.dates.some((date) => person.user_id !== target?.userId || date !== target.date));
			if (!others) return this.apply(true);
			this.asked = own;
			return null;
		});

	answer = (replaceOwn: boolean): Promise<void> => this.run(() => this.apply(replaceOwn));

	private async apply(replaceOwn: boolean): Promise<string> {
		const body = { ...this.plan, replace_own: replaceOwn, weekdays: [...this.weekdays] };
		const dates = this.dates;
		const result = dates ? await api.schedule.regular.applyDates({ ...body, start: dates.from, end: dates.to }) : await api.schedule.regular.apply(body);
		return result.kept_days > 0 ? `${this.done} ${format(scheduleText.arrangeKept, { count: result.kept_days })}` : this.done;
	}

	private get mayRun(): boolean {
		if (this.mode === 'trade') return this.tradeReady;
		return this.mode === 'overtime' ? this.overtimeReady : this.ready;
	}

	/** Without a sentence to show, the sheet stays open for an answer. */
	private async run(work: (target: Target | null) => Promise<string | null>): Promise<void> {
		if (this.saving || !this.mayRun) return;
		await this.finish(() => work(this.target));
	}

	private async finish(work: () => Promise<string | null>): Promise<void> {
		this.saving = true;
		this.error = '';
		try {
			const done = await work();
			if (done === null) return;
			await this.schedule.load();
			this.close();
			toast.show(done);
		} catch (cause) {
			this.error = cause instanceof KeptDay ? cause.message : userMessage(cause, scheduleText.saveFailed);
			this.asked = null;
			await this.schedule.load();
		} finally {
			this.saving = false;
		}
	}
}

/** The server left the day as it was; the message is the server's own reason for the user. */
class KeptDay extends Error {}
