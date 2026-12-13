package id.kongstudio.cafe.feature.sessions

import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import id.kongstudio.cafe.core.format.formatRupiah
import id.kongstudio.cafe.resources.Res
import id.kongstudio.cafe.resources.session_count_close
import id.kongstudio.cafe.resources.session_count_coin
import id.kongstudio.cafe.resources.session_count_hint
import id.kongstudio.cafe.resources.session_count_open
import id.kongstudio.cafe.ui.component.apptext.AppText
import id.kongstudio.cafe.ui.component.apptext.TextRole
import id.kongstudio.cafe.ui.component.moneyfield.MoneyField
import id.kongstudio.cafe.ui.component.secondarybutton.SecondaryButton
import id.kongstudio.cafe.ui.component.textfield.AppTextField
import id.kongstudio.cafe.ui.theme.AppTheme
import org.jetbrains.compose.resources.stringResource

private const val QuantityDigits = 5

/** Satu baris hitungan pecahan yang ikut disimpan bersama sesi. */
internal data class CountedNote(val value: Long, val coin: Boolean, val quantity: Long)

private class Denomination(val value: Long, val coin: Boolean = false)

/** Pecahan rupiah yang beredar; Rp1.000 ada sebagai kertas dan logam. */
private val Denominations = listOf(100_000L, 75_000L, 50_000L, 20_000L, 10_000L, 5_000L, 2_000L, 1_000L).map { Denomination(it) } +
    listOf(1_000L, 500L, 200L, 100L, 50L).map { Denomination(it, coin = true) }

/** Isian uang dengan penghitung lembaran: jumlah per pecahan dijumlahkan otomatis ke [amount]; mengetik nominal langsung mengosongkan hitungan. */
@Composable
internal fun CountedMoneyField(amount: Long?, onAmountChange: (Long?) -> Unit, label: String, onCountChange: (List<CountedNote>) -> Unit) {
    var counting by remember { mutableStateOf(false) }
    var typed by remember { mutableStateOf(emptyMap<Int, String>()) }
    MoneyField(
        amount = amount,
        onAmountChange = {
            typed = emptyMap()
            onCountChange(emptyList())
            onAmountChange(it)
        },
        label = label,
    )
    SecondaryButton(
        text = stringResource(if (counting) Res.string.session_count_close else Res.string.session_count_open),
        onClick = { counting = !counting },
        modifier = Modifier.fillMaxWidth(),
    )
    if (!counting) return
    AppText(text = stringResource(Res.string.session_count_hint), role = TextRole.Caption, color = AppTheme.colors.contentMuted)
    Denominations.forEachIndexed { index, denomination ->
        val text = typed[index].orEmpty()
        val face = formatRupiah(denomination.value)
        AppTextField(
            value = text,
            onValueChange = { next ->
                val digits = next.filter { it.isDigit() }.take(QuantityDigits)
                typed = if (digits.isEmpty()) typed - index else typed + (index to digits)
                onCountChange(
                    typed.entries.mapNotNull { (at, count) ->
                        val quantity = count.toLong()
                        if (quantity == 0L) null else CountedNote(Denominations[at].value, Denominations[at].coin, quantity)
                    },
                )
                onAmountChange(if (typed.isEmpty()) null else typed.entries.sumOf { Denominations[it.key].value * it.value.toLong() })
            },
            label = if (denomination.coin) stringResource(Res.string.session_count_coin, face) else face,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
            trailing = {
                AppText(
                    text = formatRupiah(denomination.value * (text.toLongOrNull() ?: 0L)),
                    role = TextRole.Label,
                    color = AppTheme.colors.contentMuted,
                    modifier = Modifier.padding(end = AppTheme.spacing.md),
                )
            },
        )
    }
}
