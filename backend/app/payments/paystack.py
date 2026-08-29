import os
from decimal import Decimal, InvalidOperation

import httpx
from dotenv import load_dotenv

load_dotenv()

from backend.app.payments.base import PaymentGateway, PaymentResult


class PaystackPaymentGateway(PaymentGateway):

    BASE_URL = "https://api.paystack.co"

    def __init__(self):
        self.secret_key = os.getenv("PAYSTACK_SECRET_KEY")

        if not self.secret_key:
            raise RuntimeError("PAYSTACK_SECRET_KEY is not configured.")

    @property
    def headers(self):
        return {
            "Authorization": f"Bearer {self.secret_key}",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _amount_to_kobo(amount: float | int | str) -> int:
        try:
            return int((Decimal(str(amount)) * Decimal("100")).quantize(Decimal("1")))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValueError("Invalid amount provided for Paystack payment") from exc

    @staticmethod
    def _kobo_to_naira(value: float | int | str) -> float:
        try:
            return float(Decimal(str(value)) / Decimal("100"))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValueError("Invalid Paystack amount payload") from exc

    def initialize_payment(
        self,
        amount: float,
        customer_email: str,
    ) -> PaymentResult:
        if not customer_email or not customer_email.strip():
            raise ValueError("Customer email is required")

        try:
            amount_kobo = self._amount_to_kobo(amount)
        except ValueError as exc:
            raise ValueError("Invalid amount value for payment initialization") from exc

        try:
            response = httpx.post(
                f"{self.BASE_URL}/transaction/initialize",
                headers=self.headers,
                json={
                    "email": customer_email,
                    "amount": amount_kobo,
                },
                timeout=30,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise RuntimeError("Failed to initialize payment with Paystack") from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise RuntimeError("Paystack returned invalid JSON during initialization") from exc

        if not isinstance(data, dict) or not data.get("status"):
            return PaymentResult(
                success=False,
                reference="",
                status="failed",
                amount=float(amount),
                message=data.get("message", "Payment initialization failed."),
            )

        transaction = data.get("data") or {}
        reference = transaction.get("reference") or ""
        auth_url = transaction.get("authorization_url") or ""

        if not reference:
            return PaymentResult(
                success=False,
                reference="",
                status="failed",
                amount=float(amount),
                message="Paystack initialization response was missing a reference.",
            )

        return PaymentResult(
            success=True,
            reference=reference,
            status="pending",
            amount=float(amount),
            message="Payment initialized successfully.",
            authorization_url=auth_url,
        )

    def verify_payment(self, reference: str) -> PaymentResult:
        if not reference or not reference.strip():
            raise ValueError("Payment reference is required")

        try:
            response = httpx.get(
                f"{self.BASE_URL}/transaction/verify/{reference}",
                headers=self.headers,
                timeout=30,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise RuntimeError("Failed to verify payment with Paystack") from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise RuntimeError("Paystack returned invalid JSON during verification") from exc

        if not isinstance(data, dict) or not data.get("status"):
            return PaymentResult(
                success=False,
                reference=reference,
                status="failed",
                amount=0.0,
                message=data.get("message", "Payment verification failed."),
            )

        transaction = data.get("data") or {}
        transaction_status = transaction.get("status")
        transaction_reference = transaction.get("reference") or reference

        if not transaction_status:
            return PaymentResult(
                success=False,
                reference=transaction_reference,
                status="failed",
                amount=0.0,
                message="Paystack verification response was missing transaction status.",
            )

        try:
            amount_value = self._kobo_to_naira(transaction.get("amount", 0))
        except ValueError:
            amount_value = 0.0

        return PaymentResult(
            success=transaction_status == "success",
            reference=transaction_reference,
            status=transaction_status,
            amount=amount_value,
            message=transaction.get("gateway_response", "Payment verification completed."),
        )
