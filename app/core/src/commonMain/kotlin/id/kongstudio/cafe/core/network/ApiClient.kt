package id.kongstudio.cafe.core.network

import io.ktor.client.HttpClient
import io.ktor.client.plugins.HttpResponseValidator
import io.ktor.http.HttpHeaders
import io.ktor.client.plugins.HttpTimeout
import io.ktor.client.plugins.contentnegotiation.ContentNegotiation
import io.ktor.client.plugins.defaultRequest
import io.ktor.client.plugins.sse.SSE
import io.ktor.client.request.header
import io.ktor.serialization.kotlinx.json.json
import kotlinx.serialization.json.Json

private const val ClientHeader = "X-App-Client"
private const val VersionHeader = "X-App-Version"
private const val ClientName = "apk"
private const val UpgradeRequired = 426
private const val DeviceLayoutHeader = "X-Device-Layout"
private const val DeviceStateHeader = "X-Device-State"
private const val DeviceUnpaired = "unpaired"
private const val BearerPrefix = "Bearer "

/** Setiap permintaan menyebut nama dan [appVersion] aplikasi; jawaban 426 diteruskan ke [onUpgradeRequired], pilihan tampilan perangkat (hanya pada jawaban untuk perangkat operasional) ke [onDeviceLayout], dan jawaban yang menyatakan token perangkat tidak berlaku lagi ke [onDeviceUnpaired] beserta token yang ditolak. */
fun createApiClient(
    appVersion: String,
    onUpgradeRequired: () -> Unit,
    onDeviceLayout: (String) -> Unit,
    onDeviceUnpaired: (rejectedToken: String?) -> Unit,
): HttpClient = HttpClient {
    install(ContentNegotiation) {
        json(Json { ignoreUnknownKeys = true })
    }
    install(SSE)
    install(HttpTimeout) {
        connectTimeoutMillis = 15_000
        requestTimeoutMillis = 30_000
    }
    defaultRequest {
        header(ClientHeader, ClientName)
        header(VersionHeader, appVersion)
    }
    HttpResponseValidator {
        validateResponse { response ->
            if (response.status.value == UpgradeRequired) onUpgradeRequired()
            response.headers[DeviceLayoutHeader]?.let(onDeviceLayout)
            if (response.headers[DeviceStateHeader] == DeviceUnpaired) {
                onDeviceUnpaired(response.call.request.headers[HttpHeaders.Authorization]?.removePrefix(BearerPrefix))
            }
        }
    }
}
