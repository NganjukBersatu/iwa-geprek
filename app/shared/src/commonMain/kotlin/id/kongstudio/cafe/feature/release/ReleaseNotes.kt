package id.kongstudio.cafe.feature.release

import androidx.compose.ui.graphics.vector.ImageVector
import id.kongstudio.cafe.resources.Res
import id.kongstudio.cafe.resources.release_apk_cash_count
import id.kongstudio.cafe.resources.release_apk_daily_use
import id.kongstudio.cafe.resources.release_apk_noncash_check
import id.kongstudio.cafe.resources.release_apk_screen_guide
import id.kongstudio.cafe.resources.release_apk_store_logo
import id.kongstudio.cafe.resources.release_fix_printer_picker
import id.kongstudio.cafe.resources.release_fix_shared_printer
import id.kongstudio.cafe.resources.release_removed_resale_stock
import id.kongstudio.cafe.ui.theme.icon.AppIcons
import org.jetbrains.compose.resources.StringResource

// Milik klien dan diganti setiap rilis APK; dibaca juga oleh halaman Unduhan lewat generate-release.mjs, jadi bentuk barisnya dijaga tetap.
internal val ApkReleaseNotes: List<Pair<StringResource, ImageVector>> = listOf(
    Res.string.release_apk_cash_count to AppIcons.Check,
    Res.string.release_apk_daily_use to AppIcons.Check,
    Res.string.release_apk_noncash_check to AppIcons.Check,
    Res.string.release_apk_screen_guide to AppIcons.Check,
    Res.string.release_apk_store_logo to AppIcons.Check,
)

// Perbaikan yang dibawa rilis APK ini, tampil terpisah dari "Yang baru"; daftar kosong berarti bagiannya tidak tampil.
internal val ApkReleaseFixes: List<Pair<StringResource, ImageVector>> = listOf(
    Res.string.release_fix_shared_printer to AppIcons.Check,
    Res.string.release_fix_printer_picker to AppIcons.Check,
)

// Fitur yang dihapus di rilis APK ini; daftar kosong berarti bagiannya tidak tampil.
internal val ApkReleaseRemovals: List<Pair<StringResource, ImageVector>> = listOf(
    Res.string.release_removed_resale_stock to AppIcons.Trash,
)
