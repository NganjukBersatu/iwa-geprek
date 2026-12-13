import type { ReleaseNote } from './release';
import { adminReleaseText } from '$lib/text/admin-release';

// Milik klien dan diganti setiap rilis web admin; ikon memakai nama kelas Tabler tanpa awalan ti-.
export const RELEASE_NOTES: readonly ReleaseNote[] = [
	{ icon: 'cash', text: adminReleaseText.cashCount },
	{ icon: 'credit-card', text: adminReleaseText.nonCash },
	{ icon: 'truck-delivery', text: adminReleaseText.suppliers },
	{ icon: 'tools-kitchen-2', text: adminReleaseText.indirect },
	{ icon: 'help-circle', text: adminReleaseText.guide }
];

// Perbaikan di rilis ini; daftar kosong berarti bagiannya tidak tampil.
export const RELEASE_FIXES: readonly ReleaseNote[] = [];

// Fitur yang dihapus di rilis ini; daftar kosong berarti bagiannya tidak tampil.
export const RELEASE_REMOVALS: readonly ReleaseNote[] = [{ icon: 'trash', text: adminReleaseText.resaleRemoved }];
