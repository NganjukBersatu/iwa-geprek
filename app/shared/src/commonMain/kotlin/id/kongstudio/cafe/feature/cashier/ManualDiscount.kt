package id.kongstudio.cafe.feature.cashier

/** Tujuan diskon; [code] dan [label] sama dengan `app.core.orders.manual_discount` di server. */
internal enum class DiscountPurpose(val code: String, val label: String) {
    Compliment("compliment", "Compliment"),
    Marketing("marketing", "Marketing"),
    StaffMeal("staff_meal", "Makan karyawan"),
    Other("other", "Lainnya"),
}

/** Potongan yang diketik kasir untuk satu pesanan; [value] persen 1..100 atau rupiah. */
internal data class ManualDiscount(val percent: Boolean, val value: Long, val purpose: DiscountPurpose, val note: String) {
    val name: String get() = "Diskon manual (${purpose.label})"

    /** Pembulatan sama dengan server: setengah ke genap untuk persen, rupiah dibatasi subtotal. */
    fun amountOf(subtotal: Long): Long = if (percent) percentOf(subtotal) else minOf(value, subtotal)

    private fun percentOf(subtotal: Long): Long {
        val scaled = subtotal * value
        val whole = scaled / 100
        val rest = scaled % 100
        val roundUp = rest > 50 || (rest == 50L && whole % 2 != 0L)
        return if (roundUp) whole + 1 else whole
    }
}

/** Potongan pesanan ini: diskon manual mengalahkan promo, karena satu pesanan hanya satu potongan. */
internal class Reduction(val promoId: String?, val name: String?, val amount: Long)

internal fun CashierUiState.reductionFor(lines: List<CartLine>, day: String): Reduction {
    manualDiscount?.let { return Reduction(null, it.name, it.amountOf(lines.sumOf { line -> line.subtotal })) }
    val promo = promoFor(lines, day)
    return Reduction(promo?.id, promo?.name, promo?.discountOf(lines, day) ?: 0)
}
