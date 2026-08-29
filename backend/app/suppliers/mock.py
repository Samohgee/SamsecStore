import uuid

from backend.app.suppliers.base import (
    SupplierAdapter,
    SupplierOrder,
    SupplierProduct,
)


class MockSupplier(SupplierAdapter):
    """
    Development-only supplier.

    Never places real orders or charges real money.
    """

    def get_product(self, supplier_product_id: str) -> SupplierProduct:
        return SupplierProduct(
            supplier_product_id=supplier_product_id,
            name="Development Product",
            price=5000.0,
            currency="NGN",
            available=True,
            supplier_url="https://example.com/product",
        )

    def check_availability(self, supplier_product_id: str) -> bool:
        return True

    def create_order(
        self,
        supplier_product_id: str,
        quantity: int,
        customer_name: str,
        shipping_address: str,
    ) -> SupplierOrder:

        supplier_order_id = f"MOCK-{uuid.uuid4().hex[:12].upper()}"
        tracking_number = f"MOCK-TRACK-{uuid.uuid4().hex[:12].upper()}"

        return SupplierOrder(
            supplier_order_id=supplier_order_id,
            status="created",
            tracking_number=tracking_number,
        )

    def get_order_status(
        self,
        supplier_order_id: str,
    ) -> SupplierOrder:

        return SupplierOrder(
            supplier_order_id=supplier_order_id,
            status="processing",
            tracking_number=f"MOCK-TRACK-{uuid.uuid4().hex[:12].upper()}",
        )
