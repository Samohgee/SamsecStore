from fastapi.testclient import TestClient

from backend.app.core.database import SessionLocal
from backend.app.fulfillment.engine import fulfillment_engine
from backend.app.main import app
from backend.app.models import (
    Customer,
    Order,
    OrderFulfillment,
    OrderItem,
    Product,
)
from backend.app.services.automation import process_paid_order_fulfillment


def test_products_endpoint_handles_nullable_supplier_product_id():
    db = SessionLocal()
    try:
        mapped_product = Product(
            name="Mapped Product",
            description="Existing supplier mapping",
            selling_price=5000,
            supplier_cost=3000,
            shipping_cost=500,
            supplier_id=1,
            supplier_product_id="SUP-1001",
            stock=4,
            active=True,
        )
        unmapped_product = Product(
            name="Unmapped Product",
            description="Not yet mapped to a supplier",
            selling_price=6000,
            supplier_cost=3500,
            shipping_cost=500,
            supplier_id=None,
            supplier_product_id=None,
            stock=2,
            active=True,
        )
        db.add_all([mapped_product, unmapped_product])
        db.commit()

        client = TestClient(app)
        response = client.get("/products/")

        assert response.status_code == 200
        products = response.json()
        mapped = next(item for item in products if item["name"] == "Mapped Product")
        unmapped = next(item for item in products if item["name"] == "Unmapped Product")

        assert mapped["supplier_product_id"] == "SUP-1001"
        assert unmapped["supplier_product_id"] is None
        assert unmapped["supplier_id"] is None
    finally:
        db.close()


def test_paid_order_automation_requires_supplier_mapping():
    db = SessionLocal()
    try:
        customer = Customer(
            name="Missing Supplier",
            email="missing-supplier@example.com",
            phone="08044444444",
            address="Kano",
        )
        db.add(customer)
        db.flush()

        product = Product(
            name="Unmapped Product",
            description="Supplier mapping is missing",
            selling_price=2500,
            supplier_cost=1500,
            shipping_cost=200,
            supplier_id=1,
            supplier_product_id=None,
            stock=2,
            active=True,
        )
        db.add(product)
        db.flush()

        order = Order(
            customer_id=customer.id,
            total_amount=2500,
            payment_status="paid",
            fulfillment_status="pending",
            payment_reference="ref-missing-map",
        )
        db.add(order)
        db.flush()

        item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=1,
            selling_price=2500,
            supplier_cost=1500,
            shipping_cost=200,
        )
        db.add(item)
        db.commit()
        db.refresh(order)

        result = process_paid_order_fulfillment(db, order.id)

        assert result["status"] == "failed"
        assert "supplier_product_id" in result["message"]
        assert order.fulfillment_status == "failed"
    finally:
        db.close()


def test_paid_order_automation_reuses_existing_supplier_order():
    db = SessionLocal()
    try:
        customer = Customer(
            name="Duplicate Customer",
            email="duplicate@example.com",
            phone="08055555555",
            address="Port Harcourt",
        )
        db.add(customer)
        db.flush()

        product = Product(
            name="Duplicate Product",
            description="Supplier mapped product",
            selling_price=5500,
            supplier_cost=4200,
            shipping_cost=350,
            supplier_id=1,
            supplier_product_id="SUP-DUP-42",
            stock=3,
            active=True,
        )
        db.add(product)
        db.flush()

        order = Order(
            customer_id=customer.id,
            total_amount=5500,
            payment_status="paid",
            fulfillment_status="pending",
            payment_reference="ref-duplicate-42",
        )
        db.add(order)
        db.flush()

        item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=1,
            selling_price=5500,
            supplier_cost=4200,
            shipping_cost=350,
        )
        db.add(item)
        db.commit()
        db.refresh(order)

        first = process_paid_order_fulfillment(db, order.id)
        second = process_paid_order_fulfillment(db, order.id)

        assert first["status"] in {"processing", "delivered"}
        assert first["supplier_order_id"] is not None
        assert second["supplier_order_id"] == first["supplier_order_id"]
        assert order.supplier_order_id == first["supplier_order_id"]
    finally:
        db.close()


def test_fulfillment_engine():

    result = fulfillment_engine.fulfill(
        supplier_name="mock",
        supplier_product_id="TEST-001",
        quantity=1,
        customer_name="Test Customer",
        shipping_address="123 Test Street, Lagos",
    )

    assert result.success is True
    assert result.status == "created"
    assert result.supplier_order_id.startswith("MOCK-")


def test_paid_order_fulfills_without_payment_reference():
    db = SessionLocal()
    try:
        customer = Customer(
            name="Paid Customer",
            email="paid@example.com",
            phone="08011111111",
            address="Lagos",
        )
        db.add(customer)
        db.flush()

        product = Product(
            name="Paid Product",
            description="Test product",
            selling_price=18000,
            supplier_cost=12000,
            shipping_cost=1000,
            supplier_id=1,
            supplier_product_id="SUP-PAID-001",
            stock=5,
            active=True,
        )
        db.add(product)
        db.flush()

        order = Order(
            customer_id=customer.id,
            total_amount=18000,
            payment_status="paid",
            fulfillment_status="pending",
            payment_reference="ref-paid-123",
        )
        db.add(order)
        db.flush()

        item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=1,
            selling_price=18000,
            supplier_cost=12000,
            shipping_cost=1000,
        )
        db.add(item)
        db.commit()
        db.refresh(order)

        result = fulfillment_engine.process_order(db, order)

        assert result.success is True
        assert order.payment_status == "paid"
        assert order.fulfillment_status in {"processing", "delivered"}
        assert order.supplier_order_id is not None
    finally:
        db.close()


def test_unpaid_order_cannot_be_fulfilled():
    db = SessionLocal()
    try:
        customer = Customer(
            name="Unpaid Customer",
            email="unpaid@example.com",
            phone="08022222222",
            address="Abuja",
        )
        db.add(customer)
        db.flush()

        product = Product(
            name="Unpaid Product",
            description="Test product",
            selling_price=5000,
            supplier_cost=3000,
            shipping_cost=500,
            stock=3,
            active=True,
            supplier_id=1,
        )
        db.add(product)
        db.flush()

        order = Order(
            customer_id=customer.id,
            total_amount=5000,
            payment_status="pending",
            fulfillment_status="pending",
        )
        db.add(order)
        db.flush()

        item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=1,
            selling_price=5000,
            supplier_cost=3000,
            shipping_cost=500,
        )
        db.add(item)
        db.commit()
        db.refresh(order)

        result = fulfillment_engine.process_order(db, order)

        assert result.success is False
        assert "Order must be paid before fulfillment" in result.message
        assert order.fulfillment_status == "pending"
    finally:
        db.close()


def test_paid_order_automation_triggers_fulfillment():
    db = SessionLocal()
    try:
        customer = Customer(
            name="Autos Customer",
            email="auto@example.com",
            phone="08033333333",
            address="Kaduna",
        )
        db.add(customer)
        db.flush()

        product = Product(
            name="Auto Product",
            description="Automation test",
            selling_price=7000,
            supplier_cost=4000,
            shipping_cost=600,
            supplier_id=1,
            supplier_product_id="SUP-AUTO-001",
            stock=2,
            active=True,
        )
        db.add(product)
        db.flush()

        order = Order(
            customer_id=customer.id,
            total_amount=7000,
            payment_status="paid",
            fulfillment_status="pending",
            payment_reference="ref-auto-1",
        )
        db.add(order)
        db.flush()

        item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=1,
            selling_price=7000,
            supplier_cost=4000,
            shipping_cost=600,
        )
        db.add(item)
        db.commit()
        db.refresh(order)

        result = process_paid_order_fulfillment(db, order.id)

        assert result["status"] in {"processing", "delivered"}
        assert result["order_id"] == order.id
        assert order.supplier_order_id is not None or result.get("supplier_order_id") is not None
    finally:
        db.close()
def test_paid_order_creates_order_fulfillment_record():
    db = SessionLocal()
    try:
        customer = Customer(
            name="Fulfillment Ledger Customer",
            email="ledger@example.com",
            phone="08066666666",
            address="Lagos",
        )
        db.add(customer)
        db.flush()

        product = Product(
            name="Ledger Product",
            description="Tests OrderFulfillment creation",
            selling_price=10000,
            supplier_cost=6500,
            shipping_cost=500,
            supplier_id=1,
            supplier_product_id="SUP-LEDGER-001",
            stock=5,
            active=True,
        )
        db.add(product)
        db.flush()

        order = Order(
            customer_id=customer.id,
            total_amount=10000,
            payment_status="paid",
            fulfillment_status="pending",
            payment_reference="ref-ledger-001",
        )
        db.add(order)
        db.flush()

        item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=2,
            selling_price=10000,
            supplier_cost=6500,
            shipping_cost=500,
        )
        db.add(item)
        db.commit()
        db.refresh(order)
        db.refresh(item)

        result = fulfillment_engine.process_order(db, order)

        assert result.success is True

        fulfillment = (
            db.query(OrderFulfillment)
            .filter(
                OrderFulfillment.order_id == order.id,
                OrderFulfillment.order_item_id == item.id,
            )
            .first()
        )

        assert fulfillment is not None
        assert fulfillment.supplier_name == "mock"
        assert fulfillment.supplier_product_id == "SUP-LEDGER-001"
        assert fulfillment.quantity == 2
        assert fulfillment.supplier_order_id is not None
        assert fulfillment.status == "created"
        assert fulfillment.tracking_number is not None
        assert fulfillment.error_message is None

    finally:
        db.close()
