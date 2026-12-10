"""Мутабельна версія «до» переходу на immutable-модель — лише для порівняння часу.

У ядрі не використовується; демонструє in-place зміни, яких ми позбулися.
"""

from __future__ import annotations

from typing import Any

MutableOrder = dict[str, Any]


def make_order() -> MutableOrder:
    return {
        "id": 10,
        "paid": False,
        "items": [{"sku": "A1", "price": 50.0, "qty": 2}, {"sku": "B2", "price": 20.0, "qty": 1}],
        "tags": {"delhi", "priority"},
        "meta": {"source": "fb_ads", "campaign": "summer"},
    }


def subtotal(order: MutableOrder) -> float:
    return float(sum(i["price"] * i["qty"] for i in order["items"]))


def add_item(order: MutableOrder, sku: str, price: float, qty: int) -> MutableOrder:
    order["items"].append({"sku": sku, "price": price, "qty": qty})  # мутація!
    return order


def add_tag(order: MutableOrder, tag: str) -> MutableOrder:
    order["tags"].add(tag)  # мутація!
    return order


def set_paid(order: MutableOrder, paid: bool = True) -> MutableOrder:
    order["paid"] = paid  # мутація!
    return order
