import type { Schemas } from '../contract';

export type Assignment = Schemas['AssignmentOut'];
export type AssignmentCreate = Schemas['AssignmentCreateIn'];
export type DayOvertime = Schemas['DayOvertimeOut'];
export type DayOvertimeCreate = Schemas['DayOvertimeCreateIn'];
export type AssignmentHandOver = Schemas['AssignmentHandOverIn'];
export type AssignmentUpdate = Schemas['AssignmentUpdateIn'];
export type DayOff = Schemas['DayOffOut'];
export type DayOffCreate = Schemas['DayOffCreateIn'];
export type PoolUser = Schemas['PoolUserOut'];
export type ShiftCode = Schemas['ShiftCodeOut'];
export type RangeSave = Schemas['RangeSaveIn'];
export type RangeResult = Schemas['RangeResultOut'];
export type RegularShift = Schemas['RegularShiftOut'];
export type RegularShiftSave = Schemas['RegularShiftIn'];
export type RegularShiftDates = Schemas['RegularShiftDatesIn'];
export type RegularShiftPlan = Schemas['RegularShiftPlanIn'];
export type RegularShiftOwnDays = Schemas['RegularShiftOwnDaysOut'];
/** Approved leave as the schedule shows it. */
export type ScheduledLeave = Schemas['LeaveOut'];
export type RegularShiftResult = Schemas['RegularShiftResultOut'];
export type RegularShiftStop = Schemas['RegularShiftStopIn'];
export type RegularShiftStopped = Schemas['RegularShiftStopOut'];
