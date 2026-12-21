import type { PAGES } from '$lib/nav/pages';

/** `target` adalah awal tulisan tombol yang disorot; tanpa itu yang disorot judul halaman. */
/** `field` adalah awal tulisan label isian yang disorot beserta isiannya. */
/** `selector` menyorot elemen bertanda (tombol di dalamnya bila hanya satu), dan `advance` memajukan tur saat tombol itu ditekan. */
/** `form` membuka halaman isian milik halaman itu, bukan daftarnya. */
export type GuideForm = 'ingredient' | 'indirectIngredient' | 'receipt' | 'damaged' | 'rnd';
export type GuideItem = { page: keyof typeof PAGES; title: string; body: string; target?: string; field?: string; form?: GuideForm; selector?: string; advance?: boolean };
export type GuideStage = { title: string; description: string; items: GuideItem[] };

const ingredientsStage: GuideStage = {
	title: 'Daftar bahan',
	description: 'Daftarkan bahan baku yang berkurang lewat resep saat menu terjual.',
	items: [
		{ page: 'ingredients', target: 'Tambah bahan', advance: true, title: 'Tambah bahan', body: 'Tekan Tambah bahan untuk mendaftarkan bahan baru.' },
		{ page: 'ingredients', form: 'ingredient', field: 'Nama bahan', title: 'Nama bahan', body: 'Tulis nama bahan seperti yang dikenal di dapur, misalnya Ayam fillet.' },
		{ page: 'ingredients', form: 'ingredient', field: 'Satuan', title: 'Satuan stok', body: 'Pilih satuan terkecil yang dipakai resep, misalnya gram. Semua stok bahan ini dicatat dalam satuan ini.' },
		{ page: 'ingredients', form: 'ingredient', field: 'Harga kemasan', title: 'Harga kemasan', body: 'Isi harga satu kemasan dan isinya. Harga per satuan dihitung otomatis dan dipakai untuk HPP.' },
		{ page: 'ingredients', form: 'ingredient', field: 'Stok awal', title: 'Stok awal', body: 'Isi stok yang ada sekarang bila ada. Satuan isian boleh berbeda, misalnya kg untuk bahan bersatuan gram, dan sistem mengubahnya otomatis.' },
		{ page: 'ingredients', form: 'ingredient', field: 'Toleransi minus', title: 'Toleransi minus', body: 'Susut wajar saat stok opname, dalam persen. Kekurangan di atas angka ini ditandai perlu diganti.' },
		{ page: 'ingredients', form: 'ingredient', field: 'Batas minimum', title: 'Batas minimum', body: 'Stok di bawah angka ini ditandai menipis di Laporan Masalah.' },
		{ page: 'ingredients', form: 'ingredient', target: 'Simpan', title: 'Simpan bahan', body: 'Tekan Simpan. Bahan langsung bisa dipakai di resep dan di barang masuk.' },
		{ page: 'ingredients', title: 'Ubah dan samakan stok', body: 'Buka satu bahan, lalu tekan Ubah. Isi Jumlah fisik beserta alasannya untuk menyamakan stok; perubahannya tercatat di Riwayat stok.' }
	]
};

const indirectStage: GuideStage = {
	title: 'Bahan tidak langsung',
	description: 'Bahan yang tidak lewat resep, seperti minyak goreng, gas, atau galon.',
	items: [
		{ page: 'indirectIngredients', title: 'Cara kerjanya', body: 'Stok bertambah lewat Barang Masuk. Pemakaiannya tidak diisi harian, melainkan terlihat saat stok opname sebagai Terpakai.' },
		{ page: 'indirectIngredients', target: 'Tambah bahan', advance: true, title: 'Tambah bahan tidak langsung', body: 'Tekan Tambah bahan di halaman ini, sehingga bahan langsung ditandai tidak langsung.' },
		{ page: 'indirectIngredients', form: 'indirectIngredient', field: 'Batas lonjakan pemakaian', title: 'Batas lonjakan pemakaian', body: 'Isi persen kenaikan pemakaian per hari yang masih wajar. Opname yang melewatinya ditandai Terpakai (tidak wajar) dan masuk Laporan Masalah. Kosongkan bila tidak diperiksa.' },
		{ page: 'indirectIngredients', form: 'indirectIngredient', field: 'Bahan tidak langsung', title: 'Tanda bahan tidak langsung', body: 'Tanda ini sudah tercentang. Hilangkan centangnya bila bahan ternyata dipakai di resep.' },
		{ page: 'indirectIngredients', form: 'indirectIngredient', target: 'Simpan', title: 'Simpan bahan', body: 'Tekan Simpan, lalu catat setiap pembeliannya lewat Barang Masuk.' }
	]
};

const receiptsStage: GuideStage = {
	title: 'Barang masuk',
	description: 'Catat setiap bahan datang supaya stok dan harga rata-ratanya benar.',
	items: [
		{ page: 'ingredientReceipts', target: 'Catat barang masuk', advance: true, title: 'Catat barang masuk', body: 'Tekan tombol ini, lalu pilih Satu per satu untuk satu bahan atau Isi banyak untuk banyak bahan sekaligus.' },
		{ page: 'ingredientReceipts', form: 'receipt', target: 'Pilih bahan', title: 'Pilih bahan', body: 'Pilih bahan yang datang.' },
		{ page: 'ingredientReceipts', form: 'receipt', field: 'Supplier', title: 'Supplier dan tanggal beli', body: 'Isi nama supplier dan tanggal pembeliannya.' },
		{ page: 'ingredientReceipts', form: 'receipt', field: 'Stok', title: 'Stok', body: 'Isi jumlah bahan yang datang dalam satuan bahan.' },
		{ page: 'ingredientReceipts', form: 'receipt', field: 'Harga per satuan', title: 'Harga per satuan', body: 'Isi harga per satuan. Harga bahan dirata-rata otomatis dengan stok yang sudah ada.' },
		{ page: 'ingredientReceipts', form: 'receipt', target: 'Tambah supplier', title: 'Beberapa supplier sekaligus', body: 'Bila satu bahan dibeli dari beberapa supplier dengan harga berbeda, tekan Tambah supplier.' },
		{ page: 'ingredientReceipts', form: 'receipt', target: 'Simpan', title: 'Simpan barang masuk', body: 'Tekan Simpan. Stok bahan langsung bertambah.' },
		{ page: 'ingredientReceipts', title: 'Riwayat harga dan perubahan', body: 'Buka satu catatan untuk melihat perhitungan harganya, riwayat harga bahan itu, dan setiap perubahan beserta siapa yang mengubahnya.' }
	]
};

const lossesStage: GuideStage = {
	title: 'Rusak dan RnD',
	description: 'Bahan yang keluar bukan karena terjual.',
	items: [
		{ page: 'ingredientWaste', target: 'Catat', advance: true, title: 'Catat bahan keluar', body: 'Tekan Catat, lalu pilih Bahan rusak, Bahan RnD, atau Isi banyak untuk banyak bahan sekaligus.' },
		{ page: 'ingredientWaste', form: 'damaged', target: 'Pilih bahan', title: 'Pilih bahan', body: 'Pilih bahan yang rusak.' },
		{ page: 'ingredientWaste', form: 'damaged', field: 'Jumlah', title: 'Jumlah', body: 'Isi jumlah yang dibuang dalam satuan bahan.' },
		{ page: 'ingredientWaste', form: 'damaged', field: 'Sebab', title: 'Sebab', body: 'Pilih sebabnya. Pilih Lainnya bila tidak ada yang cocok, lalu jelaskan di Catatan.' },
		{ page: 'ingredientWaste', form: 'damaged', target: 'Simpan', title: 'Simpan', body: 'Tekan Simpan. Stok bahan langsung berkurang.' },
		{ page: 'ingredientWaste', form: 'rnd', field: 'Menu yang dicoba', title: 'Mencatat RnD', body: 'Pilih Bahan RnD di menu Catat untuk bahan uji coba resep. Isiannya sama, tanpa sebab, dan tulis menu yang dicoba di sini.' }
	]
};

/** Dipakai halaman Panduan; opname tidak terikat periode, jadi bisa disimpan kapan saja. */
export const opnameStage: GuideStage = {
	title: 'Stok opname',
	description: 'Hitung stok fisik dan samakan stok sistem, kapan saja.',
	items: [
		{ page: 'ingredientCounts', title: 'Lembar opname', body: 'Setiap bahan menampilkan stok sejak opname terakhir, pemakaian, rusak, RnD, dan Stok Akhir menurut sistem.' },
		{ page: 'ingredientCounts', target: 'Ubah', advance: true, title: 'Mulai menghitung', body: 'Tekan Ubah untuk membuka kolom Jumlah fisik.' },
		{ page: 'ingredientCounts', selector: '[data-counted]', title: 'Isi jumlah fisik', body: 'Ketik hasil hitungan setiap bahan yang dihitung. Bahan yang dikosongkan tidak ikut opname dan stoknya tidak berubah.' },
		{ page: 'ingredientCounts', target: 'Selesai mengubah', advance: true, title: 'Periksa selisih', body: 'Tekan Selesai mengubah, lalu periksa kolom Selisih dan Status. Tekan Batal mengubah bila ingin membuang isian.' },
		{ page: 'ingredientCounts', target: 'Simpan opname', title: 'Simpan opname', body: 'Tekan Simpan opname dan isi catatan bila perlu. Stok bahan yang dihitung disamakan dengan jumlah fisiknya.' },
		{ page: 'ingredientCounts', title: 'Riwayat opname', body: 'Opname tersimpan tampil di bawah lembar. Buka satu opname untuk rinciannya; hanya opname terakhir yang bisa diubah atau dibatalkan.' }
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
	ingredientsStage,
	{
		title: 'Resep',
		description: 'Supaya stok berkurang sendiri saat menu terjual.',
		items: [{ page: 'recipes', title: 'Isi resep', body: 'Buka tiap menu, lalu isi bahan dan takarannya.' }]
	},
	indirectStage,
	receiptsStage,
	lossesStage,
	opnameStage,
	{
		title: 'Operasional harian',
		description: 'Diperiksa setiap hari setelah toko berjalan.',
		items: [
			{ page: 'sessionHistory', title: 'Periksa sesi kasir', body: 'Buka satu sesi untuk melihat pesanan, selisih uang laci, dan cek non-tunai per metode. Angka yang keliru dibetulkan lewat Koreksi sesi.' },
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
