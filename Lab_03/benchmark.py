"""Порівняння часу операцій: мутабельні dict «до» vs незмінні Order «після»."""

from __future__ import annotations

import timeit
from collections.abc import Callable
from copy import deepcopy

import core
import legacy_mutable as legacy
from model import Item, Order, make_meta

SAMPLE = Order(
    id=10,
    paid=False,
    items=(Item("A1", 50.0, 2), Item("B2", 20.0, 1)),
    tags=frozenset({"delhi", "priority"}),
    meta=make_meta(source="fb_ads", campaign="summer"),
)


def _mutable_scenario() -> float:
    # щоб не зіпсувати спільні дані, «до» змушені робити захисну копію
    order = deepcopy(legacy.make_order())
    legacy.add_item(order, "C3", 15.0, 2)
    legacy.add_tag(order, "vip")
    legacy.set_paid(order)
    return legacy.subtotal(order)


def _immutable_scenario() -> float:
    order = core.set_paid(core.add_tag(core.add_item(SAMPLE, "C3", 15.0, 2), "vip"))
    return order.subtotal()


def measure(fn: Callable[[], float], number: int = 20_000) -> float:
    """Середній час одного виклику, мікросекунди."""
    return min(timeit.repeat(fn, number=number, repeat=5)) / number * 1e6


def compare(number: int = 20_000) -> dict[str, float]:
    return {
        "mutable (dict + deepcopy)": measure(_mutable_scenario, number),
        "immutable (frozen dataclass)": measure(_immutable_scenario, number),
    }
