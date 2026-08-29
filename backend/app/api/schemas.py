from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    selling_price: float = Field(gt=0)
    supplier_cost: float = Field(ge=0)
    shipping_cost: float = Field(default=0, ge=0)
    supplier_id: int | None = None
    supplier_product_id: str | None = None
    supplier_url: str | None = None
    image_url: str | None = None
    stock: int = Field(default=0, ge=0)


class ProductResponse(ProductCreate):
    id: int
    active: bool
    model_config = ConfigDict(from_attributes=True)


class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=1, max_length=150)
    customer_email: str = Field(min_length=3, max_length=255)
    customer_phone: str = Field(min_length=5, max_length=50)
    shipping_address: str = Field(min_length=5)
    items: list[OrderItemCreate] = Field(min_length=1)
