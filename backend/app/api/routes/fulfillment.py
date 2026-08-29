from fastapi import APIRouter
from pydantic import BaseModel

from backend.app.fulfillment.engine import fulfillment_engine


router = APIRouter(
    prefix="/fulfillment",
    tags=["Fulfillment"],
)


class FulfillmentRequest(BaseModel):
    supplier_name: str
    supplier_product_id: str
    quantity: int
    customer_name: str
    shipping_address: str


@router.post("/test")
def test_fulfillment(request: FulfillmentRequest):

    result = fulfillment_engine.fulfill(
        supplier_name=request.supplier_name,
        supplier_product_id=request.supplier_product_id,
        quantity=request.quantity,
        customer_name=request.customer_name,
        shipping_address=request.shipping_address,
    )

    return {
        "success": result.success,
        "supplier_order_id": result.supplier_order_id,
        "status": result.status,
        "message": result.message,
    }
