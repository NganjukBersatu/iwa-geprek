package id.kongstudio.cafe.feature.onlinesales

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import id.kongstudio.cafe.core.failure.AppFailure
import id.kongstudio.cafe.feature.cashier.OrderDraft
import id.kongstudio.cafe.feature.devicesetup.DeviceResult
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

internal data class OnlineSalesUiState(
    val loading: Boolean = true,
    val data: OnlineSalesData? = null,
    val failure: AppFailure? = null,
    val submitting: Boolean = false,
    val actionFailure: AppFailure? = null,
    /** Penjualan terakhir masih menunggu di antrean offline. */
    val queued: Boolean = false,
)

internal class OnlineSalesViewModel(
    private val repository: OnlineSalesRepository,
    private val onUnauthorized: () -> Unit,
) : ViewModel() {
    private val _state = MutableStateFlow(OnlineSalesUiState())
    val state: StateFlow<OnlineSalesUiState> = _state.asStateFlow()

    fun load() {
        _state.update { it.copy(loading = true, failure = null) }
        viewModelScope.launch {
            when (val result = repository.load()) {
                is DeviceResult.Ok -> _state.update { it.copy(loading = false, data = result.value) }
                is DeviceResult.Failed -> {
                    if (expired(result.failure)) return@launch
                    _state.update { it.copy(loading = false, failure = result.failure) }
                }
            }
        }
    }

    fun record(draft: OrderDraft, received: Long, onDone: () -> Unit) = act(onDone) {
        when (val result = repository.record(draft, received)) {
            is DeviceResult.Ok -> {
                _state.update { it.copy(queued = result.value.queued) }
                null
            }
            is DeviceResult.Failed -> result.failure
        }
    }

    fun cancel(saleId: String, reason: String, onDone: () -> Unit) = act(onDone) {
        (repository.cancel(saleId, reason) as? DeviceResult.Failed)?.failure
    }

    fun clearActionFailure() = _state.update { it.copy(actionFailure = null) }

    // Satu aksi pada satu waktu, sehingga ketukan ganda tidak mengirim dua kali.
    private fun act(onDone: () -> Unit, call: suspend () -> AppFailure?) {
        if (_state.value.submitting) return
        _state.update { it.copy(submitting = true, actionFailure = null) }
        viewModelScope.launch {
            val failure = call()
            if (failure != null && expired(failure)) return@launch
            _state.update { it.copy(submitting = false, actionFailure = failure) }
            if (failure == null) {
                onDone()
                load()
            }
        }
    }

    private fun expired(failure: AppFailure): Boolean {
        if (failure != AppFailure.Unauthorized) return false
        onUnauthorized()
        return true
    }
}
