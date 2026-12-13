package id.kongstudio.cafe.ui.component.screenguide

import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.relocation.BringIntoViewRequester
import androidx.compose.foundation.relocation.bringIntoViewRequester
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import id.kongstudio.cafe.resources.Res
import id.kongstudio.cafe.resources.guide_close
import id.kongstudio.cafe.resources.guide_counter
import id.kongstudio.cafe.resources.guide_done
import id.kongstudio.cafe.resources.guide_next
import id.kongstudio.cafe.resources.guide_open
import id.kongstudio.cafe.ui.component.apptext.AppText
import id.kongstudio.cafe.ui.component.apptext.TextRole
import id.kongstudio.cafe.ui.component.button.PrimaryButton
import id.kongstudio.cafe.ui.component.secondarybutton.SecondaryButton
import id.kongstudio.cafe.ui.theme.AppTheme
import org.jetbrains.compose.resources.stringResource

/** Panduan di layar: satu bagian disorot sekaligus, urut sesuai [steps]. */
@Stable
internal class ScreenGuideState(start: Int?) {
    var current by mutableStateOf(start)
}

/** [autoStart] dipakai saat layar dibuka dari daftar panduan di Info Aplikasi. */
@Composable
internal fun rememberScreenGuide(autoStart: Boolean = false): ScreenGuideState = remember { ScreenGuideState(if (autoStart) 0 else null) }

/** Panduan yang bisa dimulai dari Info Aplikasi. */
internal enum class GuideTopic { DailyUse, CloseSession }

@Composable
internal fun ScreenGuideButton(guide: ScreenGuideState) {
    if (guide.current != null) return
    SecondaryButton(text = stringResource(Res.string.guide_open), onClick = { guide.current = 0 }, modifier = Modifier.fillMaxWidth())
}

/** Membungkus satu bagian layar; saat gilirannya, bagian itu diberi garis sorot dan penjelasan. */
@OptIn(ExperimentalFoundationApi::class)
@Composable
internal fun GuideSpot(
    guide: ScreenGuideState,
    step: Int,
    steps: Int,
    text: String,
    nextEnabled: Boolean = true,
    content: @Composable () -> Unit,
) {
    val active = guide.current == step
    val requester = remember { BringIntoViewRequester() }
    LaunchedEffect(active) { if (active) requester.bringIntoView() }
    val shape = RoundedCornerShape(12.dp)
    Column(
        verticalArrangement = Arrangement.spacedBy(AppTheme.spacing.md),
        modifier = Modifier
            .fillMaxWidth()
            .bringIntoViewRequester(requester)
            .then(if (active) Modifier.border(3.dp, AppTheme.colors.warning, shape).padding(AppTheme.spacing.md) else Modifier),
    ) {
        if (active) {
            Column(
                verticalArrangement = Arrangement.spacedBy(AppTheme.spacing.sm),
                modifier = Modifier.fillMaxWidth().background(AppTheme.colors.selected, shape).padding(AppTheme.spacing.md),
            ) {
                AppText(text = stringResource(Res.string.guide_counter, step + 1, steps), role = TextRole.Caption, color = AppTheme.colors.contentMuted)
                AppText(text = text, role = TextRole.Body)
                Row(horizontalArrangement = Arrangement.spacedBy(AppTheme.spacing.sm)) {
                    SecondaryButton(text = stringResource(Res.string.guide_close), onClick = { guide.current = null }, modifier = Modifier.weight(1f))
                    PrimaryButton(
                        text = stringResource(if (step + 1 == steps) Res.string.guide_done else Res.string.guide_next),
                        onClick = { guide.current = if (step + 1 == steps) null else step + 1 },
                        enabled = nextEnabled,
                        modifier = Modifier.weight(1f),
                    )
                }
            }
        }
        content()
    }
}
