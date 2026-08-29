from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from backend.app.models import Order
from backend.app.payments.registry import payment_registry


def _money_to_decimal(value) -> Decimal:
    try:
        return Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("Invalid monetary value") from exc


def _money_matches(order_amount, payment_amount, tolerance: Decimal = Decimal("0.01")) -> bool:
    order_value = _money_to_decimal(order_amount)
    payment_value = _money_to_decimal(payment_amount)
    return abs(order_value - payment_value) <= tolerance


def verify_order_payment(
    db: Session,
    order_id: int,
    gateway_name: str,
    reference: str,
):
    order = (
        db.query(Order)
        .filter(Order.id == order_id)
        .first()
    )

    if not order:
        raise ValueError("Order not found")

    if not reference or not reference.strip():
        raise ValueError("Payment reference is required")

    if order.payment_status == "paid":
        if order.payment_reference == reference:
            return order
        raise ValueError("Order has already been paid")

    gateway = payment_registry.get(gateway_name)
    payment = gateway.verify_payment(reference)

    if not payment.success:
        raise ValueError("Payment verification failed")

    if payment.reference and payment.reference != reference:
        raise ValueError("Payment reference mismatch")

    if not _money_matches(order.total_amount, payment.amount):
        raise ValueError("Payment amount does not match order amount")

    order.payment_status = "paid"
    order.payment_reference = payment.reference or reference

    db.commit()
    db.refresh(order)

    return order
