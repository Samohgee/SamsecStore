from backend.app.suppliers.base import SupplierAdapter
from backend.app.suppliers.mock import MockSupplier


class SupplierRegistry:
    def __init__(self):
        self._suppliers: dict[str, SupplierAdapter] = {}

    def register(
        self,
        name: str,
        adapter: SupplierAdapter,
    ) -> None:
        self._suppliers[name.lower()] = adapter

    def get(self, name: str) -> SupplierAdapter:
        key = name.lower()

        if key not in self._suppliers:
            raise ValueError(f"Supplier '{name}' is not registered")

        return self._suppliers[key]


registry = SupplierRegistry()

registry.register("mock", MockSupplier())
