package id.kongstudio.cafe.feature.onlinesales

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import id.kongstudio.cafe.core.format.DateTimeFormat
import id.kongstudio.cafe.core.format.formatRupiah
import id.kongstudio.cafe.feature.cashier.CashierItem
import id.kongstudio.cafe.resources.Res
import id.kongstudio.cafe.resources.online_cancelled
import id.kongstudio.cafe.resources.online_empty
import id.kongstudio.cafe.resources.online_no_sources
import id.kongstudio.cafe.resources.online_record
import id.kongstudio.cafe.resources.online_saved_queued
import id.kongstudio.cafe.resources.online_session_closed
import id.kongstudio.cafe.resources.online_subtitle
import id.kongstudio.cafe.resources.online_total
import id.kongstudio.cafe.ui.component.apptext.AppText
import id.kongstudio.cafe.ui.component.apptext.TextRole
import id.kongstudio.cafe.ui.component.badge.BadgeTone
import id.kongstudio.cafe.ui.component.badge.StatusBadge
import id.kongstudio.cafe.ui.component.button.PrimaryButton
import id.kongstudio.cafe.ui.component.failurestate.FailureState
import id.kongstudio.cafe.ui.component.listcard.ListCard
import id.kongstudio.cafe.ui.component.listrow.ListRow
import id.kongstudio.cafe.ui.component.loadingstate.LoadingState
import id.kongstudio.cafe.ui.component.pagetitle.PageTitle
import id.kongstudio.cafe.ui.component.statusbanner.StatusBanner
import id.kongstudio.cafe.ui.theme.AppTheme
import org.jetbrains.compose.resources.stringResource

@Composable
internal fun OnlineSalesScreen(
    title: String,
    viewModel: OnlineSalesViewModel,
    menu: List<CashierItem>,
    shiftOpen: Boolean,
    modifier: Modifier = Modifier,
) {
    val state by viewModel.state.collectAsState()
    var recording by remember { mutableStateOf(false) }
    var openedId by remember { mutableStateOf<String?>(null) }
    val spacing = AppTheme.spacing

    LaunchedEffect(shiftOpen) { viewModel.load() }

    val data = state.data
    Column(
        modifier = modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(spacing.lg),
        verticalArrangement = Arrangement.spacedBy(spacing.md),
    ) {
        PageTitle(title = title, subtitle = stringResource(Res.string.online_subtitle))
        if (state.queued) StatusBanner(text = stringResource(Res.string.online_saved_queued))
        state.failure?.let { FailureState(failure = it, onRetry = viewModel::load) }
        if (data == null) {
            if (state.loading) LoadingState()
            return@Column
        }
        when {
            data.sources.isEmpty() -> AppText(text = stringResource(Res.string.online_no_sources), role = TextRole.Body)
            !shiftOpen -> AppText(text = stringResource(Res.string.online_session_closed), role = TextRole.Body)
            else -> PrimaryButton(
                text = stringResource(Res.string.online_record),
                onClick = {
                    viewModel.clearActionFailure()
                    recording = true
                },
            )
        }
        if (data.sales.isEmpty()) {
            AppText(text = stringResource(Res.string.online_empty), role = TextRole.Body, color = AppTheme.colors.contentMuted)
            return@Column
        }
        val active = data.sales.filterNot { it.voided }
        AppText(
            text = stringResource(Res.string.online_total, active.size, formatRupiah(active.sumOf { it.received })),
            role = TextRole.Subtitle,
        )
        ListCard {
            data.sales.forEach { sale ->
                ListRow(
                    title = listOfNotNull(sale.source, sale.externalRef).joinToString(" · "),
                    detail = formatRupiah(sale.received),
                    caption = sale.menu.joinToString(", "),
                    footnote = DateTimeFormat.clock(sale.createdAt),
                    badge = if (sale.voided) {
                        { StatusBadge(text = stringResource(Res.string.online_cancelled), tone = BadgeTone.Danger) }
                    } else {
                        null
                    },
                    onClick = {
                        viewModel.clearActionFailure()
                        openedId = sale.id
                    },
                    opensDetail = true,
                )
            }
        }
    }

    if (recording && data != null) {
        OnlineSaleFormSheet(
            sources = data.sources,
            menu = menu,
            state = state,
            onSave = { draft, received -> viewModel.record(draft, received) { recording = false } },
            onDismiss = { recording = false },
        )
    }
    data?.sales?.firstOrNull { it.id == openedId }?.let { sale ->
        OnlineSaleDetailSheet(
            sale = sale,
            state = state,
            onCancelSale = { reason -> viewModel.cancel(sale.id, reason) { openedId = null } },
            onDismiss = { openedId = null },
        )
    }
}
