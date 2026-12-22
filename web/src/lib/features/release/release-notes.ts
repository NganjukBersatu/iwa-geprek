import type { ReleaseNote } from './release';
import { adminReleaseText } from '$lib/text/admin-release';

// Milik klien dan diganti setiap rilis web admin; ikon memakai nama kelas Tabler tanpa awalan ti-.
export const RELEASE_NOTES: readonly ReleaseNote[] = [
	{ icon: 'calendar-plus', text: adminReleaseText.scheduleBox },
	{ icon: 'layout-grid', text: adminReleaseText.scheduleViews },
	{ icon: 'arrows-exchange', text: adminReleaseText.scheduleBoard },
	{ icon: 'palette', text: adminReleaseText.scheduleColors },
	{ icon: 'user-exclamation', text: adminReleaseText.autoAlfa },
	{ icon: 'clock', text: adminReleaseText.overtimeRule }
];

// Perbaikan di rilis ini; daftar kosong berarti bagiannya tidak tampil.
export const RELEASE_FIXES: readonly ReleaseNote[] = [
	{ icon: 'lock', text: adminReleaseText.crossBranch },
	{ icon: 'device-mobile', text: adminReleaseText.mobilePolish }
];

// Fitur yang dihapus di rilis ini; daftar kosong berarti bagiannya tidak tampil.
export const RELEASE_REMOVALS: readonly ReleaseNote[] = [
	{ icon: 'calendar-off', text: adminReleaseText.scheduleFormRemoved }
];
