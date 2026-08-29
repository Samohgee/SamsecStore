from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class SupplierProduct:
    supplier_product_id: str
    name: str
    price: float
    currency: str
    available: bool
    supplier_url: Optional[str] = None


@dataclass
class SupplierOrder:
    supplier_order_id: str
    status: str
    tracking_number: Optional[str] = None


class SupplierAdapter(ABC):
    """
    Standard interface every supplier integration must implement.
    """

    @abstractmethod
    def get_product(self, supplier_product_id: str) -> SupplierProduct:
        raise NotImplementedError

    @abstractmethod
    def check_availability(self, supplier_product_id: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def create_order(
        self,
        supplier_product_id: str,
        quantity: int,
        customer_name: str,
        shipping_address: str,
    ) -> SupplierOrder:
        raise NotImplementedError

    @abstractmethod
    def get_order_status(
        self,
        supplier_order_id: str,
    ) -> SupplierOrder:
        raise NotImplementedError
