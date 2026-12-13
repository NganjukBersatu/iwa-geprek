package id.kongstudio.cafe.feature.ingredientstock

import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import id.kongstudio.cafe.core.format.StockQuantity
import id.kongstudio.cafe.core.failure.AppFailure
import id.kongstudio.cafe.core.failure.failureText
import id.kongstudio.cafe.feature.devicesetup.DeviceResult
import id.kongstudio.cafe.resources.Res
import id.kongstudio.cafe.resources.stock_daily_already
import id.kongstudio.cafe.resources.guide_daily_pick
import id.kongstudio.cafe.resources.guide_daily_before
import id.kongstudio.cafe.resources.guide_daily_opened
import id.kongstudio.cafe.resources.guide_daily_left
import id.kongstudio.cafe.ui.component.screenguide.GuideSpot
import id.kongstudio.cafe.ui.component.screenguide.ScreenGuideButton
import id.kongstudio.cafe.ui.component.screenguide.rememberScreenGuide
import id.kongstudio.cafe.resources.stock_daily_left_before
import id.kongstudio.cafe.resources.stock_daily_left_today
import id.kongstudio.cafe.resources.stock_daily_opened
import id.kongstudio.cafe.resources.stock_daily_problem_count
import id.kongstudio.cafe.resources.stock_daily_problem_too_big
import id.kongstudio.cafe.resources.stock_daily_used
import id.kongstudio.cafe.resources.stock_field_ingredient
import id.kongstudio.cafe.resources.stock_field_note
import id.kongstudio.cafe.resources.stock_form_use
import id.kongstudio.cafe.resources.stock_pick_ingredient
import id.kongstudio.cafe.resources.stock_problem_ingredient
import id.kongstudio.cafe.resources.stock_save
import id.kongstudio.cafe.ui.component.apptext.AppText
import id.kongstudio.cafe.ui.component.apptext.TextRole
import id.kongstudio.cafe.ui.component.formsheet.FormSheet
import id.kongstudio.cafe.ui.component.pickerfield.PickerField
import id.kongstudio.cafe.ui.component.quantityfield.QuantityField
import id.kongstudio.cafe.ui.component.textfield.AppTextField
import id.kongstudio.cafe.ui.theme.AppTheme
import id.kongstudio.cafe.ui.theme.icon.AppIcons
import kotlin.math.roundToLong
import org.jetbrains.compose.resources.stringResource

private const val GuideSteps = 4

private enum class DailyProblem { Ingredient, Count, TooBig }

/** Isian harian satu bahan tidak langsung: sisa kemarin, yang dibuka hari ini, dan sisa hari ini. */
internal class DailyUseInput(val ingredientId: String, val opened: String, val remaining: String, val previous: String?, val note: String)

@Composable
internal fun DailyUseSheet(
    repository: IngredientStockRepository,
    submitting: Boolean,
    error: String?,
    onSubmit: (DailyUseInput) -> Unit,
    onDismiss: () -> Unit,
    autoGuide: Boolean = false,
) {
    var picked by remember { mutableStateOf<StockIngredient?>(null) }
    var picking by remember { mutableStateOf(false) }
    var day by remember { mutableStateOf<DailyUseState?>(null) }
    var previous by remember { mutableStateOf("") }
    var opened by remember { mutableStateOf("") }
    var remaining by remember { mutableStateOf("") }
    var note by remember { mutableStateOf("") }
    var problem by remember { mutableStateOf<DailyProblem?>(null) }
    var failed by remember { mutableStateOf<AppFailure?>(null) }

    LaunchedEffect(picked?.id) {
        day = null
        failed = null
        previous = ""
        opened = ""
        remaining = ""
        note = ""
        val chosen = picked ?: return@LaunchedEffect
        when (val result = repository.dailyUseState(chosen.id)) {
            is DeviceResult.Ok -> {
                day = result.value
                opened = result.value.opened?.let(StockQuantity::show).orEmpty()
                remaining = result.value.remaining?.let(StockQuantity::show).orEmpty()
                note = result.value.note.orEmpty()
            }
            is DeviceResult.Failed -> failed = result.failure
        }
    }
    val loadFailure = failed?.let { failureText(it) }
    val guide = rememberScreenGuide(autoGuide)
    // Panduan lanjut sendiri begitu bahan yang diminta langkah pertama sudah dipilih.
    LaunchedEffect(day) { if (day != null && guide.current == 0) guide.current = 1 }

    val unit = picked?.unit
    fun carried(): String? = day?.previous ?: if (previous.isBlank()) "0" else StockQuantity.parse(previous)
    // Dihitung dalam seperseribu supaya pecahan tidak meleset.
    fun thousandths(value: String): Long = (value.toDouble() * 1000).roundToLong()
    fun used(): Long? {
        val before = carried() ?: return null
        val taken = StockQuantity.parse(opened) ?: return null
        val left = StockQuantity.parse(remaining) ?: return null
        return thousandths(before) + thousandths(taken) - thousandths(left)
    }

    fun submit() {
        val chosen = picked
        val result = used()
        problem = when {
            chosen == null -> DailyProblem.Ingredient
            result == null -> DailyProblem.Count
            result < 0 -> DailyProblem.TooBig
            else -> null
        }
        if (problem != null || chosen == null || day == null) return
        onSubmit(
            DailyUseInput(
                ingredientId = chosen.id,
                opened = StockQuantity.parse(opened).orEmpty(),
                remaining = StockQuantity.parse(remaining).orEmpty(),
                // Dibaca saat disimpan: ::submit bisa memegang nilai komposisi lama.
                previous = if (day?.previous == null) StockQuantity.parse(previous) else null,
                note = note,
            ),
        )
    }

    val problemText = problem?.let {
        stringResource(
            when (it) {
                DailyProblem.Ingredient -> Res.string.stock_problem_ingredient
                DailyProblem.Count -> Res.string.stock_daily_problem_count
                DailyProblem.TooBig -> Res.string.stock_daily_problem_too_big
            },
        )
    }

    FormSheet(
        title = stringResource(Res.string.stock_form_use),
        submitLabel = stringResource(Res.string.stock_save),
        onSubmit = ::submit,
        onDismiss = onDismiss,
        submitting = submitting,
        error = problemText ?: error ?: loadFailure,
    ) {
        ScreenGuideButton(guide)
        GuideSpot(guide, 0, GuideSteps, stringResource(Res.string.guide_daily_pick), nextEnabled = day != null) {
            PickerField(
                label = stringResource(Res.string.stock_field_ingredient),
                valueText = picked?.name ?: stringResource(Res.string.stock_pick_ingredient),
                icon = AppIcons.KitchenTools,
                onClick = { picking = true },
            )
        }
        val state = day ?: return@FormSheet
        if (state.opened != null) {
            AppText(text = stringResource(Res.string.stock_daily_already), role = TextRole.Caption, color = AppTheme.colors.warning)
        }
        val before = state.previous
        GuideSpot(guide, 1, GuideSteps, stringResource(Res.string.guide_daily_before)) {
            if (before == null) {
                QuantityField(
                    value = previous,
                    onValueChange = {
                        previous = it
                        problem = null
                    },
                    label = stringResource(Res.string.stock_daily_left_before),
                    unit = unit,
                )
            } else {
                AppText(text = "${stringResource(Res.string.stock_daily_left_before)}: ${StockQuantity.withUnit(before, unit)}", role = TextRole.Label)
            }
        }
        GuideSpot(guide, 2, GuideSteps, stringResource(Res.string.guide_daily_opened)) {
            QuantityField(
                value = opened,
                onValueChange = {
                    opened = it
                    problem = null
                },
                label = stringResource(Res.string.stock_daily_opened),
                unit = unit,
            )
        }
        GuideSpot(guide, 3, GuideSteps, stringResource(Res.string.guide_daily_left)) {
            QuantityField(
                value = remaining,
                onValueChange = {
                    remaining = it
                    problem = null
                },
                label = stringResource(Res.string.stock_daily_left_today),
                unit = unit,
                isError = problem == DailyProblem.TooBig,
            )
            used()?.takeIf { it >= 0 }?.let {
                val amount = "${it / 1000}.${(it % 1000).toString().padStart(3, '0')}"
                AppText(text = stringResource(Res.string.stock_daily_used, StockQuantity.withUnit(amount, unit)), role = TextRole.Label, color = AppTheme.colors.primary)
            }
        }
        AppTextField(value = note, onValueChange = { note = it }, label = stringResource(Res.string.stock_field_note))
    }

    if (picking) {
        IngredientPicker(
            repository = repository,
            onPicked = {
                picked = it
                picking = false
                problem = null
            },
            onDismiss = { picking = false },
            indirectOnly = true,
        )
    }
}
