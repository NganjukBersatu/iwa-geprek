# IWAGEPREK

Backend sistem operasional IWAGEPREK: kasir dan pesanan, stok dan resep, keuangan, absensi dan jadwal, SOP, serta tugas outlet. Satu layanan FastAPI melayani aplikasi mobile (`/v2`) dan web manajemen (`/web/management`).

Aturan kerja proyek ada di [`CLAUDE.md`](CLAUDE.md).

## Tumpukan
Python 3.12, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL, Redis (opsional), penyimpanan berkas kompatibel S3 (opsional). Deploy di Railway.

## Menjalankan di komputer
Empat bagian, masing-masing di jendela PowerShell sendiri: database, backend, web admin, dan PWA karyawan. Jalankan dari akar folder `iwa-geprek`.

Yang perlu terpasang: Docker Desktop, Python 3.12, dan Node.js 22 atau lebih baru.

### 1. Database (sekali saja, lalu cukup dinyalakan)
Pertama kali, buat kontainer PostgreSQL; ganti `KATA_SANDI_DB` dengan kata sandi buatan sendiri dan simpan baik-baik:
```powershell
docker run -d --name iwageprek-pg -e POSTGRES_USER=iwageprek -e POSTGRES_DB=iwageprek -e POSTGRES_PASSWORD=KATA_SANDI_DB -p 127.0.0.1:55450:5432 postgres:18
```
Berikutnya cukup:
```powershell
docker start iwageprek-pg
```

### 2. Backend (port 8001)
Pertama kali:
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```
Buka `backend\.env`, lalu isi minimal tiga baris ini (baris lain boleh dibiarkan):
```
DATABASE_URL=postgresql://iwageprek:KATA_SANDI_DB@127.0.0.1:55450/iwageprek
JWT_SECRET_KEY=hasil perintah di bawah
PUBLIC_URL=http://localhost:8001
```
`JWT_SECRET_KEY` minimal 32 karakter; buat dengan `.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"`.

Lalu siapkan database dan akun pemilik pertama:
```powershell
.\.venv\Scripts\python.exe scripts\pra_deploy.py
.\.venv\Scripts\python.exe scripts\create_owner.py --tulis
```

Setiap kali menyalakan:
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8001 --reload
```
Berhasil bila `http://localhost:8001/health` menjawab `{"status":"ok"}`.

### 3. Web admin (port 5174)
Pertama kali:
```powershell
cd web
npm install
copy .env.example .env
```
Setiap kali menyalakan:
```powershell
cd web
npm run dev
```
Buka `http://localhost:5174`, lalu masuk dengan akun pemilik dari langkah 2.

### 4. PWA karyawan (port 5175)
Pertama kali:
```powershell
cd pwa
npm install
copy .env.example .env
```
Setiap kali menyalakan:
```powershell
cd pwa
npm run dev
```
PWA hanya terbuka untuk iPhone dan iPad; di laptop yang tampil adalah halaman pemberitahuan. Untuk mencobanya di Chrome, buka DevTools (F12), aktifkan mode perangkat, dan pilih iPhone.

### 5. Aplikasi Android di emulator
Isi `app\.env` dengan `V2_BASE_URL=http://10.0.2.2:8001` (alamat komputer ini dilihat dari emulator), lalu build dan jalankan dari Android Studio.

### Bila gagal menyala
| Pesan | Penyebab dan jalan keluar |
|---|---|
| `Field required ... database_url` atau `jwt_secret_key` | `backend\.env` belum ada atau belum diisi; ulangi langkah 2. |
| `JWT_SECRET_KEY must be at least 32 characters` | Kunci terlalu pendek; buat ulang dengan perintah di langkah 2. |
| `connection refused` ke port 55450 | Database belum menyala: `docker start iwageprek-pg`, dan pastikan Docker Desktop berjalan. |
| `password authentication failed` | Kata sandi di `DATABASE_URL` berbeda dengan saat kontainer dibuat. |
| `relation ... does not exist` | Database belum dimigrasi: jalankan `scripts\pra_deploy.py`. |
| Web admin: "Server sedang tidak dapat dihubungi" | Backend belum menyala, atau `BACKEND_URL` di `web\.env` bukan `http://localhost:8001`. |
| `Port 5174 is already in use` | Web admin sudah menyala di jendela lain; tutup jendela itu dulu. |

Dokumentasi API mati secara bawaan. Untuk pengembangan, set `ENABLE_API_DOCS=true` di `backend\.env`, lalu buka `/docs`.

## Struktur
| Jalur | Isi |
|---|---|
| `backend/server.py` | Pintu masuk gabungan aplikasi mobile dan web manajemen |
| `backend/app/` | Aplikasi mobile (`auth`, `employee`, `operational`, `live`) dan logika bersama di `core/` |
| `backend/web/management/` | Web manajemen, satu folder per domain |
| `backend/alembic/versions/` | Migrasi database; rantai dimulai dari empat migrasi dasar `a0b1c2d3e401`–`e404` |
| `backend/scripts/` | `pra_deploy.py` (penjaga deploy), `create_owner.py`, `create_owner_remote.py`, dan `bootstrap_owner.py` (akun pemilik pertama) |

## Deploy
Susunan proyek Railway (backend, web admin, PWA, Postgres, Redis, dan bucket yang sudah tersambung) ada di `.railway/railway.ts`; tiap layanan dibangun Railpack menurut `railpack.json` di foldernya.

1. Pasang Railway CLI versi 5.42.1 atau lebih baru, lalu `railway login` dan `railway link` ke proyek klien ini.
2. `npm install railway` di akar repositori, supaya `.railway/railway.ts` bisa dibaca CLI.
3. `railway config plan` untuk melihat perubahan, lalu `railway config apply` untuk menerapkannya.
4. Isi `JWT_SECRET_KEY` layanan backend di Railway (minimal 32 karakter), dan buat domain publik untuk backend, web, dan pwa.
5. Buat akun pemilik pertama dari komputer sendiri: `python scripts/create_owner_remote.py` (tanya-jawab lewat `railway ssh`). Tanpa tanya-jawab: jalankan `python scripts/create_owner_remote.py --hash-saja`, isi `OWNER_USERNAME`, `OWNER_NAME`, `OWNER_BRANCH`, dan `OWNER_PASSWORD_HASH_B64` di variabel backend, jalankan `python scripts/bootstrap_owner.py` di server, lalu hapus variabel `OWNER_*` itu. Kata sandi tidak pernah dikirim ke server, hanya hash-nya.

Railway menjalankan `python scripts/pra_deploy.py` sebelum setiap deploy. Skrip itu menjalankan migrasi dalam satu transaksi, membandingkan jumlah baris dan jumlah uang sebelum dan sesudah, lalu membatalkan semuanya bila ada yang berbeda. Cek kesehatan di `/health`.

Sebelum deploy yang menjalankan migrasi penghapusan data, buat backup database.

## Versi dan catatan rilis
Versi dan ringkasan "Yang baru" milik klien ini; `copier update` tidak menimpanya.

| Bagian | Versi | Ringkasan |
|---|---|---|
| APK | `app/version.properties` (naikkan `versionName` dan `versionCode`) | `strings_release.xml` dan `ReleaseNotes.kt` |
| PWA karyawan | `pwa/version.json` | `strings_release.xml` dan `pwa/src/lib/features/release/release-notes.ts` |
| Web admin | `web/version.json` | `web/src/lib/text/admin-release.ts` dan `web/src/lib/features/release/release-notes.ts` |

Logo, ikon, splash, foto layar masuk, dan logo struk juga milik klien; daftar lengkapnya di `_skip_if_exists` template.

Setelah mengubah versi APK atau PWA, jalankan `npm run generate` di `web/` supaya halaman Unduhan ikut berubah.

## Data demo untuk presentasi
Data demo tinggal di skema `demo` pada database yang sama dan terpisah penuh dari data asli. Isinya (cabang, menu beserta foto, bahan, resep, pengeluaran, jam sesi kas) diambil dari `backend/scripts/demo_catalog.json` milik klien, lalu dilengkapi penjualan, stok, absensi, jadwal, dan tugas contoh, dan disimpan di `backend/demo/snapshot.json.gz`.

1. Tombol "Coba mode demo" tampil di layar masuk web admin selama `DEMO_ENABLED=true` (bawaan). Satu tekan menyiapkan seluruh data demo dari snapshot.
2. Setelah `demo_catalog.json` atau migrasi berubah, bangun ulang snapshot dengan `python scripts/demo_snapshot.py`.
3. Setelah presentasi, set `DEMO_ENABLED=false` supaya tombolnya hilang.

## Keamanan
- Jangan pernah menyimpan `.env` atau kredensial di repositori; hanya `backend/.env.example` yang boleh.
- Kata sandi hanya disimpan sebagai hash bcrypt.
- Login dibatasi: terlalu banyak kata sandi salah mengunci username untuk sementara.
