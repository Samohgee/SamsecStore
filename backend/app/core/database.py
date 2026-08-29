from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./samsec_store.db")

engine_kwargs = {}

if DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(
    DATABASE_URL,
    **engine_kwargs,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def ensure_order_columns() -> None:
    with engine.begin() as connection:
        inspector = inspect(connection)
        if "orders" not in inspector.get_table_names():
            return

        columns = {column["name"] for column in inspector.get_columns("orders")}
        column_definitions = {
            "supplier_order_id": "VARCHAR(255)",
            "supplier_name": "VARCHAR(100)",
            "automation_status": "VARCHAR(50)",
            "automation_error": "TEXT",
            "automation_started_at": "DATETIME",
            "automation_completed_at": "DATETIME",
        }

        for column_name, column_type in column_definitions.items():
            if column_name not in columns:
                connection.execute(
                    text(f"ALTER TABLE orders ADD COLUMN {column_name} {column_type}")
                )


ensure_order_columns()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
