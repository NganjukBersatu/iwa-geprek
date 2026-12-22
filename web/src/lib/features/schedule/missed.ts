import type { Assignment, AttendanceRecord, ScheduledLeave } from '$lib/api/types';
import { todayIso } from '$lib/date/range';
import { ServerClock } from '$lib/time/server-clock';

/** The same rule as the attendance report: a shift of an earlier day that has ended, with no record and no approved leave, counts as Alfa. */
export function isMissed(item: Assignment, record: AttendanceRecord | undefined, leave: ScheduledLeave | undefined): boolean {
	if (record || leave || item.date >= todayIso()) return false;
	return item.ends_at === null || Date.parse(item.ends_at) <= ServerClock.now().getTime();
}
