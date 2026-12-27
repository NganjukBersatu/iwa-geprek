import { endOfMonth, fromDate, getDayOfWeek, parseDate, startOfMonth, toCalendarDate } from '@internationalized/date';
import { ServerClock } from '$lib/time/server-clock';
import { WIB_ZONE } from './zone';

export type DateRange = { from: string; to: string };

export type DatePreset = { value: string; label: string };

/** How far a range may reach: 'past' stops at today, since what has not happened has no figures; 'future' also reaches ahead, for plans such as schedules. */
export type DateReach = 'past' | 'future';

/** The last day a range of this reach may pick; null when it is open ahead. */
export function lastPickable(reach: DateReach): string | null {
	return reach === 'past' ? todayIso() : null;
}

const WEEK_STARTS_MONDAY = 'en-GB';

export const DATE_PRESETS: DatePreset[] = [
	{ value: 'today', label: 'Hari ini' },
	{ value: 'yesterday', label: 'Kemarin' },
	{ value: 'last7', label: '7 hari terakhir' },
	{ value: 'lastweek', label: 'Minggu lalu' },
	{ value: 'month', label: 'Bulan ini' }
];

export const WEEK_PRESETS: DatePreset[] = [
	{ value: 'week', label: 'Minggu ini' },
	{ value: 'nextweek', label: 'Minggu depan' },
	{ value: 'month_full', label: 'Seluruh bulan ini' }
];

export const LAST_30_PRESET: DatePreset = { value: 'last30', label: '30 hari terakhir' };

export function todayIso(now = ServerClock.now()): string {
	return toCalendarDate(fromDate(now, WIB_ZONE)).toString();
}

export function shiftDays(iso: string, days: number): string {
	return parseDate(iso).add({ days }).toString();
}

/** The Monday of the week that holds the given day. */
export function mondayOf(iso: string): string {
	const day = parseDate(iso);
	return day.subtract({ days: getDayOfWeek(day, WEEK_STARTS_MONDAY) }).toString();
}

export function presetRange(preset: string, today = todayIso()): DateRange | null {
	switch (preset) {
		case 'today':
			return { from: today, to: today };
		case 'yesterday':
			return { from: shiftDays(today, -1), to: shiftDays(today, -1) };
		case 'last7':
			return { from: shiftDays(today, -6), to: today };
		case 'last30':
			return { from: shiftDays(today, -29), to: today };
		case 'lastweek': {
			const from = shiftDays(mondayOf(today), -7);
			return { from, to: shiftDays(from, 6) };
		}
		case 'month':
				return { from: startOfMonth(parseDate(today)).toString(), to: today };
		case 'week': {
			const from = mondayOf(today);
			return { from, to: shiftDays(from, 6) };
		}
		case 'nextweek': {
			const from = shiftDays(mondayOf(today), 7);
			return { from, to: shiftDays(from, 6) };
		}
		case 'month_full': {
			const month = parseDate(today);
				return { from: startOfMonth(month).toString(), to: endOfMonth(month).toString() };
		}
		default:
			return null;
	}
}

export function formatDate(iso: string): string {
	return new Intl.DateTimeFormat('id-ID', {
		day: 'numeric',
		month: 'short',
		year: 'numeric',
		timeZone: 'UTC'
	}).format(new Date(`${iso}T00:00:00Z`));
}

export function formatRange(range: DateRange): string {
	return range.from === range.to
		? formatDate(range.from)
		: `${formatDate(range.from)} sampai ${formatDate(range.to)}`;
}

export function formatDayMonth(iso: string): string {
	return new Intl.DateTimeFormat('id-ID', { day: 'numeric', month: 'short', timeZone: 'UTC' }).format(new Date(`${iso}T00:00:00Z`));
}

/** The short form for a card or a table cell: the year is written once when both days share it. */
export function formatShortRange(range: DateRange): string {
	if (range.from === range.to) return formatDate(range.from);
	const sameYear = range.from.slice(0, 4) === range.to.slice(0, 4);
	return `${sameYear ? formatDayMonth(range.from) : formatDate(range.from)} – ${formatDate(range.to)}`;
}

export function formatMonthYear(iso: string): string {
	return new Intl.DateTimeFormat('id-ID', { month: 'long', year: 'numeric', timeZone: 'UTC' }).format(new Date(`${iso}T00:00:00Z`));
}

/** The stretch of the same length right before or after; whole calendar months move by whole months. */
export function neighbourRange(range: DateRange, direction: 1 | -1): DateRange {
	const wholeMonths = range.from.endsWith('-01') && shiftDays(range.to, 1).endsWith('-01');
	if (!wholeMonths) {
		const step = datesIn(range).length * direction;
		return { from: shiftDays(range.from, step), to: shiftDays(range.to, step) };
	}
	const [year, month] = range.from.split('-').map(Number) as [number, number];
	const [endYear, endMonth] = range.to.split('-').map(Number) as [number, number];
	const months = (endYear - year) * 12 + endMonth - month + 1;
	const firstOf = (offset: number): string => new Date(Date.UTC(year, month - 1 + offset, 1)).toISOString().slice(0, 10);
	return { from: firstOf(months * direction), to: shiftDays(firstOf(months * direction + months), -1) };
}

/** Every day of the range in order. */
export function datesIn(range: DateRange): string[] {
	const days: string[] = [];
	for (let day = range.from; day <= range.to; day = shiftDays(day, 1)) days.push(day);
	return days;
}

/** The day number in a list of dates; the month is named where it starts when the list spans several. */
export function dayInList(iso: string, dates: string[]): string {
	const severalMonths = dates[0]?.slice(0, 7) !== dates.at(-1)?.slice(0, 7);
	return severalMonths && (iso === dates[0] || iso.endsWith('-01')) ? formatDayMonth(iso) : String(Number(iso.slice(8)));
}

/** Joins neighbouring days that read the same, so a long list stays as short as what it says. */
export function dateRuns(dates: string[], keyOf: (date: string) => string): string[][] {
	const runs: string[][] = [];
	let lastKey = '';
	for (const date of dates) {
		const key = keyOf(date);
		const run = runs.at(-1);
		if (run && key === lastKey && shiftDays(run.at(-1)!, 1) === date) run.push(date);
		else runs.push([date]);
		lastKey = key;
	}
	return runs;
}

export function formatWeekdayDate(iso: string): string {
	return `${weekdayName(iso)}, ${formatDate(iso)}`;
}

export function weekdayName(iso: string): string {
	return new Intl.DateTimeFormat('id-ID', { weekday: 'long', timeZone: 'UTC' }).format(new Date(`${iso}T00:00:00Z`));
}

export function dayLabel(iso: string): { weekday: string; day: number; sunday: boolean } {
	const date = new Date(`${iso}T00:00:00Z`);
	return {
		weekday: new Intl.DateTimeFormat('id-ID', { weekday: 'short', timeZone: 'UTC' }).format(date),
		day: date.getUTCDate(),
		sunday: date.getUTCDay() === 0
	};
}
