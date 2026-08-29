from backend.app.suppliers.registry import registry


def test_mock_supplier():

    supplier = registry.get("mock")

    product = supplier.get_product("TEST-001")

    assert product.available is True
    assert product.price == 5000.0

    order = supplier.create_order(
        supplier_product_id="TEST-001",
        quantity=1,
        customer_name="Test Customer",
        shipping_address="Test Address",
    )

    assert order.status == "created"
    assert order.supplier_order_id.startswith("MOCK-")
