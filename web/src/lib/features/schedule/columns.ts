import type { Assignment, DayOff, ShiftCode } from '$lib/api/types';
import type { Column } from '$lib/components/table/types';
import { dayLabel, formatDayMonth } from '$lib/date/range';
import { EMPTY_VALUE } from '$lib/format/currency';
import { termText } from '$lib/text/terms';
import { scheduleText } from '$lib/text/schedule';

/** One line of the list: a shift, a day off, or a day that still holds nothing. */
export type DayRow = { id: string; userId: string; name: string; date: string; item?: Assignment; off?: DayOff };

/** Attendance is matched on screen from another list, so it is not sorted. */
export function assignmentColumns(codeOf: (id: string | null | undefined) => ShiftCode | undefined): Column<DayRow>[] {
	return [
		{ key: 'karyawan', label: termText.employee, align: 'left', value: (row) => row.name, sort: 'user' },
		{ key: 'tanggal', label: termText.date, align: 'left', value: (row) => `${dayLabel(row.date).weekday} ${formatDayMonth(row.date)}`, sort: 'date' },
		{ key: 'kode', label: termText.code, align: 'left', value: (row) => (row.off ? termText.dayOff : row.item ? (codeOf(row.item.shift_code_id)?.code ?? EMPTY_VALUE) : scheduleText.notSet), sort: 'code' },
		{ key: 'peran', label: scheduleText.dayRole, align: 'left', value: (row) => row.item?.role_name ?? EMPTY_VALUE, sort: 'role' },
		{ key: 'catatan', label: termText.note, align: 'left', value: (row) => row.item?.note ?? '', sort: 'note' },
		{ key: 'kehadiran', label: scheduleText.attendance, align: 'left', value: () => '' }
	];
}
