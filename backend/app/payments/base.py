from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class PaymentResult:
    success: bool
    reference: str
    status: str
    amount: float
    message: str
    authorization_url: str | None = None


class PaymentGateway(ABC):

    @abstractmethod
    def initialize_payment(
        self,
        amount: float,
        customer_email: str,
    ) -> PaymentResult:
        raise NotImplementedError

    @abstractmethod
    def verify_payment(
        self,
        reference: str,
    ) -> PaymentResult:
        raise NotImplementedError
