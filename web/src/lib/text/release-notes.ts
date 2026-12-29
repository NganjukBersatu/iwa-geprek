// Dibuat oleh scripts/generate-release.mjs dari app Android dan web karyawan. Jangan diubah tangan.

import type { ReleaseNote } from '$lib/features/download/release';

export const APK_VERSION = "1.0.4";

export const IOS_VERSION = "1.0.0";

export const APK_NOTES: ReleaseNote[] = [
	{ icon: "check", text: "Riwayat sesi menampilkan penjualan online terpisah dari non-tunai" },
];

export const APK_FIXES: ReleaseNote[] = [
	{ icon: "check", text: "Printer tetap bisa dipakai sesudah aplikasi lain mencetak, lewat sambungan Bluetooth Classic otomatis" },
];

export const APK_REMOVALS: ReleaseNote[] = [
];

export const IOS_NOTES: ReleaseNote[] = [
	{ icon: "user-check", text: "Absen masuk dan pulang dengan foto dan lokasi langsung dari ponsel" },
	{ icon: "calendar", text: "Jadwal kerja pribadi dapat dilihat kapan saja" },
	{ icon: "checklist", text: "Tugas harian dan tugas rutin dikerjakan dan dikirim lengkap dengan foto" },
	{ icon: "book", text: "Panduan kerja dapat dibaca langsung dari ponsel" },
];
