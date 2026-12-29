# Checklist IWAGEPREK: permintaan, kesesuaian akuntansi, dan status

Dibuat 30 Desember 2026, sesudah commit `c112c43` naik ke produksi. Lingkupnya POS: laporan berhenti di Laba Kotor, tanpa beban operasional, neraca, atau bagan akun.

Keterangan status: **Sudah** = ada di kode dan sudah dilihat hasilnya; **Sudah, belum diuji di perangkat** = kode ada, belum dicoba di tablet atau printer asli; **Belum** = belum dikerjakan.

## 1. Hitungan dan laporan

| Hal | Sesuai praktik akuntansi | Status |
|---|---|---|
| Laba Kotor = Omzet − HPP, laporan berhenti di Laba Kotor | Ya | Sudah |
| HPP memuat bahan produk terjual, bahan tidak langsung, rusak, uji coba, selisih opname, dan selisih Ubah stok (setara stok awal + pembelian − stok akhir) | Ya | Sudah |
| Persediaan dinilai dengan rata-rata tertimbang | Ya | Sudah (sudah ada sebelumnya) |
| Overhead resep dibuang dari modal menu | Ya, untuk POS | Sudah; kolomnya masih ada di database |
| Pajak dikeluarkan dari omzet dan Laba Kotor (titipan pelanggan, bukan pendapatan) | Ya | Sudah; pajak produksi 0%, jadi angkanya belum berubah |
| Pajak disimpan per baris dan per pesanan saat dijual | Ya | Sudah; pesanan lama tetap 0 |
| Biaya layanan tetap dihitung sebagai pendapatan | Ya | Sudah |
| Uang yang diterima (sesi kas, metode bayar, kasir, Ringkasan Keuangan) tetap termasuk pajak supaya cocok dengan laci dan rekening | Ya | Sudah |
| Penjualan online dipisah dari tunai dan non-tunai di sesi kas, mutasi, kasir, dan Ringkasan Keuangan | Ya | Sudah |
| "Pemasukan − Pengeluaran" tetap ada di Ringkasan Keuangan sebagai angka kas, bukan laba | Ya | Sudah |
| Laporan Kategori: persen perubahan kosong bila periode pembanding belum punya penjualan | Ya | Sudah; belum dilihat di layar |
| Istilah "Margin Menu", "Jumlah Struk", dan keterangan jumlah pesanan di halaman Pembayaran | Tidak menyangkut akuntansi | Sudah |
| Kartu ringkasan penjualan di dashboard masih termasuk pajak | Label kurang tepat bila pajak dinyalakan | Belum |

## 2. Stok dan pembelian

| Hal | Sesuai praktik akuntansi | Status |
|---|---|---|
| Ganti satuan bahan mengonversi stok, harga, resep, dan kartu stok dengan rasio | Ya | Sudah |
| Ganti satuan bersamaan dengan penjualan di detik yang sama | Belum tertutup | Belum; lakukan di luar jam layanan |
| Supplier wajib diisi di barang masuk web | Tidak menyangkut akuntansi | Sudah |
| Halaman Supplier sendiri dengan riwayat pembelian per supplier | Tidak menyangkut akuntansi | Sudah; belum dilihat di lebar laptop |
| Harga beli boleh kosong, dengan peringatan | Ya, selama harga dilengkapi; tanpa harga nilai stok nol | Sudah |
| Barang masuk di tablet hanya konfirmasi arus barang, tanpa supplier dan harga | Tidak menyangkut akuntansi | Sudah (tidak diubah) |
| Stok buku di laporan Stok Bahan | Ya | Sudah |

## 3. Tampilan dan teks

| Hal | Status |
|---|---|
| Menu Laporan dipangkas: Perputaran Stok dan Pengunjung dikeluarkan | Sudah; kode dan alamat halamannya masih ada |
| Angka desimal di form bahan (13,889 tampil sebagai 13889) | Sudah |
| Persen di Varian dan Ekstra pecah satu huruf per baris | Sudah; di HP tangkapan layarnya buram, kerapian persisnya belum dipastikan |
| Teks "Tidak dicatat" di Analisis Pengunjung | Sudah |
| Judul kolom "Pengeluaran" di Ringkasan Keuangan sulit dibaca (teks gelap di atas merah) | Belum |

## 4. Printer dan aplikasi tablet

| Hal | Status |
|---|---|
| Printer dilepas sesudah mencetak supaya aplikasi lain bisa memakainya | Sudah (rilis 1.0.3) |
| Fallback otomatis ke Bluetooth Classic bila BLE gagal | Sudah, belum diuji di perangkat |
| Penjualan online tampil terpisah di riwayat sesi tablet | Sudah, belum diuji di perangkat |
| APK baru dibuat dan dipasang di halaman Unduhan | Belum; langkahnya di `app/release-steps.md` |

## 5. Data produksi

| Hal | Status |
|---|---|
| Dua catatan Ubah stok ganti satuan (Salmon 26 Des, Kulit Patin 29 Des) membuat HPP Desember kelebihan Rp 11.540.538 | Belum; dikerjakan owner lewat web paling lambat 31 Des 2026, langkahnya di `backend/unit-switch-repair.md` |
| Butir 24: uang online lebih besar dari nilai menu | Belum diperiksa di produksi |
| Butir 25: selisih Rp 14.000 antara pemeriksaan non-tunai dan Ringkasan Keuangan | Belum dicocokkan di produksi |
| Butir 29: Kinerja Stasiun menampilkan "0 menit" tanpa stasiun diatur | Belum |

## 6. Belum diverifikasi

- Penjualan dari tablet sungguhan dengan pajak menyala (yang dicoba: lewat kode kasir, tanpa disimpan).
- Laporan yang diubah tetapi belum dibuka di layar: perbandingan, per cabang, pelanggan, rekap kehadiran, tren.
- Kartu Laba Kotor di lebar HP dan laptop sesudah perubahan terakhir.
- Pemeriksaan PWA (`npm run check` di `pwa/`).

## Catatan

- Tidak ada "sertifikasi POS" dalam standar akuntansi Indonesia. Kesesuaian di atas adalah terhadap praktik umum pengakuan pendapatan dan penghitungan HPP (PSAK/IFRS), dikutip dari ingatan dan belum dibuka ulang naskahnya.
- Angka hanya seakurat datanya: barang masuk tanpa harga membuat nilai stok dan belanja per supplier nol.
