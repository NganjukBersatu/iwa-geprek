import type { Schemas } from '../contract';

export type AttendanceRecord = Schemas['AttendanceOut'];
export type AttendancePage = Schemas['AttendancePageOut'];
export type AttendanceProof = Schemas['ProofOut'];
export type AttendanceMark = Schemas['MarkIn'];
export type AttendanceEdit = Schemas['EditIn'];
export type AttendanceRemovalRange = Schemas['RemovalRangeIn'];
export type AttendanceRemovalPerson = Schemas['RemovalPersonOut'];
export type AttendanceRemovalCounts = Schemas['RemovalCountsOut'];
export type AttendanceRemoval = Schemas['RemovalIn'];
