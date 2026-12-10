"""Pure-оновлення та бізнес-функції над незмінною моделлю Order (ЛР3, варіант 1)."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import replace
from functools import lru_cache
from itertools import islice
from types import MappingProxyType
from typing import Any

from model import Item, Order, make_meta

# ---------- pure updates (кожна повертає НОВИЙ Order) ----------


def add_item(order: Order, sku: str, price: float, qty: int) -> Order:
    """Додає товар: конкатенація tuple."""
    return order.with_item(Item(sku, price, qty))


def remove_item(order: Order, sku: str) -> Order:
    """Прибирає всі позиції з даним sku."""
    return replace(order, items=tuple(i for i in order.items if i.sku != sku))


def change_qty(order: Order, sku: str, qty: int) -> Order:
    """Нова кількість для позиції sku (NamedTuple._replace теж повертає копію)."""
    return replace(
        order, items=tuple(i._replace(qty=qty) if i.sku == sku else i for i in order.items)
    )


def add_tag(order: Order, tag: str) -> Order:
    """Додає тег: об'єднання frozenset."""
    return order.add_tag(tag)


def remove_tag(order: Order, tag: str) -> Order:
    """Прибирає тег: різниця frozenset."""
    return replace(order, tags=order.tags - frozenset({tag}))


def set_paid(order: Order, paid: bool = True) -> Order:
    """Зміна статусу оплати."""
    return replace(order, paid=paid)


def with_meta(order: Order, **updates: str) -> Order:
    """Нова read-only мапа метаданих (старa не змінюється)."""
    return replace(order, meta=make_meta(order.meta, **updates))


def apply_discount(order: Order, rate: float) -> Order:
    """Правило знижки як чиста функція: нові ціни, тег 'discount', відсоток у meta."""
    discounted = tuple(i._replace(price=round(i.price * (1 - rate), 2)) for i in order.items)
    return with_meta(
        replace(order, items=discounted, tags=order.tags | {"discount"}),
        discount=f"{rate:.0%}",
    )


# ---------- бізнес-функції ----------


def top_expensive_items(items: Sequence[Item], n: int = 3) -> tuple[Item, ...]:
    return tuple(sorted(items, key=lambda i: i.cost, reverse=True)[:n])


def source(meta: Mapping[str, str]) -> str:
    return meta.get("source", "unknown")


@lru_cache(maxsize=1024)
def cached_subtotal(order: Order) -> float:
    """Кешування працює, бо Order хешований."""
    return order.subtotal()


def index_by_id_and_tags(orders: Iterable[Order]) -> Mapping[tuple[int, frozenset[str]], Order]:
    """Індекс за (id, tags): frozenset може бути частиною ключа dict."""
    return MappingProxyType({(o.id, o.tags): o for o in orders})


def top_paid_orders(orders: Iterable[Order], n: int) -> tuple[Order, ...]:
    """Конвеєр ЛР2 на frozen-моделі: оплачені -> subtotal спадно (id зрост.) -> Top-N."""
    paid = (o for o in orders if o.paid)
    ranked = sorted(paid, key=lambda o: (-o.subtotal(), o.id))
    return tuple(islice(ranked, n))


# ---------- глибоке заморожування ----------


def freeze(obj: Any) -> Any:
    """Рекурсивно: dict -> MappingProxyType, set -> frozenset, list/tuple -> tuple."""
    if isinstance(obj, Mapping):
        return MappingProxyType({k: freeze(v) for k, v in obj.items()})
    if isinstance(obj, (set, frozenset)):
        return frozenset(freeze(x) for x in obj)
    if isinstance(obj, (list, tuple)):
        return tuple(freeze(x) for x in obj)
    return obj


def order_from_dict(raw: Mapping[str, Any]) -> Order:
    """Перетворює «мутабельний» dict замовлення на незмінний Order."""
    return Order(
        id=int(raw["id"]),
        paid=bool(raw["paid"]),
        items=tuple(Item(str(i["sku"]), float(i["price"]), int(i["qty"])) for i in raw["items"]),
        tags=frozenset(raw.get("tags", ())),
        meta=make_meta(raw.get("meta", {})),
    )


OrderUpdate = Callable[[Order], Order]


def apply_updates(order: Order, *updates: OrderUpdate) -> Order:
    """Послідовно застосовує pure-оновлення; кожен крок дає нову копію."""
    result = order
    for update in updates:
        result = update(result)
    return result
