from backend.app.core.database import SessionLocal
from backend.app.models import Supplier, Product


def seed_demo():
    db = SessionLocal()

    try:
        supplier = db.query(Supplier).filter(
            Supplier.name == "Mock Supplier"
        ).first()

        if not supplier:
            supplier = Supplier(
                name="Mock Supplier",
                supplier_type="mock",
                enabled=True,
            )
            db.add(supplier)
            db.commit()
            db.refresh(supplier)

        existing_products = db.query(Product).count()

        if existing_products > 0:
            print(f"Products already exist: {existing_products}")
            return

        products = [
            Product(
                name="Rechargeable Mini Fan",
                description="Portable rechargeable mini fan",
                selling_price=18000,
                supplier_cost=7000,
                shipping_cost=3000,
                supplier_id=supplier.id,
                supplier_product_id="DEMO-FAN-001",
                stock=10,
                active=True,
            ),
            Product(
                name="Mini Rechargeable Blender",
                description="Portable rechargeable blender",
                selling_price=25000,
                supplier_cost=14000,
                shipping_cost=3500,
                supplier_id=supplier.id,
                supplier_product_id="DEMO-BLENDER-001",
                stock=8,
                active=True,
            ),
            Product(
                name="USB Rechargeable Lamp",
                description="Portable LED rechargeable lamp",
                selling_price=12000,
                supplier_cost=5500,
                shipping_cost=2000,
                supplier_id=supplier.id,
                supplier_product_id="DEMO-LAMP-001",
                stock=15,
                active=True,
            ),
            Product(
                name="Wireless Bluetooth Speaker",
                description="Compact portable Bluetooth speaker",
                selling_price=22000,
                supplier_cost=12000,
                shipping_cost=2500,
                supplier_id=supplier.id,
                supplier_product_id="DEMO-SPEAKER-001",
                stock=6,
                active=True,
            ),
        ]

        db.add_all(products)
        db.commit()

        print(f"Created {len(products)} demo products.")

    finally:
        db.close()


if __name__ == "__main__":
    seed_demo()
