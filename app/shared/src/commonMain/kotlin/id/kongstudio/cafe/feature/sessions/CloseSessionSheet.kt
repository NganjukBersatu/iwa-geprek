package id.kongstudio.cafe.feature.sessions

import id.kongstudio.cafe.resources.guide_close_cash
import id.kongstudio.cafe.resources.guide_close_noncash
import id.kongstudio.cafe.resources.guide_close_finish
import id.kongstudio.cafe.ui.component.screenguide.GuideSpot
import id.kongstudio.cafe.ui.component.screenguide.ScreenGuideButton
import id.kongstudio.cafe.ui.component.screenguide.rememberScreenGuide
import androidx.compose.foundation.layout.fillMaxWidth
import id.kongstudio.cafe.ui.component.moneyfield.MoneyField
import id.kongstudio.cafe.ui.component.secondarybutton.SecondaryButton
import androidx.compose.ui.Modifier
import id.kongstudio.cafe.resources.session_noncash_actual
import id.kongstudio.cafe.resources.session_noncash_check_hint
import id.kongstudio.cafe.resources.session_noncash_match
import id.kongstudio.cafe.ui.component.apptext.TextRole
import id.kongstudio.cafe.ui.component.apptext.AppText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import id.kongstudio.cafe.core.format.formatRupiah
import id.kongstudio.cafe.core.failure.AppFailure
import id.kongstudio.cafe.core.failure.failureText
import id.kongstudio.cafe.feature.ordersync.PendingOrdersGate
import id.kongstudio.cafe.offline.QueueCounts
import id.kongstudio.cafe.resources.Res
import id.kongstudio.cafe.resources.session_close
import id.kongstudio.cafe.resources.session_confirm_action
import id.kongstudio.cafe.resources.session_confirm_action_sign_out
import id.kongstudio.cafe.resources.session_confirm_message
import id.kongstudio.cafe.resources.session_confirm_title
import id.kongstudio.cafe.resources.session_diff_none
import id.kongstudio.cafe.resources.session_diff_over
import id.kongstudio.cafe.resources.session_diff_short
import id.kongstudio.cafe.ui.component.confirmsheet.ConfirmSheet
import id.kongstudio.cafe.resources.session_close_signs_out
import id.kongstudio.cafe.resources.station_open_orders_warning
import id.kongstudio.cafe.resources.user_close_and_sign_out
import id.kongstudio.cafe.resources.session_form_actual_cash
import id.kongstudio.cafe.resources.session_form_expected_cash
import id.kongstudio.cafe.resources.session_note
import id.kongstudio.cafe.resources.session_part_expected
import id.kongstudio.cafe.resources.session_part_float
import id.kongstudio.cafe.resources.session_part_revenue
import id.kongstudio.cafe.resources.session_part_shopping
import id.kongstudio.cafe.resources.session_three_parts_hint
import id.kongstudio.cafe.core.failure.sessionNeedsNetworkText
import id.kongstudio.cafe.ui.component.formsheet.FormSheet
import id.kongstudio.cafe.ui.component.notice.Notice
import id.kongstudio.cafe.ui.component.statusbanner.BannerTone
import id.kongstudio.cafe.ui.component.statusbanner.StatusBanner
import id.kongstudio.cafe.ui.component.textfield.AppTextField
import id.kongstudio.cafe.ui.theme.AppTheme
import id.kongstudio.cafe.resources.session_cash_required
import id.kongstudio.cafe.resources.form_invalid_check_above
import org.jetbrains.compose.resources.stringResource

/** Bagian penjualan online di lembar tutup sesi; [answered] salah selama kasir belum mencatat atau menyatakan tidak ada. */
internal class OnlineCloseBlock(val answered: Boolean, val content: @Composable () -> Unit)

/** Lembar tutup sesi: ditahan sampai antrean pesanan bersih dan rekap server terbaca, lalu satu angka uang di laci atau tiga bagian bila sesinya dibuka dengan uang belanja. */
@Composable
internal fun CloseSessionSheet(
    known: Boolean,
    recap: SessionRecap?,
    nonCash: List<NonCashMethod>,
    queue: QueueCounts?,
    online: Boolean,
    signsOut: Boolean,
    submitting: Boolean,
    failure: AppFailure?,
    onReview: () -> Unit,
    onSubmit: (CountedCash, String, Map<String, Long>, Map<String, List<CountedNote>>) -> Unit,
    onDismiss: () -> Unit,
    autoGuide: Boolean = false,
    /** Rekap penjualan online sesi ini; null bila tablet ini tidak mencatatnya. */
    onlineBlock: OnlineCloseBlock? = null,
) {
    var confirming by remember { mutableStateOf(false) }
    var cash by remember { mutableStateOf<Long?>(null) }
    var floatPart by remember { mutableStateOf<Long?>(null) }
    var shoppingPart by remember { mutableStateOf<Long?>(null) }
    var revenuePart by remember { mutableStateOf<Long?>(null) }
    var note by remember { mutableStateOf("") }
    var counts by remember { mutableStateOf(emptyMap<String, List<CountedNote>>()) }
    var actuals by remember { mutableStateOf(emptyMap<String, Long>()) }
    val threeParts = recap?.threeParts == true
    val counted: CountedCash? = when {
        recap == null -> null
        threeParts -> {
            val float = floatPart
            val shopping = shoppingPart
            val revenue = revenuePart
            if (float != null && shopping != null && revenue != null) CountedCash.ThreeParts(float, shopping, revenue) else null
        }
        else -> cash?.let { CountedCash.Single(it) }
    }

    val label = stringResource(if (signsOut) Res.string.user_close_and_sign_out else Res.string.session_close)
    val queueClear = queue?.isEmpty == true
    val guide = rememberScreenGuide(autoGuide)
    val guideSteps = if (nonCash.isEmpty()) 2 else 3

    FormSheet(
        title = label,
        submitLabel = label,
        onSubmit = { if (counted != null) confirming = true },
        onDismiss = onDismiss,
        submitting = submitting,
        canSubmit = known && queueClear && counted != null && onlineBlock?.answered != false,
        invalidMessage = stringResource(
            if (known && queueClear && onlineBlock?.answered != false) Res.string.session_cash_required else Res.string.form_invalid_check_above,
        ),
        error = failure?.let { failureText(it) },
    ) {
        if (!known) Notice(sessionNeedsNetworkText())
        if (signsOut) {
            AppText(text = stringResource(Res.string.session_close_signs_out), role = TextRole.Body, color = AppTheme.colors.contentMuted)
        }
        PendingOrdersGate(queue = queue, online = online, onReview = onReview)
        recap?.stationOpenOrders?.takeIf { it > 0 }?.let { count ->
            StatusBanner(text = stringResource(Res.string.station_open_orders_warning, count), tone = BannerTone.Warning)
        }
        onlineBlock?.content?.invoke()
        // Hitung uang baru dibuka setelah antrean bersih, karena rekapnya belum memuat pesanan yang tertahan.
        if (queueClear && recap != null) ScreenGuideButton(guide)
        if (queueClear && recap != null) GuideSpot(guide, 0, guideSteps, stringResource(Res.string.guide_close_cash)) {
            if (threeParts) {
                AppText(text = stringResource(Res.string.session_three_parts_hint), role = TextRole.Body, color = AppTheme.colors.contentMuted)
                MoneyInput(stringResource(Res.string.session_part_float), recap.plannedFloat, floatPart, { counts = counts + ("float" to it) }) { floatPart = it }
                MoneyInput(stringResource(Res.string.session_part_shopping), recap.plannedShopping, shoppingPart, { counts = counts + ("shopping" to it) }) { shoppingPart = it }
                MoneyInput(stringResource(Res.string.session_part_revenue), recap.expectedRevenue, revenuePart, { counts = counts + ("revenue" to it) }) { revenuePart = it }
            } else {
                AppText(
                    text = stringResource(Res.string.session_form_expected_cash, formatRupiah(recap.expectedCash)),
                    role = TextRole.Body,
                    color = AppTheme.colors.contentMuted,
                )
                CountedMoneyField(
                    amount = cash,
                    onAmountChange = { cash = it },
                    label = stringResource(Res.string.session_form_actual_cash),
                    onCountChange = { counts = counts + ("cash" to it) },
                )
            }
        }
        if (queueClear && recap != null && nonCash.isNotEmpty()) {
            GuideSpot(guide, 1, guideSteps, stringResource(Res.string.guide_close_noncash)) {
                AppText(text = stringResource(Res.string.session_noncash_check_hint), role = TextRole.Body, color = AppTheme.colors.contentMuted)
                nonCash.forEach { method ->
                    NonCashInput(method, actuals[method.label]) { entered ->
                        actuals = if (entered == null) actuals - method.label else actuals + (method.label to entered)
                    }
                }
            }
        }
        if (queueClear) {
            GuideSpot(guide, guideSteps - 1, guideSteps, stringResource(Res.string.guide_close_finish)) {
                AppTextField(value = note, onValueChange = { note = it }, label = stringResource(Res.string.session_note))
            }
        }
    }

    // Menutup sesi menyangkut uang dan tidak bisa dibalik, jadi selisih kas diperlihatkan lebih dulu.
    if (confirming && counted != null && recap != null) {
        val countedTotal = when (counted) {
            is CountedCash.Single -> counted.actualCash
            is CountedCash.ThreeParts -> counted.actualFloat + counted.actualShopping + counted.actualRevenue
        }
        val expectedTotal = if (threeParts) (recap.plannedFloat ?: 0L) + (recap.plannedShopping ?: 0L) + (recap.expectedRevenue ?: 0L) else recap.expectedCash
        val difference = countedTotal - expectedTotal
        val differenceText = differenceLabel(difference)
        ConfirmSheet(
            title = stringResource(Res.string.session_confirm_title),
            message = (
                listOf(stringResource(Res.string.session_confirm_message, formatRupiah(countedTotal), formatRupiah(expectedTotal), differenceText)) +
                    nonCash.mapNotNull { method ->
                        val entered = actuals[method.label] ?: return@mapNotNull null
                        "${method.label}: ${formatRupiah(entered)} (${differenceLabel(entered - method.recorded)})"
                    }
                ).joinToString("\n"),
            confirmLabel = stringResource(if (signsOut) Res.string.session_confirm_action_sign_out else Res.string.session_confirm_action),
            destructive = true,
            enabled = !submitting,
            onConfirm = {
                confirming = false
                onSubmit(counted, note, actuals, counts)
            },
            onDismiss = { confirming = false },
        )
    }
}

@Composable
private fun differenceLabel(difference: Long): String = when {
    difference < 0L -> stringResource(Res.string.session_diff_short, formatRupiah(-difference))
    difference > 0L -> stringResource(Res.string.session_diff_over, formatRupiah(difference))
    else -> stringResource(Res.string.session_diff_none)
}

/** Satu metode non-tunai: ketuk Sesuai bila sama dengan sistem, ketik hanya bila berbeda. */
@Composable
private fun NonCashInput(method: NonCashMethod, value: Long?, onChange: (Long?) -> Unit) {
    MoneyField(amount = value, onAmountChange = onChange, label = stringResource(Res.string.session_noncash_actual, method.label))
    if (value != null && value != method.recorded) {
        AppText(text = differenceLabel(value - method.recorded), role = TextRole.Label, color = AppTheme.colors.warning)
    }
    SecondaryButton(
        text = stringResource(Res.string.session_noncash_match, formatRupiah(method.recorded)),
        onClick = { onChange(method.recorded) },
        modifier = Modifier.fillMaxWidth(),
    )
}

@Composable
private fun MoneyInput(label: String, expected: Long?, value: Long?, onCount: (List<CountedNote>) -> Unit, onChange: (Long?) -> Unit) {
    expected?.let {
        AppText(text = stringResource(Res.string.session_part_expected, formatRupiah(it)), role = TextRole.Caption, color = AppTheme.colors.contentMuted)
    }
    CountedMoneyField(amount = value, onAmountChange = onChange, label = label, onCountChange = onCount)
}
