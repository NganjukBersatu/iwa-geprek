package id.kongstudio.cafe.feature.onlinesales

import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import id.kongstudio.cafe.core.failure.failureText
import id.kongstudio.cafe.core.format.DateTimeFormat
import id.kongstudio.cafe.core.format.formatRupiah
import id.kongstudio.cafe.feature.cashier.CartState
import id.kongstudio.cafe.feature.cashier.CashierItem
import id.kongstudio.cafe.feature.cashier.OnlineDraft
import id.kongstudio.cafe.feature.cashier.OrderDraft
import id.kongstudio.cafe.feature.cashier.VariantSheet
import id.kongstudio.cafe.feature.cashier.cart.CartLineRow
import id.kongstudio.cafe.feature.cashier.cart.LineNoteSheet
import id.kongstudio.cafe.offline.newClientId
import id.kongstudio.cafe.resources.Res
import id.kongstudio.cafe.resources.online_cancel
import id.kongstudio.cafe.resources.online_cancel_confirm
import id.kongstudio.cafe.resources.online_cancel_others
import id.kongstudio.cafe.resources.online_cancel_reason
import id.kongstudio.cafe.resources.online_detail
import id.kongstudio.cafe.resources.online_invalid
import id.kongstudio.cafe.resources.online_menu
import id.kongstudio.cafe.resources.online_menu_add
import id.kongstudio.cafe.resources.online_menu_search
import id.kongstudio.cafe.resources.online_picked
import id.kongstudio.cafe.resources.online_received
import id.kongstudio.cafe.resources.online_received_hint
import id.kongstudio.cafe.resources.online_record
import id.kongstudio.cafe.resources.online_ref
import id.kongstudio.cafe.resources.online_ref_optional
import id.kongstudio.cafe.resources.online_save
import id.kongstudio.cafe.resources.online_source
import id.kongstudio.cafe.resources.online_time
import id.kongstudio.cafe.ui.component.apptext.AppText
import id.kongstudio.cafe.ui.component.apptext.TextRole
import id.kongstudio.cafe.ui.component.bottomsheet.AppBottomSheet
import id.kongstudio.cafe.ui.component.choiceflow.ChoiceFlow
import id.kongstudio.cafe.ui.component.detailrow.DetailRow
import id.kongstudio.cafe.ui.component.formsheet.FormSheet
import id.kongstudio.cafe.ui.component.listrow.ListRow
import id.kongstudio.cafe.ui.component.moneyfield.MoneyField
import id.kongstudio.cafe.ui.component.secondarybutton.ButtonTone
import id.kongstudio.cafe.ui.component.secondarybutton.SecondaryButton
import id.kongstudio.cafe.ui.component.textfield.AppTextField
import id.kongstudio.cafe.ui.theme.AppTheme
import org.jetbrains.compose.resources.stringResource

// Sama dengan batas kolom di server.
private const val ExternalRefMaxLength = 40
private const val ReasonMaxLength = 255

// Daftar menu dipersempit lewat pencarian supaya lembar tidak menggambar seluruh katalog.
private const val MenuMatchLimit = 8

@Composable
internal fun OnlineSaleFormSheet(
    sources: List<OnlineSource>,
    menu: List<CashierItem>,
    state: OnlineSalesUiState,
    onSave: (OrderDraft, Long) -> Unit,
    onDismiss: () -> Unit,
) {
    val cart = remember { CartState() }
    val clientId = remember { newClientId() }
    var source by remember { mutableStateOf(sources.singleOrNull()) }
    var externalRef by remember { mutableStateOf("") }
    var received by remember { mutableStateOf<Long?>(null) }
    var search by remember { mutableStateOf("") }
    var choosing by remember { mutableStateOf<CashierItem?>(null) }
    var noting by remember { mutableStateOf<String?>(null) }

    val catalog = remember(menu) { menu.associateBy { it.id } }
    val lines = cart.lines(catalog)
    val chosen = source
    val amount = received
    val valid = chosen != null && lines.isNotEmpty() && amount != null && amount > 0 &&
        (!chosen.needsExternalRef || externalRef.isNotBlank())

    FormSheet(
        title = stringResource(Res.string.online_record),
        submitLabel = stringResource(Res.string.online_save),
        onSubmit = {
            if (valid && chosen != null && amount != null) {
                val online = OnlineDraft(chosen.id, externalRef.trim().ifEmpty { null }, amount)
                onSave(
                    OrderDraft(
                        takeAway = true,
                        customerName = null,
                        tableNo = null,
                        paymentCode = "",
                        cashReceived = null,
                        entries = cart.entries(),
                        online = online,
                        clientId = clientId,
                    ),
                    amount,
                )
            }
        },
        onDismiss = onDismiss,
        submitting = state.submitting,
        loadingOnSubmit = true,
        canSubmit = valid,
        error = state.actionFailure?.let { failureText(it) },
        invalidMessage = stringResource(Res.string.online_invalid),
    ) {
        ChoiceFlow(
            label = stringResource(Res.string.online_source),
            options = sources.map { it.label },
            selectedIndex = sources.indexOfFirst { it.id == chosen?.id }.takeIf { it >= 0 },
            onSelect = { source = sources[it] },
        )
        AppTextField(
            value = externalRef,
            onValueChange = { externalRef = it.take(ExternalRefMaxLength) },
            label = stringResource(if (chosen?.needsExternalRef == false) Res.string.online_ref_optional else Res.string.online_ref),
        )
        if (lines.isNotEmpty()) {
            AppText(text = stringResource(Res.string.online_picked), role = TextRole.Subtitle)
            lines.forEach { line ->
                CartLineRow(
                    line = line,
                    onIncrease = { cart.increase(line.key) },
                    onDecrease = { cart.decrease(line.key) },
                    onEditNote = { noting = line.key },
                )
            }
        }
        AppTextField(value = search, onValueChange = { search = it }, label = stringResource(Res.string.online_menu_search))
        menu.filter { it.name.contains(search.trim(), ignoreCase = true) }.take(MenuMatchLimit).forEach { item ->
            ListRow(
                title = item.name,
                detail = formatRupiah(item.price),
                footnote = stringResource(Res.string.online_menu_add),
                onClick = { if (item.needsChoice) choosing = item else cart.add(item) },
            )
        }
        MoneyField(amount = received, onAmountChange = { received = it }, label = stringResource(Res.string.online_received))
        AppText(
            text = stringResource(Res.string.online_received_hint, sources.joinToString("/") { it.label }),
            role = TextRole.Caption,
            color = AppTheme.colors.contentMuted,
        )
    }

    choosing?.let { item ->
        VariantSheet(
            item = item,
            onDismiss = { choosing = null },
            onConfirm = { variantIds, extras, note ->
                cart.add(item, variantIds, extras, note)
                choosing = null
            },
        )
    }
    lines.firstOrNull { it.key == noting }?.let { line ->
        LineNoteSheet(
            title = line.item.name,
            note = line.note.orEmpty(),
            onDismiss = { noting = null },
            onSave = {
                cart.setNote(line.key, it)
                noting = null
            },
        )
    }
}

@Composable
internal fun OnlineSaleDetailSheet(
    sale: OnlineSaleRow,
    state: OnlineSalesUiState,
    onCancelSale: (String) -> Unit,
    onDismiss: () -> Unit,
) {
    var cancelling by remember { mutableStateOf(false) }
    var reason by remember { mutableStateOf("") }

    if (cancelling) {
        FormSheet(
            title = stringResource(Res.string.online_cancel),
            submitLabel = stringResource(Res.string.online_cancel_confirm),
            onSubmit = { onCancelSale(reason.trim()) },
            onDismiss = { cancelling = false },
            submitting = state.submitting,
            loadingOnSubmit = true,
            canSubmit = reason.isNotBlank(),
            error = state.actionFailure?.let { failureText(it) },
            invalidMessage = stringResource(Res.string.online_cancel_reason),
        ) {
            AppTextField(value = reason, onValueChange = { reason = it.take(ReasonMaxLength) }, label = stringResource(Res.string.online_cancel_reason))
        }
        return
    }

    AppBottomSheet(title = stringResource(Res.string.online_detail), onDismiss = onDismiss) {
        DetailRow(label = stringResource(Res.string.online_source), value = sale.source)
        sale.externalRef?.let { DetailRow(label = stringResource(Res.string.online_ref), value = it) }
        DateTimeFormat.clock(sale.createdAt)?.let { DetailRow(label = stringResource(Res.string.online_time), value = it) }
        DetailRow(label = stringResource(Res.string.online_menu), value = sale.menu.joinToString("\n"))
        DetailRow(label = stringResource(Res.string.online_received), value = formatRupiah(sale.received))
        sale.voidReason?.let { DetailRow(label = stringResource(Res.string.online_cancel_reason), value = it) }
        if (!sale.voided && sale.mine) {
            SecondaryButton(text = stringResource(Res.string.online_cancel), onClick = { cancelling = true }, tone = ButtonTone.Danger)
        }
        if (!sale.voided && !sale.mine) {
            AppText(text = stringResource(Res.string.online_cancel_others), role = TextRole.Caption)
        }
    }
}
