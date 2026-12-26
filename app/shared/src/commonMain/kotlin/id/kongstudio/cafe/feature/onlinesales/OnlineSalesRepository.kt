package id.kongstudio.cafe.feature.onlinesales

import id.kongstudio.cafe.core.failure.isOffline
import id.kongstudio.cafe.core.time.ServerClock
import id.kongstudio.cafe.feature.admin.toMoney
import id.kongstudio.cafe.feature.cashier.CashierRepository
import id.kongstudio.cafe.feature.cashier.OrderDraft
import id.kongstudio.cafe.feature.cashier.PlacedOrder
import id.kongstudio.cafe.feature.devicesetup.DeviceResult
import id.kongstudio.cafe.feature.devicesetup.deviceCall
import id.kongstudio.cafe.feature.sessions.DeviceHeader
import id.kongstudio.cafe.offline.OfflineStore
import id.kongstudio.cafe.offline.userIdOf
import io.ktor.client.HttpClient
import io.ktor.client.request.header
import io.ktor.client.request.setBody
import io.ktor.client.statement.bodyAsText
import io.ktor.http.ContentType
import io.ktor.http.HttpMethod
import io.ktor.http.contentType
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonElement

private const val OnlineSalesPath = "/v2/operational/online-sales"
private const val OnlineSalesCacheKey = "online-sales"
private val OnlineJson = Json { ignoreUnknownKeys = true }

internal class OnlineSource(val id: String, val label: String, val needsExternalRef: Boolean)

internal class OnlineSaleRow(
    val id: String,
    val source: String,
    val externalRef: String?,
    val received: Long,
    val createdAt: String,
    val menu: List<String>,
    val voided: Boolean,
    val voidReason: String?,
    val mine: Boolean,
)

internal class OnlineSalesData(val sources: List<OnlineSource>, val sales: List<OnlineSaleRow>)

internal class OnlineSalesRepository(
    private val client: HttpClient,
    private val baseUrl: String,
    private val token: String,
    private val deviceToken: String,
    private val store: OfflineStore,
    private val orders: CashierRepository,
) {
    private val cacheKey = userIdOf(token)?.let { "$it:$OnlineSalesCacheKey" }

    /** Sumber dan penjualan sesi berjalan; hasil terakhir dipakai hanya bila server tidak terjangkau. */
    suspend fun load(): DeviceResult<OnlineSalesData> {
        val result = deviceCall(
            client = client,
            baseUrl = baseUrl,
            method = HttpMethod.Get,
            path = OnlineSalesPath,
            bearer = token,
            configure = { header(DeviceHeader, deviceToken) },
            parse = { response ->
                val raw = response.bodyAsText()
                raw to decode(raw)
            },
        )
        return when (result) {
            is DeviceResult.Ok -> {
                cacheKey?.let { key -> runCatching { store.putCache(key, result.value.first, ServerClock.nowEpochSeconds()) } }
                DeviceResult.Ok(result.value.second)
            }
            is DeviceResult.Failed -> {
                if (!result.failure.isOffline) return result
                val body = cacheKey?.let { runCatching { store.getCache(it) }.getOrNull() }?.body ?: return result
                runCatching<DeviceResult<OnlineSalesData>> { DeviceResult.Ok(decode(body)) }.getOrElse { result }
            }
        }
    }

    /** Lewat pesanan kasir yang sama, sehingga antrean offline dan kunci pencegah dobel ikut berlaku. */
    suspend fun record(draft: OrderDraft, received: Long): DeviceResult<PlacedOrder> = orders.submit(draft, received)

    suspend fun cancel(saleId: String, reason: String): DeviceResult<Unit> =
        deviceCall(
            client = client,
            baseUrl = baseUrl,
            method = HttpMethod.Post,
            path = "$OnlineSalesPath/$saleId/cancel",
            bearer = token,
            configure = {
                header(DeviceHeader, deviceToken)
                contentType(ContentType.Application.Json)
                setBody(CancelSaleDto(reason))
            },
            parse = {},
        )

    private fun decode(raw: String): OnlineSalesData {
        val dto = OnlineJson.decodeFromString(OnlineSalesDto.serializer(), raw)
        return OnlineSalesData(
            sources = dto.sources.map { OnlineSource(it.id, it.label, it.needsExternalRef) },
            sales = dto.sales.map { sale ->
                OnlineSaleRow(
                    id = sale.id,
                    source = sale.source,
                    externalRef = sale.externalRef,
                    received = sale.received.toMoney(),
                    createdAt = sale.createdAt,
                    menu = sale.items.map { "${it.qty}x ${it.name}" },
                    voided = sale.voided,
                    voidReason = sale.voidReason,
                    mine = sale.mine,
                )
            },
        )
    }
}

@Serializable
private class OnlineSalesDto(val sources: List<SourceDto>, val sales: List<SaleDto>)

@Serializable
private class SourceDto(val id: String, val label: String, @SerialName("needs_external_ref") val needsExternalRef: Boolean)

@Serializable
private class SaleDto(
    val id: String,
    val source: String,
    @SerialName("external_ref") val externalRef: String? = null,
    val received: JsonElement,
    @SerialName("created_at") val createdAt: String,
    val items: List<SaleItemDto>,
    val voided: Boolean,
    @SerialName("void_reason") val voidReason: String? = null,
    val mine: Boolean,
)

@Serializable
private class SaleItemDto(val name: String, val qty: Int)

@Serializable
private class CancelSaleDto(val reason: String)
