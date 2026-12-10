"""Незмінна модель ЛР3, варіант 1: замовлення інтернет-магазину.

- Item  — NamedTuple (незмінний, хешований, без накладних витрат);
- Order — @dataclass(frozen=True, slots=True):
    items: tuple[Item, ...]      замість list
    tags:  frozenset[str]        замість set
    meta:  Mapping[str, str]     MappingProxyType (read-only view над копією dict)
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import NamedTuple


class Item(NamedTuple):
    """Позиція замовлення."""

    sku: str
    price: float
    qty: int

    @property
    def cost(self) -> float:
        return self.price * self.qty


def make_meta(base: Mapping[str, str] | None = None, /, **kwargs: str) -> Mapping[str, str]:
    """Read-only мапа: спершу копіюємо dict, щоб назовні не лишилось «живого» посилання."""
    copy: dict[str, str] = {**(base or {}), **kwargs}
    return MappingProxyType(copy)


@dataclass(frozen=True, slots=True)
class Order:
    """Замовлення. Усі «зміни» повертають нову копію через dataclasses.replace."""

    id: int
    paid: bool
    items: tuple[Item, ...] = ()
    tags: frozenset[str] = frozenset()
    # MappingProxyType не хешується, тому meta бере участь у ==, але не в __hash__.
    # Це коректно: рівні об'єкти все одно мають рівні хеші.
    meta: Mapping[str, str] = field(default_factory=make_meta, hash=False)

    def subtotal(self) -> float:
        return sum(i.cost for i in self.items)

    def add_tag(self, tag: str) -> Order:
        return replace(self, tags=self.tags | frozenset({tag}))

    def with_item(self, item: Item) -> Order:
        return replace(self, items=self.items + (item,))
