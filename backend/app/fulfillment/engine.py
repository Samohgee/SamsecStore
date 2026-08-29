from dataclasses import dataclass
from datetime import datetime, timezone

from backend.app.models import Order, OrderFulfillment, OrderItem
from backend.app.suppliers.registry import registry


@dataclass
class FulfillmentResult:
    success: bool
    supplier_order_id: str | None
    status: str
    message: str


class FulfillmentEngine:
    """
    Coordinates order fulfillment through supplier adapters.

    Each OrderItem gets its own OrderFulfillment record.
    The Order-level supplier fields are retained for backwards
    compatibility with the existing API.
    """

    @staticmethod
    def _utc_now() -> datetime:
        return datetime.now(timezone.utc)

    def fulfill(
        self,
        supplier_name: str,
        supplier_product_id: str,
        quantity: int,
        customer_name: str,
        shipping_address: str,
    ) -> FulfillmentResult:
        try:
            supplier = registry.get(supplier_name)

            available = supplier.check_availability(supplier_product_id)

            if not available:
                return FulfillmentResult(
                    success=False,
                    supplier_order_id=None,
                    status="unavailable",
                    message="Product is unavailable from supplier.",
                )

            order = supplier.create_order(
                supplier_product_id=supplier_product_id,
                quantity=quantity,
                customer_name=customer_name,
                shipping_address=shipping_address,
            )

            return FulfillmentResult(
                success=True,
                supplier_order_id=order.supplier_order_id,
                status=order.status,
                message="Supplier order created successfully.",
            )

        except Exception as exc:
            return FulfillmentResult(
                success=False,
                supplier_order_id=None,
                status="error",
                message=str(exc),
            )

    def process_order(self, db, order: Order) -> FulfillmentResult:
        if order.payment_status != "paid":
            return FulfillmentResult(
                success=False,
                supplier_order_id=None,
                status=order.fulfillment_status or "pending",
                message="Order must be paid before fulfillment.",
            )

        order_items = (
            db.query(OrderItem)
            .filter(OrderItem.order_id == order.id)
            .all()
        )

        if not order_items:
            return FulfillmentResult(
                success=False,
                supplier_order_id=None,
                status="failed",
                message="Order does not contain items for fulfillment.",
            )

        customer_name = (
            order.customer.name
            if order.customer
            else "Customer"
        )

        shipping_address = (
            order.customer.address
            if order.customer
            else "Address on file"
        )

        created_supplier_order_ids = []

        try:
            for item in order_items:
                product = item.product

                if product is None:
                    raise ValueError(
                        f"Product {item.product_id} was not found."
                    )

                if not product.supplier_product_id:
                    raise ValueError(
                        f'Product "{product.name}" has no supplier_product_id.'
                    )

                supplier_name = order.supplier_name or "mock"

                supplier = registry.get(supplier_name)

                # ---------------------------------------------------------
                # IDEMPOTENCY:
                # Do not create another supplier order if this item already
                # has a successful fulfillment record.
                # ---------------------------------------------------------
                existing_fulfillment = (
                    db.query(OrderFulfillment)
                    .filter(
                        OrderFulfillment.order_id == order.id,
                        OrderFulfillment.order_item_id == item.id,
                    )
                    .first()
                )

                if existing_fulfillment:
                    if existing_fulfillment.supplier_order_id:
                        created_supplier_order_ids.append(
                            existing_fulfillment.supplier_order_id
                        )
                        continue

                    if existing_fulfillment.status == "failed":
                        db.delete(existing_fulfillment)
                        db.flush()

                fulfillment = OrderFulfillment(
                    order_id=order.id,
                    order_item_id=item.id,
                    supplier_name=supplier_name,
                    supplier_product_id=product.supplier_product_id,
                    quantity=item.quantity,
                    status="processing",
                    created_at=self._utc_now(),
                    updated_at=self._utc_now(),
                )

                db.add(fulfillment)
                db.flush()

                available = supplier.check_availability(
                    product.supplier_product_id
                )

                if not available:
                    fulfillment.status = "unavailable"
                    fulfillment.error_message = (
                        "Product is unavailable from supplier."
                    )
                    fulfillment.updated_at = self._utc_now()

                    raise ValueError(
                        f'Product "{product.name}" is unavailable from supplier.'
                    )

                supplier_order = supplier.create_order(
                    supplier_product_id=product.supplier_product_id,
                    quantity=item.quantity,
                    customer_name=customer_name,
                    shipping_address=shipping_address,
                )

                fulfillment.supplier_order_id = (
                    supplier_order.supplier_order_id
                )
                fulfillment.status = supplier_order.status
                fulfillment.tracking_number = (
                    supplier_order.tracking_number
                )
                fulfillment.error_message = None
                fulfillment.updated_at = self._utc_now()

                created_supplier_order_ids.append(
                    supplier_order.supplier_order_id
                )

                # Preserve legacy order-level fields.
                if not order.supplier_order_id:
                    order.supplier_order_id = (
                        supplier_order.supplier_order_id
                    )

                if not order.supplier_name:
                    order.supplier_name = supplier_name

                if supplier_order.tracking_number and not order.tracking_number:
                    order.tracking_number = (
                        supplier_order.tracking_number
                    )

            # -------------------------------------------------------------
            # Determine overall order fulfillment status.
            # -------------------------------------------------------------
            fulfillment_records = (
                db.query(OrderFulfillment)
                .filter(OrderFulfillment.order_id == order.id)
                .all()
            )

            statuses = {
                fulfillment.status
                for fulfillment in fulfillment_records
            }

            if statuses and statuses.issubset({"delivered"}):
                order.fulfillment_status = "delivered"
            elif statuses and statuses.intersection(
                {"created", "processing", "shipped"}
            ):
                order.fulfillment_status = "processing"
            else:
                order.fulfillment_status = "processing"

            db.commit()

            return FulfillmentResult(
                success=True,
                supplier_order_id=(
                    created_supplier_order_ids[0]
                    if created_supplier_order_ids
                    else order.supplier_order_id
                ),
                status=order.fulfillment_status,
                message=(
                    f"Successfully created {len(created_supplier_order_ids)} "
                    "supplier fulfillment(s)."
                ),
            )

        except Exception as exc:
            db.rollback()

            order = (
                db.query(Order)
                .filter(Order.id == order.id)
                .first()
            )

            if order:
                order.fulfillment_status = "failed"
                order.automation_error = str(exc)
                db.commit()

            return FulfillmentResult(
                success=False,
                supplier_order_id=None,
                status="failed",
                message=str(exc),
            )


fulfillment_engine = FulfillmentEngine()
