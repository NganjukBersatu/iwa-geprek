package id.kongstudio.cafe.feature.cashier

import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.text.input.KeyboardType
import id.kongstudio.cafe.core.format.formatRupiah
import id.kongstudio.cafe.resources.Res
import id.kongstudio.cafe.resources.discount_amount
import id.kongstudio.cafe.resources.discount_apply
import id.kongstudio.cafe.resources.discount_invalid
import id.kongstudio.cafe.resources.discount_kind
import id.kongstudio.cafe.resources.discount_kind_amount
import id.kongstudio.cafe.resources.discount_kind_percent
import id.kongstudio.cafe.resources.discount_note
import id.kongstudio.cafe.resources.discount_percent
import id.kongstudio.cafe.resources.discount_purpose
import id.kongstudio.cafe.resources.discount_title
import id.kongstudio.cafe.resources.discount_total_after
import id.kongstudio.cafe.ui.component.apptext.AppText
import id.kongstudio.cafe.ui.component.apptext.TextRole
import id.kongstudio.cafe.ui.component.choiceflow.ChoiceFlow
import id.kongstudio.cafe.ui.component.formsheet.FormSheet
import id.kongstudio.cafe.ui.component.moneyfield.MoneyField
import id.kongstudio.cafe.ui.component.textfield.AppTextField
import org.jetbrains.compose.resources.stringResource

// Sama dengan batas catatan diskon di server.
private const val DiscountNoteMaxLength = 255

@Composable
internal fun DiscountSheet(
    current: ManualDiscount?,
    subtotal: Long,
    onApply: (ManualDiscount) -> Unit,
    onDismiss: () -> Unit,
) {
    var percent by remember { mutableStateOf(current?.percent ?: true) }
    var value by remember { mutableStateOf(current?.value) }
    var purpose by remember { mutableStateOf(current?.purpose) }
    var note by remember { mutableStateOf(current?.note.orEmpty()) }

    val typed = value
    val chosenPurpose = purpose
    val valid = typed != null && typed > 0 && (!percent || typed <= 100) && chosenPurpose != null && note.isNotBlank()
    val draft = if (valid && typed != null && chosenPurpose != null) ManualDiscount(percent, typed, chosenPurpose, note.trim()) else null

    FormSheet(
        title = stringResource(Res.string.discount_title),
        submitLabel = stringResource(Res.string.discount_apply),
        onSubmit = { draft?.let(onApply) },
        onDismiss = onDismiss,
        canSubmit = draft != null,
        invalidMessage = stringResource(Res.string.discount_invalid),
    ) {
        ChoiceFlow(
            label = stringResource(Res.string.discount_kind),
            options = listOf(stringResource(Res.string.discount_kind_percent), stringResource(Res.string.discount_kind_amount)),
            selectedIndex = if (percent) 0 else 1,
            onSelect = {
                percent = it == 0
                value = null
            },
        )
        if (percent) {
            AppTextField(
                value = value?.toString().orEmpty(),
                onValueChange = { entered -> value = entered.filter(Char::isDigit).take(3).toLongOrNull() },
                label = stringResource(Res.string.discount_percent),
                isError = (value ?: 1) !in 1..100,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
            )
        } else {
            MoneyField(amount = value, onAmountChange = { value = it }, label = stringResource(Res.string.discount_amount))
        }
        ChoiceFlow(
            label = stringResource(Res.string.discount_purpose),
            options = DiscountPurpose.entries.map { it.label },
            selectedIndex = purpose?.ordinal,
            onSelect = { purpose = DiscountPurpose.entries[it] },
        )
        AppTextField(value = note, onValueChange = { note = it.take(DiscountNoteMaxLength) }, label = stringResource(Res.string.discount_note))
        draft?.let {
            AppText(text = stringResource(Res.string.discount_total_after, formatRupiah(subtotal - it.amountOf(subtotal))), role = TextRole.Subtitle)
        }
    }
}
