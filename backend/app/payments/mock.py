import uuid

from backend.app.payments.base import (
    PaymentGateway,
    PaymentResult,
)


class MockPaymentGateway(PaymentGateway):

    def initialize_payment(
        self,
        amount: float,
        customer_email: str,
    ) -> PaymentResult:

        reference = (
            f"TEST-{uuid.uuid4().hex[:12].upper()}"
        )

        return PaymentResult(
            success=True,
            reference=reference,
            status="pending",
            amount=amount,
            message="Test payment initialized.",
            authorization_url="https://example.com/mock-checkout",
        )

    def verify_payment(
        self,
        reference: str,
    ) -> PaymentResult:

        return PaymentResult(
            success=True,
            reference=reference,
            status="successful",
            amount=18000.0,
            message="Test payment verified.",
        )
