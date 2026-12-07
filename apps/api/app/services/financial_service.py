from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

CENTS = Decimal("0.01")


def _q(v: Decimal) -> Decimal:
    return v.quantize(CENTS, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class LineCalc:
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal

    @property
    def subtotal(self) -> Decimal:
        return _q(self.quantity * self.unit_price)

    @property
    def tax(self) -> Decimal:
        return _q(self.subtotal * self.tax_rate)

    @property
    def total(self) -> Decimal:
        return _q(self.subtotal + self.tax)


@dataclass(frozen=True)
class QuotationCalc:
    subtotal: Decimal
    tax_total: Decimal
    grand_total: Decimal


def calculate_quotation(lines: list[LineCalc], shipping: Decimal = Decimal("0")) -> QuotationCalc:
    subtotal = sum((line.subtotal for line in lines), start=Decimal("0"))
    tax = sum((line.tax for line in lines), start=Decimal("0"))
    grand = subtotal + tax + _q(shipping)
    return QuotationCalc(_q(subtotal), _q(tax), _q(grand))
