// Dibuat oleh scripts/generate-release.mjs dari app Android dan web karyawan. Jangan diubah tangan.

import type { ReleaseNote } from '$lib/features/download/release';

export const APK_VERSION = "1.0.2";

export const IOS_VERSION = "1.0.0";

export const APK_NOTES: ReleaseNote[] = [
	{ icon: "check", text: "Hitung lembaran uang saat tutup sesi, total terisi otomatis" },
	{ icon: "check", text: "Bahan tidak langsung dicatat harian: sisa kemarin, yang dibuka, dan sisa hari ini" },
	{ icon: "check", text: "Penerimaan non-tunai bisa dicek per metode saat tutup sesi" },
	{ icon: "check", text: "Panduan di layar untuk bahan harian dan tutup sesi" },
	{ icon: "check", text: "Logo struk disimpan ke printer lewat tombol tersendiri, terpisah dari Cetak uji" },
];

export const APK_FIXES: ReleaseNote[] = [
	{ icon: "check", text: "Satu printer yang dipakai beberapa slot tersambung lebih cepat" },
	{ icon: "check", text: "Printer yang sudah terpasang di slot lain bisa dipilih lagi" },
];

export const APK_REMOVALS: ReleaseNote[] = [
	{ icon: "trash", text: "Menu Stok Barang Jual-Ulang dihapus; menu yang dibeli jadi memakai harga pokok tetap" },
];

export const IOS_NOTES: ReleaseNote[] = [
	{ icon: "user-check", text: "Absen masuk dan pulang dengan foto dan lokasi langsung dari ponsel" },
	{ icon: "calendar", text: "Jadwal kerja pribadi dapat dilihat kapan saja" },
	{ icon: "checklist", text: "Tugas harian dan tugas rutin dikerjakan dan dikirim lengkap dengan foto" },
	{ icon: "book", text: "Panduan kerja dapat dibaca langsung dari ponsel" },
];
