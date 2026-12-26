package id.kongstudio.cafe.feature.onlinesales

import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import id.kongstudio.cafe.core.format.formatRupiah
import id.kongstudio.cafe.feature.sessions.OnlineCloseBlock
import id.kongstudio.cafe.resources.Res
import id.kongstudio.cafe.resources.online_close_none
import id.kongstudio.cafe.resources.online_close_note
import id.kongstudio.cafe.resources.online_close_record
import id.kongstudio.cafe.resources.online_close_source
import id.kongstudio.cafe.resources.online_close_title
import id.kongstudio.cafe.ui.component.apptext.AppText
import id.kongstudio.cafe.ui.component.apptext.TextRole
import id.kongstudio.cafe.ui.component.failurestate.FailureState
import id.kongstudio.cafe.ui.component.loadingstate.LoadingState
import id.kongstudio.cafe.ui.component.secondarybutton.SecondaryButton
import id.kongstudio.cafe.ui.component.toggleswitch.ToggleSwitch
import id.kongstudio.cafe.ui.theme.AppTheme
import org.jetbrains.compose.resources.stringResource

/** Rekap per sumber saat tutup sesi; tanpa satu pun penjualan, kasir harus menyatakan memang tidak ada. */
@Composable
internal fun onlineCloseBlock(viewModel: OnlineSalesViewModel, required: Boolean, onRecord: () -> Unit): OnlineCloseBlock? {
    if (!required) return null
    val state by viewModel.state.collectAsState()
    var none by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) { viewModel.load() }

    val data = state.data
    if (data != null && data.sources.isEmpty()) return null
    val active = data?.sales.orEmpty().filterNot { it.voided }

    return OnlineCloseBlock(answered = !state.loading && (active.isNotEmpty() || none)) {
        AppText(text = stringResource(Res.string.online_close_title), role = TextRole.Subtitle)
        if (state.loading) {
            LoadingState(rows = 1)
            return@OnlineCloseBlock
        }
        state.failure?.let { FailureState(failure = it, onRetry = viewModel::load) }
        active.groupBy { it.source }.forEach { (source, sales) ->
            AppText(
                text = stringResource(Res.string.online_close_source, source, sales.size, formatRupiah(sales.sumOf { it.received })),
                role = TextRole.Body,
            )
        }
        if (active.isEmpty()) {
            ToggleSwitch(label = stringResource(Res.string.online_close_none), checked = none, onCheckedChange = { none = it })
        } else {
            AppText(text = stringResource(Res.string.online_close_note), role = TextRole.Caption, color = AppTheme.colors.contentMuted)
        }
        SecondaryButton(text = stringResource(Res.string.online_close_record), onClick = onRecord)
    }
}
