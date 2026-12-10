"""Тести ЛР3: немутація, read-only meta, хешованість, коректність нових копій."""

from __future__ import annotations

import dataclasses
from copy import deepcopy

import pytest

import core
from model import Item, Order, make_meta


@pytest.fixture
def order() -> Order:
    return Order(
        id=10,
        paid=False,
        items=(Item("A1", 50.0, 2), Item("B2", 20.0, 1)),
        tags=frozenset({"delhi", "priority"}),
        meta=make_meta(source="fb_ads", campaign="summer"),
    )


# ---------- subtotal ----------


def test_subtotal(order: Order) -> None:
    assert order.subtotal() == 120.0
    assert Order(id=1, paid=True).subtotal() == 0.0


# ---------- немутація та нові копії ----------


def test_no_mutation_when_adding_item(order: Order) -> None:
    # deepcopy не вміє копіювати mappingproxy, тому знімаємо «зліпок» значень вручну
    original = order
    snapshot = (order.id, order.paid, deepcopy(order.items), order.tags, dict(order.meta))
    new_order = core.add_item(order, "X1", 5.0, 1)

    assert order is original
    assert (order.id, order.paid, order.items, order.tags, dict(order.meta)) == snapshot
    assert new_order is not order
    assert new_order.subtotal() == order.subtotal() + 5.0
    assert new_order.items[-1] == Item("X1", 5.0, 1)


def test_add_and_remove_tag(order: Order) -> None:
    vip = core.add_tag(order, "vip")
    assert "vip" in vip.tags and "vip" not in order.tags
    assert core.remove_tag(vip, "vip").tags == order.tags
    assert core.add_tag(order, "delhi") == order  # тег уже був


def test_set_paid(order: Order) -> None:
    paid = core.set_paid(order)
    assert paid.paid is True and order.paid is False
    assert core.set_paid(paid, False) == order


def test_change_qty_and_remove_item(order: Order) -> None:
    more = core.change_qty(order, "A1", 5)
    assert more.items[0].qty == 5 and order.items[0].qty == 2
    assert core.remove_item(order, "A1").items == (Item("B2", 20.0, 1),)


def test_apply_discount_returns_new_order(order: Order) -> None:
    discounted = core.apply_discount(order, 0.1)
    assert discounted.subtotal() == pytest.approx(108.0)
    assert "discount" in discounted.tags
    assert discounted.meta["discount"] == "10%"
    assert order.subtotal() == 120.0 and "discount" not in order.meta


def test_apply_updates_chain(order: Order) -> None:
    result = core.apply_updates(order, lambda o: core.add_item(o, "C3", 15.0, 2), core.set_paid)
    assert result.paid and len(result.items) == 3
    assert not order.paid and len(order.items) == 2


# ---------- frozen / read-only ----------


def test_frozen_fields(order: Order) -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        order.paid = True  # type: ignore[misc]


def test_mappingproxy_is_read_only(order: Order) -> None:
    with pytest.raises(TypeError):
        order.meta["source"] = "changed"  # type: ignore[index]


def test_make_meta_copies_source() -> None:
    raw = {"source": "ads"}
    meta = make_meta(raw)
    raw["source"] = "changed"
    assert meta["source"] == "ads"


def test_with_meta_does_not_touch_old(order: Order) -> None:
    new = core.with_meta(order, campaign="winter")
    assert new.meta["campaign"] == "winter"
    assert order.meta["campaign"] == "summer"


def test_tuple_and_frozenset_types(order: Order) -> None:
    assert isinstance(order.items, tuple)
    assert isinstance(order.tags, frozenset)


# ---------- хешованість ----------


def test_hashability(order: Order) -> None:
    orders_set = {order, core.add_item(order, "C3", 15.0, 2)}
    assert len(orders_set) == 2
    same = Order(order.id, order.paid, order.items, order.tags, make_meta(order.meta))
    assert same == order and hash(same) == hash(order)


def test_order_as_dict_key(order: Order) -> None:
    index = core.index_by_id_and_tags([order, core.add_tag(order, "vip")])
    assert index[(10, frozenset({"delhi", "priority"}))] is order
    assert len(index) == 2


def test_lru_cache_on_hashable_order(order: Order) -> None:
    core.cached_subtotal.cache_clear()
    core.cached_subtotal(order)
    core.cached_subtotal(order)
    info = core.cached_subtotal.cache_info()
    assert (info.hits, info.misses) == (1, 1)


# ---------- freeze / конвеєр ----------


def test_freeze_deep() -> None:
    frozen = core.freeze({"a": [1, {"b": {2, 3}}]})
    assert frozen["a"] == (1, core.freeze({"b": frozenset({2, 3})}))
    with pytest.raises(TypeError):
        frozen["a"] = 1


def test_order_from_dict_and_pipeline() -> None:
    raw = [
        {"id": 1, "paid": True, "items": [{"sku": "A", "price": 10, "qty": 1}]},
        {"id": 2, "paid": True, "items": [{"sku": "B", "price": 99, "qty": 2}]},
        {"id": 3, "paid": False, "items": [{"sku": "C", "price": 500, "qty": 1}]},
    ]
    orders = [core.order_from_dict(r) for r in raw]
    assert [o.id for o in core.top_paid_orders(orders, 5)] == [2, 1]
    assert raw[0]["items"] == [{"sku": "A", "price": 10, "qty": 1}]


def test_top_expensive_items(order: Order) -> None:
    assert core.top_expensive_items(order.items, 1) == (Item("A1", 50.0, 2),)
    assert core.source(order.meta) == "fb_ads"
    assert core.source(make_meta()) == "unknown"
