import hashlib
import hmac
import json
import os

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models import Order
from backend.app.payments.registry import payment_registry
from backend.app.services.automation import automation_enabled, process_paid_order_fulfillment
from backend.app.services.payment_processing import verify_order_payment


router = APIRouter(
    prefix="/payments",
    tags=["Payments"],
)


class PaymentInitializeRequest(BaseModel):
    amount: float = Field(gt=0)
    customer_email: str = Field(min_length=3)
    gateway: str = "paystack"
    order_id: int | None = None


class PaymentVerifyRequest(BaseModel):
    gateway: str
    reference: str
    order_id: int


@router.post("/initialize")
def initialize_payment(
    request: PaymentInitializeRequest,
    db: Session = Depends(get_db),
):
    try:
        gateway = payment_registry.get(request.gateway)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        result = gateway.initialize_payment(
            amount=request.amount,
            customer_email=request.customer_email,
        )
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if request.order_id is not None:
        order = db.query(Order).filter(Order.id == request.order_id).first()
        if order is None:
            raise HTTPException(status_code=404, detail="Order not found")
        order.payment_reference = result.reference
        db.commit()

    return {
        "success": result.success,
        "reference": result.reference,
        "status": result.status,
        "amount": result.amount,
        "message": result.message,
        "authorization_url": result.authorization_url,
    }


@router.post("/verify")
def verify_payment(
    request: PaymentVerifyRequest,
    db: Session = Depends(get_db),
):
    try:
        order = verify_order_payment(
            db=db,
            order_id=request.order_id,
            gateway_name=request.gateway,
            reference=request.reference,
        )

        if order.payment_status == "paid" and automation_enabled():
            automation_result = process_paid_order_fulfillment(db, order.id)
            order = db.query(Order).filter(Order.id == order.id).first()
        else:
            automation_result = None

        return {
            "success": True,
            "order_id": order.id,
            "payment_status": order.payment_status,
            "payment_reference": order.payment_reference,
            "fulfillment_status": order.fulfillment_status,
            "automation": automation_result,
            "message": "Payment verified and order marked as paid.",
        }

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/webhook/paystack")
async def paystack_webhook(request: Request, db: Session = Depends(get_db)):
    secret_key = os.getenv("PAYSTACK_SECRET_KEY")
    if not secret_key:
        raise HTTPException(status_code=500, detail="Paystack secret key is not configured")

    raw_body = await request.body()
    signature = request.headers.get("x-paystack-signature", "")

    expected_signature = hmac.new(
        secret_key.encode("utf-8"),
        raw_body,
        hashlib.sha512,
    ).hexdigest()

    if not hmac.compare_digest(expected_signature, signature):
        raise HTTPException(status_code=401, detail="Invalid Paystack webhook signature")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="Invalid Paystack webhook payload") from exc

    event_name = payload.get("event")
    if event_name != "charge.success":
        return {"status": "ignored", "event": event_name or "unknown"}

    event_data = payload.get("data") or {}
    reference = event_data.get("reference")
    if not reference:
        raise HTTPException(status_code=400, detail="Paystack webhook is missing a transaction reference")

    order = db.query(Order).filter(Order.payment_reference == reference).first()
    if not order:
        return {"status": "ignored", "message": "No order found for this payment reference"}

    if order.payment_status == "paid" and order.payment_reference == reference:
        return {"status": "success", "message": "Payment already processed", "order_id": order.id}

    amount_in_kobo = event_data.get("amount")
    if amount_in_kobo is not None:
        amount_in_naira = float(amount_in_kobo) / 100
        if abs(float(order.total_amount) - amount_in_naira) > 0.01:
            raise HTTPException(status_code=400, detail="Webhook amount does not match order total")

    transaction_status = event_data.get("status")
    if transaction_status != "success":
        return {"status": "ignored", "message": "Webhook status was not successful"}

    order.payment_status = "paid"
    order.payment_reference = reference
    db.commit()
    db.refresh(order)

    if automation_enabled():
        process_paid_order_fulfillment(db, order.id)

    return {
        "status": "success",
        "event": event_name,
        "order_id": order.id,
        "payment_reference": order.payment_reference,
        "fulfillment_status": order.fulfillment_status,
    }
