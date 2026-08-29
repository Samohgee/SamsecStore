from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from backend.app.core.database import Base


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    email = Column(String(255), nullable=False, index=True)
    phone = Column(String(50), nullable=False)
    address = Column(Text, nullable=False)

    orders = relationship("Order", back_populates="customer")


class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    supplier_type = Column(String(50), nullable=False)
    enabled = Column(Boolean, default=True)

    products = relationship("Product", back_populates="supplier")


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    selling_price = Column(Float, nullable=False)
    supplier_cost = Column(Float, nullable=False)
    shipping_cost = Column(Float, default=0)
    supplier_product_id = Column(String(255))
    supplier_url = Column(Text)
    image_url = Column(Text)
    stock = Column(Integer, default=0)
    active = Column(Boolean, default=True)

    supplier_id = Column(Integer, ForeignKey("suppliers.id"))
    supplier = relationship("Supplier", back_populates="products")

    order_items = relationship("OrderItem", back_populates="product")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)

    total_amount = Column(Float, nullable=False)
    payment_status = Column(String(50), default="pending")
    fulfillment_status = Column(String(50), default="pending")
    automation_status = Column(String(50), default="pending")
    tracking_number = Column(String(255))
    payment_reference = Column(String(255), unique=True)
    supplier_order_id = Column(String(255), nullable=True)
    supplier_name = Column(String(100), nullable=True)
    automation_error = Column(Text, nullable=True)
    automation_started_at = Column(DateTime, nullable=True)
    automation_completed_at = Column(DateTime, nullable=True)

    customer = relationship("Customer", back_populates="orders")
    items = relationship("OrderItem", back_populates="order")
    fulfillments = relationship(
        "OrderFulfillment",
        back_populates="order",
        cascade="all, delete-orphan",
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)

    quantity = Column(Integer, nullable=False)
    selling_price = Column(Float, nullable=False)
    supplier_cost = Column(Float, nullable=False)
    shipping_cost = Column(Float, default=0)

    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")
    fulfillments = relationship(
        "OrderFulfillment",
        back_populates="order_item",
        cascade="all, delete-orphan",
    )


class OrderFulfillment(Base):
    __tablename__ = "order_fulfillments"

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        nullable=False,
    )

    order_item_id = Column(
        Integer,
        ForeignKey("order_items.id"),
        nullable=False,
    )

    supplier_name = Column(String(100), nullable=False)
    supplier_product_id = Column(String(255), nullable=False)
    supplier_order_id = Column(String(255), nullable=True)

    quantity = Column(Integer, nullable=False)

    status = Column(String(50), default="pending")
    tracking_number = Column(String(255), nullable=True)

    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=True)

    order = relationship("Order", back_populates="fulfillments")
    order_item = relationship("OrderItem", back_populates="fulfillments")
