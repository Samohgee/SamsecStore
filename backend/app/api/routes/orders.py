from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.api.schemas import OrderCreate
from backend.app.core.database import get_db
from backend.app.services.orders import create_order


router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
)


@router.post("/")
def create_new_order(
    order_data: OrderCreate,
    db: Session = Depends(get_db),
):

    try:

        order = create_order(
            db=db,
            customer_name=order_data.customer_name,
            customer_email=order_data.customer_email,
            customer_phone=order_data.customer_phone,
            shipping_address=order_data.shipping_address,
            items=[
                {
                    "product_id": item.product_id,
                    "quantity": item.quantity,
                }
                for item in order_data.items
            ],
        )

        return {
            "order_id": order.id,
            "total_amount": order.total_amount,
            "payment_status": order.payment_status,
            "fulfillment_status": order.fulfillment_status,
        }

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )


@router.get("/{order_id}/status")
def get_order_status(order_id: int, db: Session = Depends(get_db)):
    from backend.app.models import Order

    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return {
        "order_id": order.id,
        "payment_status": order.payment_status,
        "fulfillment_status": order.fulfillment_status,
        "tracking_number": order.tracking_number,
        "supplier_order_id": order.supplier_order_id,
    }
