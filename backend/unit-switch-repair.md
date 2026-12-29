# Perbaikan data ganti satuan Salmon dan Kulit Patin (produksi)

Catatan ini dibuat 30 Desember 2026 dari pembacaan produksi (baca-saja). Perbaikannya dikerjakan owner lewat web; langkahnya di bagian paling bawah.

## Apa yang terjadi

1. Sampai 26 Des (Salmon) dan 29 Des (Kulit Patin), kedua bahan dicatat dalam gram. Tiap menu memakai gram yang berbeda: Salmon 53, 59, 77, dan 84 gram per porsi; Kulit Patin 46, 53, 72, dan 91 gram.
2. Satuannya lalu diganti menjadi pcs dengan mengganti nama satuan saja, dan resep diubah menjadi 1 pcs per porsi.
3. Supaya angka stok cocok dengan hitungan pcs, stok diturunkan manual lewat "Ubah stok":

| Bahan | Tanggal | Jumlah | Nilai tercatat | Catatan | ID catatan |
|---|---|---|---|---|---|
| Salmon | 26 Des 2026 | −3.309 | Rp 9.536.538 | "diubah dari gramasi ke porsi" | `8fdf8216-8456-46d0-9ecf-b87cf625bb6b` |
| Kulit Patin | 29 Des 2026 | −2.004 | Rp 2.004.000 | "perubahan dr gram ke pcs" | `d727b4ae-d3da-4b38-aea4-d601063da844` |

4. Jumlah pada dua catatan itu masih gram, tetapi dinilai dengan harga per pcs (Salmon Rp 2.882, Kulit Patin Rp 1.000). Nilainya salah hitung, bukan kerugian sungguhan.
5. Sejak rilis 30 Des, selisih "Ubah stok" ikut HPP. Akibatnya HPP Desember kelebihan Rp 11.540.538.

## Keadaan sekarang di produksi (1–30 Des 2026)

| | Sekarang | Seharusnya (tanpa dua catatan itu) |
|---|---|---|
| Omzet | Rp 37.108.700 | Rp 37.108.700 |
| HPP | Rp 29.177.736 | sekitar Rp 17.637.198 |
| Laba Kotor | Rp 7.930.964 (21,4%) | sekitar Rp 19.471.502 (52,5%) |

Yang tidak rusak:

- Stok sekarang (Salmon 400 pcs, Kulit Patin 129 pcs) sudah benar dalam pcs.
- Penjualan sesudah ganti satuan memotong 1 pcs per porsi.
- HPP bahan produk tidak terpengaruh, karena modal tiap penjualan dibekukan saat dijual.

## Cara yang tidak boleh dipakai

- **Menghapus catatan Ubah stok**: stok kembali naik 3.309 dan 2.004 (angka gram berlabel pcs), jadi stok salah lagi.
- **Opname ulang**: selisihnya dinilai dengan harga per pcs lagi, jadi HPP tetap kelebihan.
- **Fitur Ganti Satuan yang baru**: mengubah semua catatan lama dengan satu rasio, padahal gram per porsi tiap menu berbeda dan resep sudah dalam pcs. Hasilnya resep dan stok terbagi dua kali.
- **Mengisi harga di barang masuk lama**: jumlahnya masih gram berlabel pcs (contoh Salmon 12.500). Harga per pcs yang diisi di sana membuat nilai belanja satu catatan menjadi puluhan juta rupiah di halaman Supplier.

## Efek kalau sudah diperbaiki

- Laba Kotor Desember naik dari Rp 7.930.964 menjadi sekitar Rp 19.471.502.
- Stok, resep, dan penjualan tidak berubah.
- Riwayat lama kedua bahan tetap tampil berlabel "pcs" walaupun angkanya gram. Ini hanya tampilan riwayat dan tidak memengaruhi laporan.
- Barang masuk lama tetap tanpa harga, jadi nilai belanjanya di halaman Supplier tetap Rp 0.

## Efek kalau belum diperbaiki

- Laba Kotor Desember tetap tampil Rp 7.930.964, terlalu rendah Rp 11.540.538.
- Angka itu ikut terbawa di setiap rentang tanggal yang memuat 26 Des atau 29 Des, termasuk Laba Kotor per cabang.
- Bulan berikutnya tidak terpengaruh, selama tidak ada ganti satuan manual lagi.

## Pesan untuk owner

1. Jangan menghapus dua catatan Ubah stok di atas.
2. Jangan mengisi harga pada barang masuk Salmon sebelum 26 Des dan Kulit Patin sebelum 29 Des.
3. Jangan memakai Ganti Satuan pada Salmon dan Kulit Patin; satuannya sudah pcs.
4. Mulai sekarang, ganti satuan bahan lain hanya lewat tombol Ganti Satuan di halaman bahan, bukan dengan mengganti nama satuan lalu "Ubah stok".
5. Selalu isi harga saat mencatat barang masuk, supaya nilai stok dan belanja per supplier terisi.

## Yang belum diperiksa

- Riwayat Salmon yang terbaca hanya 1.000 baris terbaru.
- Bahan lain yang mungkin pernah diganti satuannya dengan cara yang sama. Di Desember hanya dua catatan ini yang bernilai besar; Kulit Salmon 28 Des (−325, Rp 11.212) bercatatan "Ada sisa" dan dianggap selisih biasa.

## Cara owner membetulkan sendiri lewat web

Sudah dilatih di data lokal lewat kode formulir yang sama: sesudah langkah A tambahan HPP kembali 0, dan sesudah langkah B stok kembali ke angka semula tanpa menambah HPP.

Syarat:

- Kerjakan paling lambat 31 Desember 2026. Catatan pembatal bertanggal hari dikerjakan; kalau dikerjakan di Januari, Desember tetap salah dan Januari justru kelebihan laba.
- Kerjakan saat outlet tutup, supaya tidak ada penjualan di antara langkah A dan B.
- Jangan melakukan Ubah stok lain pada bahan itu sebelum langkah A, karena langkah A membatalkan Ubah stok yang terakhir.

Untuk Salmon (angka tambah 3.309) dan Kulit Patin (angka tambah 2.004), masing-masing:

1. Buka Inventori → Daftar Bahan → pilih bahannya → tekan Ubah.
2. Lihat angka "Stok sistem sekarang" dan catat (misalnya Salmon 400).
3. Langkah A: isi "Jumlah fisik" dengan stok sekarang ditambah angka di atas (Salmon 400 + 3.309 = 3.709). Isi "Alasan": "Membatalkan Ubah stok ganti satuan". Centang "Membetulkan salah ketik pada Ubah stok sebelumnya". Simpan.
4. Tekan Ubah lagi. "Stok sistem sekarang" kini menunjukkan angka yang besar (3.709).
5. Langkah B: isi "Jumlah fisik" dengan angka yang dicatat di langkah 2 (400). Isi "Alasan": "Ganti satuan gram ke pcs". Centang "Membetulkan salah catat lainnya". Simpan.
6. Periksa: stok bahan kembali ke angka langkah 2, dan kartu Laba Kotor Desember di Dashboard naik.
