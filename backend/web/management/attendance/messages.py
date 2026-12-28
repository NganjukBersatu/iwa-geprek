"""Every sentence shown to the admin on the attendance screens, in one place."""

RECORD_NOT_FOUND = "Catatan kehadiran tidak ditemukan"
USER_NOT_FOUND = "Karyawan tidak ditemukan"
NO_BRANCH = "'{username}' belum ditempatkan di cabang mana pun."
ABSENT_BUT_CAME = (
    "'{username}' sudah absen datang, jadi tidak bisa ditandai alfa. "
    "Pilih izin atau sakit bila pulang lebih awal, atau hapus catatan absennya bila keliru."
)
PRESENT_NEEDS_CLOCK_IN = "Status hadir/telat harus punya jam masuk"
CLOCK_OUT_BEFORE_IN = "Jam pulang lebih awal dari jam masuk"
RANGE_BACKWARDS = "Tanggal akhir lebih awal dari tanggal awal"
REMOVAL_TOO_LONG = "Rentang tanggal paling panjang {days} hari."
REMOVAL_CHANGED = "Data pada rentang ini sudah berubah. Periksa ringkasannya lagi sebelum menghapus."
NOTHING_TO_REMOVE = "Tidak ada yang bisa dihapus pada pilihan ini."
