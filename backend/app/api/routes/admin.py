import hashlib
import hmac
import os
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.fulfillment.engine import fulfillment_engine
from backend.app.models import Order, OrderItem, Product
from backend.app.services.automation import automation_enabled
from backend.app.services.profit import calculate_profit


router = APIRouter(prefix="/admin", tags=["Admin"])


def _admin_username() -> str:
    return os.getenv("ADMIN_USERNAME", "admin")


def _admin_password_hash(password: str) -> str:
    salt = os.getenv("ADMIN_PASSWORD_SALT", "samsecstore-admin-salt").encode("utf-8")
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000).hex()


def _get_expected_admin_token() -> str:
    secret = os.getenv("ADMIN_SECRET_KEY", "samsecstore-admin-secret")
    username = _admin_username()
    return hmac.new(secret.encode("utf-8"), username.encode("utf-8"), hashlib.sha256).hexdigest()


def _verify_admin_credentials(username: str, password: str) -> bool:
    if username != _admin_username():
        return False

    configured_hash = os.getenv("ADMIN_PASSWORD_HASH")
    if configured_hash:
        return hmac.compare_digest(configured_hash, _admin_password_hash(password))

    fallback_password = os.getenv("ADMIN_PASSWORD", "admin123")
    return hmac.compare_digest(_admin_password_hash(fallback_password), _admin_password_hash(password))


def require_admin_auth(authorization: str | None = Header(default=None)) -> dict[str, str]:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin authentication required")

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authorization header")

    expected_token = _get_expected_admin_token()
    if not hmac.compare_digest(token, expected_token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin token")

    return {"username": _admin_username()}


class AdminLoginRequest(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class ProductUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    selling_price: float | None = Field(default=None, gt=0)
    supplier_cost: float | None = Field(default=None, ge=0)
    shipping_cost: float | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
    active: bool | None = None
    supplier_id: int | None = None
    supplier_product_id: str | None = None
    supplier_url: str | None = None
    image_url: str | None = None


class FulfillmentUpdateRequest(BaseModel):
    fulfillment_status: str = Field(...)


class OrderStatusUpdateRequest(BaseModel):
    payment_status: str | None = None
    fulfillment_status: str | None = None
    tracking_number: str | None = None
    supplier_order_id: str | None = None
    supplier_name: str | None = None


@router.post("/login")
def admin_login(payload: AdminLoginRequest):
    if not _verify_admin_credentials(payload.username, payload.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin credentials")

    return {
        "success": True,
        "token": _get_expected_admin_token(),
        "token_type": "bearer",
        "username": _admin_username(),
    }


@router.get("/dashboard")
def admin_dashboard(db: Session = Depends(get_db), _: dict[str, str] = Depends(require_admin_auth)):
    total_orders = db.query(Order).count()
    paid_orders = db.query(Order).filter(Order.payment_status == "paid").count()
    pending_payments = db.query(Order).filter(Order.payment_status == "pending").count()
    pending_fulfillment = db.query(Order).filter(Order.fulfillment_status == "pending").count()
    processing_orders = db.query(Order).filter(Order.fulfillment_status == "processing").count()
    shipped_orders = db.query(Order).filter(Order.fulfillment_status == "shipped").count()
    completed_orders = db.query(Order).filter(Order.fulfillment_status == "delivered").count()
    failed_fulfillment = db.query(Order).filter(Order.fulfillment_status == "failed").count()

    total_revenue = db.query(func.coalesce(func.sum(Order.total_amount), 0)).filter(Order.payment_status == "paid").scalar() or 0
    product_profit = (
        db.query(func.coalesce(func.sum(OrderItem.selling_price - OrderItem.supplier_cost - OrderItem.shipping_cost), 0))
        .filter(OrderItem.order_id.in_(db.query(Order.id).filter(Order.payment_status == "paid")))
        .scalar()
        or 0
    )

    recent_orders = (
        db.query(Order)
        .order_by(Order.id.desc())
        .limit(10)
        .all()
    )

    recent_activity = []
    for order in recent_orders:
        recent_activity.append(
            {
                "order_id": order.id,
                "customer_id": order.customer_id,
                "payment_status": order.payment_status,
                "fulfillment_status": order.fulfillment_status,
                "total_amount": order.total_amount,
                "payment_reference": order.payment_reference,
            }
        )

    return {
        "total_orders": total_orders,
        "paid_orders": paid_orders,
        "pending_payments": pending_payments,
        "pending_fulfillment": pending_fulfillment,
        "processing_orders": processing_orders,
        "shipped_orders": shipped_orders,
        "completed_orders": completed_orders,
        "failed_fulfillment": failed_fulfillment,
        "total_revenue": total_revenue,
        "estimated_profit": product_profit,
        "automation_enabled": automation_enabled(),
        "automation_status": "ON" if automation_enabled() else "OFF",
        "recent_orders": [
            {
                "id": order.id,
                "customer_id": order.customer_id,
                "total_amount": order.total_amount,
                "payment_status": order.payment_status,
                "fulfillment_status": order.fulfillment_status,
                "payment_reference": order.payment_reference,
            }
            for order in recent_orders
        ],
        "recent_activity": recent_activity,
    }


@router.get("/products")
def list_admin_products(db: Session = Depends(get_db), _: dict[str, str] = Depends(require_admin_auth)):
    products = db.query(Product).order_by(Product.id.desc()).all()
    return [
        {
            "id": product.id,
            "name": product.name,
            "description": product.description,
            "selling_price": product.selling_price,
            "supplier_cost": product.supplier_cost,
            "shipping_cost": product.shipping_cost,
            "stock": product.stock,
            "active": product.active,
            "supplier_id": product.supplier_id,
            "supplier_product_id": product.supplier_product_id,
            "supplier_url": product.supplier_url,
            "image_url": product.image_url,
            "estimated_profit": calculate_profit(
                product.selling_price,
                product.supplier_cost,
                product.shipping_cost,
            )["profit"],
        }
        for product in products
    ]


@router.post("/products")
def create_admin_product(payload: dict[str, Any], db: Session = Depends(get_db), _: dict[str, str] = Depends(require_admin_auth)):
    required = ["name", "selling_price", "supplier_cost", "shipping_cost", "supplier_id"]
    missing = [field for field in required if field not in payload]
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required fields: {', '.join(missing)}")

    if payload["selling_price"] <= 0:
        raise HTTPException(status_code=400, detail="selling_price must be greater than zero")
    if payload["supplier_cost"] < 0:
        raise HTTPException(status_code=400, detail="supplier_cost must be greater than or equal to zero")
    if payload["shipping_cost"] < 0:
        raise HTTPException(status_code=400, detail="shipping_cost must be greater than or equal to zero")
    if payload.get("stock", 0) < 0:
        raise HTTPException(status_code=400, detail="stock must be greater than or equal to zero")

    product = Product(
        name=payload["name"],
        description=payload.get("description"),
        selling_price=float(payload["selling_price"]),
        supplier_cost=float(payload["supplier_cost"]),
        shipping_cost=float(payload["shipping_cost"]),
        supplier_id=int(payload["supplier_id"]),
        supplier_product_id=payload.get("supplier_product_id"),
        supplier_url=payload.get("supplier_url"),
        image_url=payload.get("image_url"),
        stock=int(payload.get("stock", 0)),
        active=bool(payload.get("active", True)),
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.put("/products/{product_id}")
def update_admin_product(product_id: int, payload: ProductUpdateRequest, db: Session = Depends(get_db), _: dict[str, str] = Depends(require_admin_auth)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        if value is None:
            continue
        if field in {"selling_price", "supplier_cost", "shipping_cost"} and value < 0:
            raise HTTPException(status_code=400, detail=f"{field} must be greater than or equal to zero")
        if field == "selling_price" and value <= 0:
            raise HTTPException(status_code=400, detail="selling_price must be greater than zero")
        if field == "stock" and value < 0:
            raise HTTPException(status_code=400, detail="stock must be greater than or equal to zero")
        setattr(product, field, value)

    db.commit()
    db.refresh(product)
    return product


@router.delete("/products/{product_id}")
def deactivate_admin_product(product_id: int, db: Session = Depends(get_db), _: dict[str, str] = Depends(require_admin_auth)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    product.active = False
    db.commit()
    return {"success": True, "product_id": product.id, "active": product.active}


@router.get("/orders")
def list_admin_orders(db: Session = Depends(get_db), _: dict[str, str] = Depends(require_admin_auth)):
    orders = db.query(Order).order_by(Order.id.desc()).all()
    return [
        {
            "id": order.id,
            "customer_id": order.customer_id,
            "total_amount": order.total_amount,
            "payment_status": order.payment_status,
            "fulfillment_status": order.fulfillment_status,
            "payment_reference": order.payment_reference,
            "supplier_order_id": order.supplier_order_id,
            "supplier_name": order.supplier_name,
            "tracking_number": order.tracking_number,
        }
        for order in orders
    ]


@router.get("/orders/{order_id}")
def get_admin_order(order_id: int, db: Session = Depends(get_db), _: dict[str, str] = Depends(require_admin_auth)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()
    return {
        "id": order.id,
        "customer_id": order.customer_id,
        "customer": {
            "id": order.customer.id,
            "name": order.customer.name,
            "email": order.customer.email,
            "phone": order.customer.phone,
            "address": order.customer.address,
        },
        "total_amount": order.total_amount,
        "payment_status": order.payment_status,
        "fulfillment_status": order.fulfillment_status,
        "payment_reference": order.payment_reference,
        "tracking_number": order.tracking_number,
        "supplier_order_id": order.supplier_order_id,
        "supplier_name": order.supplier_name,
        "items": [
            {
                "id": item.id,
                "product_id": item.product_id,
                "quantity": item.quantity,
                "selling_price": item.selling_price,
                "supplier_cost": item.supplier_cost,
                "shipping_cost": item.shipping_cost,
            }
            for item in items
        ],
    }


@router.patch("/orders/{order_id}")
def update_admin_order(order_id: int, payload: OrderStatusUpdateRequest, db: Session = Depends(get_db), _: dict[str, str] = Depends(require_admin_auth)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if payload.payment_status is not None:
        order.payment_status = payload.payment_status
    if payload.fulfillment_status is not None:
        valid_statuses = {"pending", "processing", "ordered", "shipped", "delivered", "cancelled", "failed"}
        if payload.fulfillment_status not in valid_statuses:
            raise HTTPException(status_code=400, detail="Invalid fulfillment status")
        order.fulfillment_status = payload.fulfillment_status
    if payload.tracking_number is not None:
        order.tracking_number = payload.tracking_number
    if payload.supplier_order_id is not None:
        order.supplier_order_id = payload.supplier_order_id
    if payload.supplier_name is not None:
        order.supplier_name = payload.supplier_name

    db.commit()
    db.refresh(order)
    return {"success": True, "order_id": order.id, "payment_status": order.payment_status, "fulfillment_status": order.fulfillment_status, "tracking_number": order.tracking_number, "supplier_order_id": order.supplier_order_id, "supplier_name": order.supplier_name}


@router.post("/orders/{order_id}/fulfill")
def trigger_admin_fulfillment(order_id: int, db: Session = Depends(get_db), _: dict[str, str] = Depends(require_admin_auth)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.payment_status != "paid":
        raise HTTPException(status_code=400, detail="Order must be paid before fulfillment.")

    if order.fulfillment_status == "delivered" and order.supplier_order_id:
        return {
            "success": True,
            "status": order.fulfillment_status,
            "supplier_order_id": order.supplier_order_id,
            "message": "Order already fulfilled.",
        }

    result = fulfillment_engine.process_order(db, order)
    return {
        "success": result.success,
        "status": result.status,
        "supplier_order_id": result.supplier_order_id,
        "message": result.message,
    }
