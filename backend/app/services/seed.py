from backend.app.core.database import SessionLocal
from backend.app.models import Supplier


def seed_suppliers():
    db = SessionLocal()

    try:
        existing = db.query(Supplier).filter(
            Supplier.name == "Mock Supplier"
        ).first()

        if existing:
            print("Mock Supplier already exists.")
            return

        supplier = Supplier(
            name="Mock Supplier",
            supplier_type="mock",
            enabled=True,
        )

        db.add(supplier)
        db.commit()

        print("Mock Supplier created.")

    finally:
        db.close()


if __name__ == "__main__":
    seed_suppliers()
