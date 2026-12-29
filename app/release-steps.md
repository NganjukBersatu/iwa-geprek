# Langkah rilis APK berikutnya (sesudah 1.0.3)

Catatan ini dibuat 30 Desember 2026. APK belum dibuat karena kunci tanda tangan rilis (`keystore.properties`) disimpan di luar repositori.

## Yang sudah berubah di kode

- `shared/src/androidMain/kotlin/id/kongstudio/cafe/feature/printer/AndroidThermalPrinters.kt`: printer disambung lewat Bluetooth LE dulu, dan bila gagal otomatis lewat Bluetooth Classic (port serial). Jalur yang terakhir berhasil dicoba lebih dulu. Sambungan dilepas 3 detik sesudah mencetak di kedua jalur.
- `core/src/commonMain/composeResources/values/strings_release.xml` dan `shared/.../feature/release/ReleaseNotes.kt`: catatan rilis perbaikan printer.
- `shared/.../feature/sessions/` dan `shared/.../feature/mysession/`: penjualan online tampil terpisah dari non-tunai di riwayat sesi.
- `web/src/lib/text/release-notes.ts`: sudah dibuat ulang, jadi halaman Unduhan memuat catatan printer baru.

## Langkah memasang build baru

1. Naikkan `versionName` dan `versionCode` di `app/version.properties` (sekarang 1.0.3 dan 4).
2. Di folder `web/`, jalankan `npm run generate` supaya halaman Unduhan membaca versi baru.
3. Buat APK rilis di mesin yang punya `keystore.properties`.
4. Taruh APK di folder `web/apk/` dengan nama persis yang diminta halaman Unduhan (nama aplikasi dan versi baru; lihat `APK_NAME` di `web/src/lib/features/download/release.ts`). Rute `web/src/routes/apk/[file]/+server.ts` hanya melayani berkas bernama itu.
5. Commit dan push.

Selama langkah 1 dan 2 belum dijalankan, halaman Unduhan menampilkan catatan printer baru pada APK 1.0.3 yang belum memuatnya.

## Yang wajib diuji di tablet dan printer outlet

1. Cetak dari Shopee atau GoFood, lalu langsung cetak dari kasir. Ini kasus yang selama ini gagal.
2. Cetak dari kasir, lalu dari Shopee, lalu kasir lagi.
3. Cetak struk panjang, untuk memastikan tidak terpotong lewat jalur Classic.
4. Riwayat sesi: baris "Penjualan online (dibayar platform)" tampil terpisah dari non-tunai.

## Batas yang diketahui

- Cetakan pertama sesudah aplikasi lain mencetak bisa menunggu sampai sekitar 12 detik sebelum pindah ke Classic; cetakan berikutnya langsung.
- Printer yang alamat LE dan Classic-nya berbeda tidak tertolong oleh perbaikan ini.
- Printer yang menolak sambungan Classic tanpa pemasangan harus dipasangkan dulu di pengaturan Bluetooth tablet.
- "Jaga sambungan" di tablet kasir harus tetap mati supaya aplikasi lain bisa bergantian.
