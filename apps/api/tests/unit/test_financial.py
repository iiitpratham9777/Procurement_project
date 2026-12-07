from decimal import Decimal

from app.services.financial_service import LineCalc, calculate_quotation


def test_simple_calc():
    r = calculate_quotation([LineCalc(Decimal("10"), Decimal("5.00"), Decimal("0.10"))])
    assert r.subtotal == Decimal("50.00")
    assert r.tax_total == Decimal("5.00")
    assert r.grand_total == Decimal("55.00")


def test_rounding_half_up():
    r = calculate_quotation([LineCalc(Decimal("3"), Decimal("0.335"), Decimal("0"))])
    assert r.subtotal == Decimal("1.01")  # 1.005 → 1.01


def test_multiple_lines_and_shipping():
    r = calculate_quotation(
        [
            LineCalc(Decimal("2"), Decimal("10.00"), Decimal("0.05")),
            LineCalc(Decimal("1"), Decimal("7.50"), Decimal("0.05")),
        ],
        shipping=Decimal("3.99"),
    )
    assert r.subtotal == Decimal("27.50")
    assert r.tax_total == Decimal("1.38")
    assert r.grand_total == Decimal("32.87")
