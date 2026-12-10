# Лабораторна робота №3. Незмінні структури даних (immutability) у Python

**Варіант 1 — Замовлення інтернет-магазину**

- **Незмінна модель:** `Order`, `Item`, `tags` і `meta`.
- **Pure-оновлення:** додавання товару, тегу, зміна статусу оплати.
- **Що перевіряється:** немутація, хешованість і `subtotal`.

## Структура

```
lab3/
├── main.py               # точка входу: демо оновлень + порівняння часу
├── model.py              # Item (NamedTuple), Order (@dataclass(frozen=True, slots=True)), make_meta
├── core.py               # pure-оновлення, бізнес-функції, freeze(), lru_cache
├── legacy_mutable.py     # «до»: мутабельна dict-версія (тільки для порівняння)
├── benchmark.py          # заміри часу «до/після» через timeit
├── tests/
│   ├── test_immutability.py
│   └── test_performance.py
├── requirements.txt, pyproject.toml, mypy.ini
└── README.md
```

## Модель

| Поле | Було (мутабельне) | Стало (незмінне) |
|---|---|---|
| `items` | `list[dict]` | `tuple[Item, ...]`, де `Item` — `NamedTuple` |
| `tags` | `set[str]` | `frozenset[str]` |
| `meta` | `dict[str, str]` | `MappingProxyType` над **копією** dict (`make_meta`) |
| `Order` | `dict` | `@dataclass(frozen=True, slots=True)` |

## Pure-оновлення (`core.py`)

Кожна функція повертає **новий** `Order` через `dataclasses.replace`, конкатенацію tuple або операції frozenset:

- `add_item`, `remove_item`, `change_qty` — товари;
- `add_tag`, `remove_tag` — теги;
- `set_paid` — статус оплати;
- `with_meta` — метадані;
- `apply_discount` — правило знижки повертає нове замовлення з новими цінами, тегом і записом у meta;
- `apply_updates(order, *fns)` — ланцюжок оновлень.

Додатково:
- `freeze(obj)` — глибоке заморожування вкладених структур;
- `top_paid_orders` — конвеєр ЛР2 на frozen-моделі;
- `cached_subtotal` — `functools.lru_cache`, який працює завдяки хешованості `Order`;
- `index_by_id_and_tags` — `Order` і `frozenset` як ключ у dict.

## Хешованість

`MappingProxyType` **не хешується**, тому для поля `meta` вказано `field(hash=False)`. Воно бере участь у `==`, але не в `__hash__`, тож рівні замовлення мають рівні хеші. Решта полів (`int`, `bool`, `tuple[Item]`, `frozenset`) хешовані, отже `Order` можна класти в `set` і використовувати як ключ `dict`.

## Порівняння часу «до / після»

`python -m pytest --durations=5` (сценарій: `add_item` + `add_tag` + `set_paid` + `subtotal`, 20 000 повторів):

```
0.28s call  tests/test_performance.py::test_mutable_scenario_many_times
0.20s call  tests/test_performance.py::test_immutable_scenario_many_times
```

`python main.py` (timeit, час одного сценарію):

```
mutable (dict + deepcopy)       13.01 мкс
immutable (frozen dataclass)     8.49 мкс
```

## Висновок

**Переваги незмінності:**
- функції стають референтно прозорими;
- тести не залежать від порядку виконання;
- об'єкти можна кешувати (`lru_cache`) і використовувати як ключі;
- зникає потреба в захисних `deepcopy`, через що immutable-версія тут навіть **швидша**.

**Накладні витрати:**
- кожне оновлення створює новий об'єкт;
- `MappingProxyType` не хешується і не копіюється через `deepcopy`;
- глибоке заморожування (`freeze`) коштує CPU та пам'яті під час створення.

## Запуск

```powershell
pip install -r requirements.txt
python main.py
python -m pytest -q --durations=5
python -m mypy .
python -m ruff check .
python -m black --check .
```
