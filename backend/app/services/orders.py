from sqlalchemy.orm import Session

from backend.app.models import Customer, Order, OrderItem, Product
from backend.app.services.profit import calculate_profit


def create_order(
    db: Session,
    customer_name: str,
    customer_email: str,
    customer_phone: str,
    shipping_address: str,
    items: list[dict],
):

    customer = (
        db.query(Customer)
        .filter(Customer.email == customer_email)
        .first()
    )

    if not customer:
        customer = Customer(
            name=customer_name,
            email=customer_email,
            phone=customer_phone,
            address=shipping_address,
        )

        db.add(customer)
        db.flush()

    total_amount = 0
    order_items = []

    for item in items:

        product = (
            db.query(Product)
            .filter(
                Product.id == item["product_id"],
                Product.active.is_(True),
            )
            .first()
        )

        if not product:
            raise ValueError(
                f"Product {item['product_id']} not found"
            )

        quantity = item["quantity"]

        selling_total = (
            product.selling_price * quantity
        )

        total_amount += selling_total

        order_item = OrderItem(
            product_id=product.id,
            quantity=quantity,
            selling_price=product.selling_price,
            supplier_cost=product.supplier_cost,
            shipping_cost=product.shipping_cost,
        )

        order_items.append(order_item)

    order = Order(
        customer_id=customer.id,
        total_amount=total_amount,
        payment_status="pending",
        fulfillment_status="pending",
    )

    db.add(order)
    db.flush()

    for item in order_items:
        item.order_id = order.id
        db.add(item)

    db.commit()
    db.refresh(order)

    return order
