from backend.app.payments.base import PaymentGateway
from backend.app.payments.mock import MockPaymentGateway
from backend.app.payments.paystack import PaystackPaymentGateway

class PaymentRegistry:

    def __init__(self):
        self._gateways: dict[str, PaymentGateway] = {}

    def register(
        self,
        name: str,
        gateway: PaymentGateway,
    ):
        self._gateways[name.lower()] = gateway

    def get(self, name: str) -> PaymentGateway:

        key = name.lower()

        if key not in self._gateways:
            raise ValueError(
                f"Payment gateway '{name}' is not registered"
            )

        return self._gateways[key]


payment_registry = PaymentRegistry()

payment_registry.register(
    "mock",
    MockPaymentGateway(),
)
payment_registry.register(
    "paystack",
    PaystackPaymentGateway(),
)
