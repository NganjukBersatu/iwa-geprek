import type { PAGES } from '$lib/nav/pages';

/** `target` adalah awal tulisan tombol yang disorot; tanpa itu yang disorot judul halaman. */
/** `selector` menyorot elemen bertanda (tombol di dalamnya bila hanya satu), dan `advance` memajukan tur saat tombol itu ditekan. */
/** `form` membuka halaman isian milik halaman itu, bukan daftarnya. */
export type GuideItem = { page: keyof typeof PAGES; title: string; body: string; target?: string; form?: 'receipt'; selector?: string; advance?: boolean };
export type GuideStage = { title: string; description: string; items: GuideItem[] };

/** Dipakai tombol Panduan di halaman Stok Opname dan halaman Panduan. */
export const opnameStage: GuideStage = {
	title: 'Stok opname',
	description: 'Dari membuka sampai menutup periode, ditunjukkan langsung di tombolnya.',
	items: [
		{ page: 'ingredientCounts', selector: '[data-tour="opname-1"]', advance: true, title: 'Buka opname', body: 'Tekan Mulai opname. Cakupannya sejak penutupan terakhir sampai hari ini. Bila sudah terbuka, tekan Berikutnya.' },
		{ page: 'ingredientCounts', selector: '[data-tour="opname-2"]', advance: true, title: 'Isi stok awal', body: 'Masukkan jumlah bahan di awal periode. Bila sudah tercentang, tekan Berikutnya.' },
		{ page: 'ingredientCounts', selector: '[data-tour="opname-3"]', title: 'Tutup sesi kasir', body: 'Semua sesi kasir harus sudah ditutup di perangkat kasir. Bila sudah tercentang, tekan Berikutnya.' },
		{ page: 'ingredientCounts', selector: '[data-counted]', title: 'Isi jumlah fisik', body: 'Ketik hasil hitungan di kolom ini untuk setiap bahan yang dihitung, lalu tekan Berikutnya.' },
		{ page: 'ingredientCounts', target: 'Tutup periode', advance: true, title: 'Tutup periode', body: 'Tekan setelah penjualan hari ini selesai, lalu periksa konfirmasinya. Semua bahan kembali 0.' }
	]
};

const stages: GuideStage[] = [
	{
		title: 'Siapkan outlet',
		description: 'Atur sebelum kasir dipakai pertama kali.',
		items: [
			{ page: 'branches', target: 'Tambah cabang', title: 'Daftarkan cabang', body: 'Tekan Tambah cabang untuk setiap outlet. Lewati bila cabang sudah ada.' },
			{ page: 'paymentMethods', target: 'Tambah metode', title: 'Atur metode pembayaran', body: 'Daftarkan tunai, QRIS, transfer, atau dompet digital yang diterima. Metode disimpan per cabang, dan kasir hanya bisa memilih yang ada di sini.' },
			{ page: 'branches', title: 'Struk, perangkat, dan printer', body: 'Buka satu cabang, lalu isi tab struk, perangkat, serta stasiun dan printer.' }
		]
	},
	{
		title: 'Tim',
		description: 'Siapa yang bekerja, boleh membuka apa, dan kapan.',
		items: [
			{ page: 'roles', target: 'Tambah peran', title: 'Buat peran', body: 'Tentukan izin tiap peran lebih dulu, misalnya kasir dan koki.' },
			{ page: 'user', target: 'Tambah karyawan', title: 'Tambah karyawan', body: 'Buat akun setiap karyawan, lalu pilih peran dan cabangnya.' },
			{ page: 'shiftCodes', target: 'Tambah kode', title: 'Buat kode shift', body: 'Isi jam masuk dan jam pulang tiap shift. Kode shift disimpan per cabang.' },
			{ page: 'schedule', target: 'Isi banyak', title: 'Susun jadwal', body: 'Peran di tablet mengikuti jadwal, jadi isi jadwal sebelum hari kerja.' }
		]
	},
	{
		title: 'Menu',
		description: 'Yang dijual dan dipilih di kasir.',
		items: [
			{ page: 'menuCategories', target: 'Tambah kategori', title: 'Buat kategori menu', body: 'Kategori mengelompokkan menu di layar kasir.' },
			{ page: 'options', target: 'Tambah kelompok', title: 'Varian dan ekstra', body: 'Buat pilihan seperti level pedas atau tambahan keju.' },
			{ page: 'menu', target: 'Tambah menu', title: 'Tambah menu', body: 'Isi nama, harga, kategori, dan foto.' },
			{ page: 'promotions', target: 'Tambah promo', title: 'Promo', body: 'Buat potongan harga bila ada. Lewati bila tidak ada promo.' }
		]
	},
	{
		title: 'Stok dan resep',
		description: 'Supaya stok berkurang sendiri saat menu terjual.',
		items: [
			{ page: 'ingredients', target: 'Tambah bahan', title: 'Daftarkan bahan', body: 'Isi satuan dan harga tiap bahan. Harga ini dipakai menghitung HPP.' },
			{ page: 'recipes', title: 'Isi resep', body: 'Buka tiap menu, lalu isi bahan dan takarannya.' },
			{ page: 'ingredientCounts', target: 'Isi stok awal', title: 'Isi stok awal', body: 'Hitung bahan yang ada di dapur, lalu masukkan sebagai stok awal periode.' },
			{ page: 'ingredientReceipts', target: 'Catat barang masuk', title: 'Catat barang masuk', body: 'Catat setiap bahan datang beserta harga, supplier, dan tanggal belinya.' },
			{ page: 'ingredientReceipts', form: 'receipt', target: 'Tambah supplier', title: 'Beberapa supplier sekaligus', body: 'Bila satu bahan dibeli dari beberapa supplier dengan harga berbeda, tekan Tambah supplier. Harga rata-ratanya dihitung otomatis.' }
		]
	},
	opnameStage,
	{
		title: 'Operasional harian',
		description: 'Diperiksa setiap hari setelah toko berjalan.',
		items: [
			{ page: 'sessionHistory', title: 'Periksa sesi kasir', body: 'Buka satu sesi untuk melihat pesanan, selisih uang laci, dan cek non-tunai per metode. Angka yang keliru dibetulkan lewat Koreksi sesi.' },
			{ page: 'indirectUsage', target: 'Catat pemakaian', title: 'Pemakaian bahan tidak langsung', body: 'Setiap hari, catat sisa kemarin, yang dibuka hari ini, dan sisa hari ini. Jumlah terpakai dihitung otomatis.' },
			{ page: 'expenses', target: 'Catat pengeluaran', title: 'Catat pengeluaran', body: 'Uang belanja dan biaya lain dicatat di sini, terpisah dari barang masuk.' },
			{ page: 'tasks', target: 'Tambah tugas', title: 'Beri tugas', body: 'Buat tugas outlet atau tugas karyawan, lalu pantau hasilnya.' }
		]
	},
	{
		title: 'Pantau hasil',
		description: 'Angka dan masalah yang perlu ditindaklanjuti.',
		items: [
			{ page: 'dashboard', target: 'Filter', title: 'Baca Dashboard', body: 'Tekan Filter untuk memilih cabang dan rentang tanggal.' },
			{ page: 'financeOverview', target: 'Catat setoran', title: 'Catat setoran', body: 'Catat uang kas yang disetorkan.' },
			{ page: 'issues', title: 'Laporan Masalah', body: 'Daftar hal yang janggal atau belum lengkap. Periksa secara rutin.' }
		]
	}
];

export const guideText = {
	title: 'Panduan',
	description: 'Lihat yang baru di versi ini, atau pilih satu bagian panduan lalu ikuti sorotannya.',
	tabsLabel: 'Isi halaman panduan',
	tabNew: 'Yang baru',
	newVersion: 'Versi {version}',
	startStage: 'Mulai bagian ini',
	show: 'Tunjukkan caranya',
	open: 'Buka',
	counter: '{stage} · langkah {current} dari {total}',
	next: 'Berikutnya',
	previous: 'Sebelumnya',
	close: 'Tutup',
	finish: 'Selesai',
	stages
} as const;
