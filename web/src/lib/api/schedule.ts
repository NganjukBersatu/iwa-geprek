import { bulkApi } from './bulk';
import { del, inBranch, patch, post, put, request, toQuery, type SortParam } from './http';
import type { Assignment, AssignmentCreate, AssignmentHandOver, AssignmentUpdate, DayOff, DayOffCreate, DayOvertime, DayOvertimeCreate, PoolUser, RangeResult, RangeSave, RegularShift, RegularShiftDates, RegularShiftOwnDays, RegularShiftPlan, RegularShiftResult, RegularShiftSave, RegularShiftStop, RegularShiftStopped, ScheduledLeave, ShiftCode } from './types';

const ASSIGNMENTS = '/web/management/schedule/assignments';
const DAYS_OFF = '/web/management/schedule/days-off';
const LEAVES = '/web/management/schedule/leaves';
const OVERTIME = '/web/management/schedule/overtime';
const REGULAR = '/web/management/schedule/regular-shifts';
const RANGES = '/web/management/schedule/ranges';

export type RangeParams = { start?: string; end?: string; user_id?: string; outlet_id?: string };

export const scheduleApi = {
	assignments: {
		list: (params: RangeParams & SortParam): Promise<Assignment[]> => request(`${ASSIGNMENTS}?${toQuery(params)}`),
		get: (id: string): Promise<Assignment> => request(`${ASSIGNMENTS}/${id}`),
		create: (outletId: string, body: AssignmentCreate): Promise<Assignment> => post(inBranch(ASSIGNMENTS, outletId), body),
		update: (id: string, body: AssignmentUpdate): Promise<Assignment> => patch(`${ASSIGNMENTS}/${id}`, body),
		remove: (id: string): Promise<void> => del(`${ASSIGNMENTS}/${id}`),
		/** To another person or date; a day off found there comes back in exchange. */
		handOver: (id: string, body: AssignmentHandOver): Promise<Assignment> => post(`${ASSIGNMENTS}/${id}/hand-over`, body),
		swap: (firstId: string, secondId: string): Promise<{ first: Assignment; second: Assignment }> => post(`${ASSIGNMENTS}/swap`, { first_id: firstId, second_id: secondId }),
		bulk: bulkApi<AssignmentCreate, AssignmentUpdate>(ASSIGNMENTS)
	},
	daysOff: {
		list: (params: RangeParams): Promise<DayOff[]> => request(`${DAYS_OFF}?${toQuery(params)}`),
		create: (body: DayOffCreate): Promise<DayOff> => post(DAYS_OFF, body),
		remove: (id: string): Promise<void> => del(`${DAYS_OFF}/${id}`)
	},
	overtime: {
		list: (params: Omit<RangeParams, 'user_id'>): Promise<DayOvertime[]> => request(`${OVERTIME}?${toQuery(params)}`),
		create: (body: DayOvertimeCreate): Promise<DayOvertime> => post(OVERTIME, body),
		remove: (id: string): Promise<void> => del(`${OVERTIME}/${id}`)
	},
	/** Approved leave only; deciding on it is in leaveRequestsApi. */
	leaves: (params: Omit<RangeParams, 'user_id'>): Promise<ScheduledLeave[]> => request(`${LEAVES}?${toQuery(params)}`),
	ranges: {
		save: (body: RangeSave): Promise<RangeResult> => post(RANGES, body)
	},
	/** Shifts that hold until changed, given to a group of people at once. */
	regular: {
		list: (): Promise<RegularShift[]> => request(REGULAR),
		/** The days set by hand that the plan would leave as they are; nothing is saved. */
		check: (body: RegularShiftPlan): Promise<RegularShiftOwnDays[]> => post(`${REGULAR}/check`, body),
		apply: (body: RegularShiftSave): Promise<RegularShiftResult> => put(REGULAR, body),
		/** The same plan for these dates only; the regular shift itself stays. */
		applyDates: (body: RegularShiftDates): Promise<RegularShiftResult> => post(`${REGULAR}/dates`, body),
		stop: (body: RegularShiftStop): Promise<RegularShiftStopped> => post(`${REGULAR}/stop`, body)
	},
	pool: (params: Pick<RangeParams, 'outlet_id'> = {}): Promise<PoolUser[]> => request(`/web/management/schedule/users?${toQuery(params)}`),
	codes: (): Promise<ShiftCode[]> => request('/web/management/shift-codes')
};
