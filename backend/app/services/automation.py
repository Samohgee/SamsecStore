from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.app.fulfillment.engine import fulfillment_engine
from backend.app.models import Order


def automation_enabled() -> bool:
    import os

    value = os.getenv("AUTOMATION_ENABLED", "true").strip().lower()
    return value not in {"0", "false", "off", "no"}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def process_paid_order_fulfillment(db: Session, order_id: int) -> dict:
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise ValueError("Order not found")

    if order.payment_status != "paid":
        return {
            "status": "skipped",
            "message": "Order is not paid and does not require fulfillment automation.",
            "order_id": order.id,
            "payment_status": order.payment_status,
            "fulfillment_status": order.fulfillment_status,
            "supplier_order_id": order.supplier_order_id,
        }

    if order.fulfillment_status == "delivered" and order.supplier_order_id:
        return {
            "status": order.fulfillment_status,
            "message": "Order already fulfilled.",
            "order_id": order.id,
            "payment_status": order.payment_status,
            "fulfillment_status": order.fulfillment_status,
            "supplier_order_id": order.supplier_order_id,
            "tracking_number": order.tracking_number,
        }

    if order.supplier_order_id:
        return {
            "status": order.fulfillment_status or "processing",
            "message": "Existing supplier order reused.",
            "order_id": order.id,
            "payment_status": order.payment_status,
            "fulfillment_status": order.fulfillment_status,
            "supplier_order_id": order.supplier_order_id,
            "tracking_number": order.tracking_number,
        }

    order.automation_status = "processing"
    order.automation_started_at = _utc_now()
    order.automation_error = None
    order.fulfillment_status = "processing"
    db.flush()

    result = fulfillment_engine.process_order(db, order)

    if result.success:
        order.automation_status = "completed"
        order.fulfillment_status = result.status if result.status else order.fulfillment_status
        order.automation_error = None
        order.automation_completed_at = _utc_now()
        db.commit()
        db.refresh(order)
        return {
            "status": order.fulfillment_status or result.status,
            "message": result.message,
            "order_id": order.id,
            "payment_status": order.payment_status,
            "fulfillment_status": order.fulfillment_status,
            "supplier_order_id": order.supplier_order_id,
            "tracking_number": order.tracking_number,
            "automation_status": order.automation_status,
        }

    order.automation_status = "failed"
    order.fulfillment_status = "failed"
    order.automation_error = result.message
    order.automation_completed_at = _utc_now()
    db.commit()
    return {
        "status": "failed",
        "message": result.message,
        "order_id": order.id,
        "payment_status": order.payment_status,
        "fulfillment_status": order.fulfillment_status,
        "supplier_order_id": order.supplier_order_id,
        "automation_status": order.automation_status,
    }
