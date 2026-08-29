from dotenv import load_dotenv

load_dotenv()
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.database import Base, engine

from backend.app.api.routes.admin import (
    router as admin_router,
)

from backend.app.api.routes.fulfillment import (
    router as fulfillment_router,
)

from backend.app.api.routes.products import (
    router as products_router,
)

from backend.app.api.routes.orders import (
    router as orders_router,
)

from backend.app.api.routes.payments import (
    router as payments_router,
)

from backend.app.models import (
    Customer,
    Order,
    OrderItem,
    Product,
    Supplier,
)


Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="Samsec Store API",
    version="0.1.0",
    description="E-commerce and automated supplier fulfillment platform",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(admin_router)
app.include_router(fulfillment_router)
app.include_router(products_router)
app.include_router(orders_router)
app.include_router(payments_router)


@app.get("/")
def root():
    return {
        "name": "Samsec Store API",
        "status": "online",
        "version": "0.1.0",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "database": "connected",
    }
