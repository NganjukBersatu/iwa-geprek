// Dibuat oleh scripts/generate-release.mjs dari app Android dan web karyawan. Jangan diubah tangan.

import type { ReleaseNote } from '$lib/features/download/release';

export const APK_VERSION = "1.0.3";

export const IOS_VERSION = "1.0.0";

export const APK_NOTES: ReleaseNote[] = [
	{ icon: "check", text: "Penjualan online dicatat di menu Penjualan Online; uangnya tidak masuk laci kas" },
	{ icon: "check", text: "Diskon manual dengan pilihan tujuan dan catatan" },
	{ icon: "check", text: "Pilihan Jaga sambungan printer di layar Printer, mati secara bawaan" },
];

export const APK_FIXES: ReleaseNote[] = [
	{ icon: "check", text: "Printer dilepas sesudah mencetak, sehingga aplikasi lain bisa memakainya" },
	{ icon: "check", text: "Printer tetap bisa dipakai sesudah aplikasi lain mencetak, lewat sambungan Bluetooth Classic otomatis" },
	{ icon: "check", text: "Pembulatan diskon persen di kasir sama dengan di server" },
];

export const APK_REMOVALS: ReleaseNote[] = [
];

export const IOS_NOTES: ReleaseNote[] = [
	{ icon: "user-check", text: "Absen masuk dan pulang dengan foto dan lokasi langsung dari ponsel" },
	{ icon: "calendar", text: "Jadwal kerja pribadi dapat dilihat kapan saja" },
	{ icon: "checklist", text: "Tugas harian dan tugas rutin dikerjakan dan dikirim lengkap dengan foto" },
	{ icon: "book", text: "Panduan kerja dapat dibaca langsung dari ponsel" },
];
