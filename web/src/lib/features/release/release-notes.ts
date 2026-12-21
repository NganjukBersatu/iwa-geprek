import type { ReleaseNote } from './release';
import { adminReleaseText } from '$lib/text/admin-release';

// Milik klien dan diganti setiap rilis web admin; ikon memakai nama kelas Tabler tanpa awalan ti-.
export const RELEASE_NOTES: readonly ReleaseNote[] = [
	{ icon: 'clipboard-check', text: adminReleaseText.opname },
	{ icon: 'scale', text: adminReleaseText.openingStock },
	{ icon: 'receipt', text: adminReleaseText.receiptHistory },
	{ icon: 'history', text: adminReleaseText.changeTrail },
	{ icon: 'flame', text: adminReleaseText.indirect },
	{ icon: 'help-circle', text: adminReleaseText.guide }
];

// Perbaikan di rilis ini; daftar kosong berarti bagiannya tidak tampil.
export const RELEASE_FIXES: readonly ReleaseNote[] = [
	{ icon: 'report-analytics', text: adminReleaseText.stockReport },
	{ icon: 'alert-triangle', text: adminReleaseText.reportFix }
];

// Fitur yang dihapus di rilis ini; daftar kosong berarti bagiannya tidak tampil.
export const RELEASE_REMOVALS: readonly ReleaseNote[] = [
	{ icon: 'calendar-off', text: adminReleaseText.periodRemoved },
	{ icon: 'trash', text: adminReleaseText.dailyUseRemoved }
];
