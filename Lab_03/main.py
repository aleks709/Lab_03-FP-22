"""Точка входу лабораторної роботи №3, варіант 1: незмінні замовлення."""

from __future__ import annotations

import benchmark
import core
from model import Item, Order, make_meta


def render(title: str, order: Order) -> None:
    print(f"--- {title} ---")
    print(f"id={order.id} paid={order.paid} tags={sorted(order.tags)} meta={dict(order.meta)}")
    for item in order.items:
        print(f"  {item.sku}: {item.price:.2f} x {item.qty} = {item.cost:.2f}")
    print(f"  subtotal = {order.subtotal():.2f}")


def main() -> None:
    order = Order(
        id=10,
        paid=False,
        items=(Item("A1", 50.0, 2), Item("B2", 20.0, 1)),
        tags=frozenset({"delhi", "priority"}),
        meta=make_meta(source="fb_ads", campaign="summer"),
    )
    updated = core.apply_updates(
        order,
        lambda o: core.add_item(o, "C3", 15.0, 2),
        lambda o: core.add_tag(o, "vip"),
        core.set_paid,
        lambda o: core.apply_discount(o, 0.1),
    )
    render("Початкове замовлення (не змінилось)", order)
    render("Нова копія після pure-оновлень", updated)
    print(f"order is updated: {order is updated};  hash(order) = {hash(order)}")

    try:
        order.meta["source"] = "x"  # type: ignore[index]
    except TypeError as exc:
        print(f"meta read-only: {exc}")

    print("\nЧас одного сценарію (add_item + add_tag + set_paid + subtotal):")
    for name, us in benchmark.compare().items():
        print(f"  {name:<30} {us:8.2f} мкс")


if __name__ == "__main__":
    main()
