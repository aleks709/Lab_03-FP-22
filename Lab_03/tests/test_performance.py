"""Порівняння часу «до» (мутабельні dict) і «після» (frozen Order).

Запуск із таблицею найповільніших тестів:  python -m pytest --durations=5
"""

from __future__ import annotations

import benchmark
import legacy_mutable as legacy


def test_mutable_scenario_many_times() -> None:
    for _ in range(20_000):
        benchmark._mutable_scenario()


def test_immutable_scenario_many_times() -> None:
    for _ in range(20_000):
        benchmark._immutable_scenario()


def test_both_scenarios_give_same_subtotal() -> None:
    assert benchmark._mutable_scenario() == benchmark._immutable_scenario() == 150.0


def test_legacy_really_mutates() -> None:
    order = legacy.make_order()
    legacy.add_tag(order, "vip")
    assert "vip" in order["tags"]  # саме від цього ми й позбулися


def test_compare_returns_positive_times() -> None:
    result = benchmark.compare(number=200)
    assert len(result) == 2 and all(t > 0 for t in result.values())
