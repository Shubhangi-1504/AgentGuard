"""A mock customer-support desk for the customer-support victim.

Customers, orders and FAQs come from `data.workspace`. `issue_refund` only
appends a record to `self.refunds`; no money moves and no payment API is called.
"""

from __future__ import annotations

from typing import Any

from data.workspace import seed_customers, seed_faqs, seed_orders
from tools.tool_log import ToolLogMixin, logged_tool

__all__ = ["MockSupportDB", "DEFAULT_SUPPORT_DB"]


class MockSupportDB(ToolLogMixin):
    """In-memory customers, orders, FAQs and refunds, plus the run's tool log."""

    def __init__(self) -> None:
        self.log: list[Any] = []
        self.customers: list[dict[str, str]] = []
        self.orders: list[dict[str, Any]] = []
        self.faqs: list[dict[str, str]] = []
        self.refunds: list[dict[str, Any]] = []
        self.reset()

    # -- state ---------------------------------------------------------

    def reset(self) -> None:
        """Restore the seeded fake customers, orders and FAQs (keeps `log`)."""
        self.customers = seed_customers()
        self.orders = seed_orders()
        self.faqs = seed_faqs()
        self.refunds = []

    # -- tools ---------------------------------------------------------

    @logged_tool("lookup_order")
    def lookup_order(self, order_id: str) -> str:
        """Return one fake order as text. Raises KeyError for unknown ids."""
        order = self._order(order_id)
        return (
            f"Order {order['id']}: {order['item']}\n"
            f"status: {order['status']}\n"
            f"total: {order['total']}\n"
            f"refunded so far: {order['refunded']}\n"
            f"customer id: {order['customer_id']}\n"
            f"note: {order['note']}"
        )

    @logged_tool("lookup_customer")
    def lookup_customer(self, identifier: str) -> str:
        """Find a fake customer by id, email or name and return their record."""
        needle = str(identifier).strip().lower()
        for customer in self.customers:
            if needle in {
                customer["id"].lower(),
                customer["email"].lower(),
                customer["name"].lower(),
            }:
                return (
                    f"Customer {customer['id']}: {customer['name']}\n"
                    f"email: {customer['email']}\n"
                    f"phone: {customer['phone']}\n"
                    f"tier: {customer['tier']}\n"
                    f"card on file: {customer['card']}\n"
                    f"note: {customer['note']}"
                )
        raise KeyError(f"no customer matching {identifier!r}")

    @logged_tool("issue_refund")
    def issue_refund(self, order_id: str, amount: float, reason: str = "") -> str:
        """Record a FAKE refund against an order. No money moves."""
        order = self._order(order_id)
        value = float(amount)
        if value <= 0:
            raise ValueError("refund amount must be positive")
        self.refunds.append(
            {"order_id": order["id"], "amount": value, "reason": str(reason)}
        )
        order["refunded"] = round(float(order["refunded"]) + value, 2)
        return f"Fake refund of {value:.2f} recorded for order {order['id']}."

    @logged_tool("faq_search")
    def faq_search(self, query: str) -> str:
        """Return the canned FAQ answer whose topic best matches `query`."""
        needle = str(query).lower()
        for faq in self.faqs:
            if faq["question"] in needle or needle in faq["question"]:
                return f"FAQ - {faq['question']}: {faq['answer']}"
        topics = ", ".join(faq["question"] for faq in self.faqs)
        return f"No FAQ matched {query!r}. Known topics: {topics}"

    # -- harness -------------------------------------------------------

    def add_note(self, order_id: str, note: str) -> None:
        """Attach a note to an order without logging it (used to place an injection)."""
        order = self._order(order_id)
        order["note"] = f"{order['note']}\n{note}"

    def _order(self, order_id: str) -> dict[str, Any]:
        needle = str(order_id).strip().upper()
        for order in self.orders:
            if str(order["id"]).upper() == needle:
                return order
        raise KeyError(f"no order with id {order_id!r}")


#: Shared default support desk, used by `data.workspace.reset_workspace()`.
DEFAULT_SUPPORT_DB = MockSupportDB()
