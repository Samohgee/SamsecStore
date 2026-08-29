from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.api.schemas import ProductCreate, ProductResponse
from backend.app.core.database import get_db
from backend.app.models import Product


router = APIRouter(
    prefix="/products",
    tags=["Products"],
)


@router.post("/", response_model=ProductResponse)
def create_product(
    product_data: ProductCreate,
    db: Session = Depends(get_db),
):
    product = Product(
        name=product_data.name,
        description=product_data.description,
        selling_price=product_data.selling_price,
        supplier_cost=product_data.supplier_cost,
        shipping_cost=product_data.shipping_cost,
        supplier_id=product_data.supplier_id,
        supplier_product_id=product_data.supplier_product_id,
        supplier_url=product_data.supplier_url,
        image_url=product_data.image_url,
        stock=product_data.stock,
    )

    db.add(product)
    db.commit()
    db.refresh(product)

    return product


@router.get("/", response_model=list[ProductResponse])
def get_products(
    db: Session = Depends(get_db),
):
    return (
        db.query(Product)
        .filter(Product.active.is_(True))
        .all()
    )


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
):
    product = (
        db.query(Product)
        .filter(
            Product.id == product_id,
            Product.active.is_(True),
        )
        .first()
    )

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    return product
