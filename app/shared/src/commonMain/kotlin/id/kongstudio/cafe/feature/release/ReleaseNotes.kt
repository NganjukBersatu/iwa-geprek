package id.kongstudio.cafe.feature.release

import androidx.compose.ui.graphics.vector.ImageVector
import id.kongstudio.cafe.resources.Res
import id.kongstudio.cafe.resources.release_apk_keep_alive
import id.kongstudio.cafe.resources.release_apk_manual_discount
import id.kongstudio.cafe.resources.release_apk_online_sales
import id.kongstudio.cafe.resources.release_fix_discount_rounding
import id.kongstudio.cafe.resources.release_fix_printer_classic
import id.kongstudio.cafe.resources.release_fix_printer_release
import id.kongstudio.cafe.ui.theme.icon.AppIcons
import org.jetbrains.compose.resources.StringResource

// Milik klien dan diganti setiap rilis APK; dibaca juga oleh halaman Unduhan lewat generate-release.mjs, jadi bentuk barisnya dijaga tetap.
internal val ApkReleaseNotes: List<Pair<StringResource, ImageVector>> = listOf(
    Res.string.release_apk_online_sales to AppIcons.Check,
    Res.string.release_apk_manual_discount to AppIcons.Check,
    Res.string.release_apk_keep_alive to AppIcons.Check,
)

// Perbaikan yang dibawa rilis APK ini, tampil terpisah dari "Yang baru"; daftar kosong berarti bagiannya tidak tampil.
internal val ApkReleaseFixes: List<Pair<StringResource, ImageVector>> = listOf(
    Res.string.release_fix_printer_release to AppIcons.Check,
    Res.string.release_fix_printer_classic to AppIcons.Check,
    Res.string.release_fix_discount_rounding to AppIcons.Check,
)

// Fitur yang dihapus di rilis APK ini; daftar kosong berarti bagiannya tidak tampil.
internal val ApkReleaseRemovals: List<Pair<StringResource, ImageVector>> = listOf(
)
