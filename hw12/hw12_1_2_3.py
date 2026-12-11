### Задание 1. Функция очистки заказов

# Напишите функцию `clean_orders(raw)`, которая получает таблицу заказов со столбцами
# `order_id`, `created_at`, `city`, `category`, `quantity`, `price`, `status`, `customer_id`
# и возвращает очищенную новую таблицу. Исходную таблицу менять нельзя.

# Требования:
    # - приведите `created_at` к типу даты;
    # - приведите названия городов к виду `Москва`, `Санкт-Петербург`, `Казань`;
    # - превратите `quantity` в число, а `price` — в число без пробелов, символа `₽` и других лишних знаков;
    # - приведите `status` к нижнему регистру без пробелов по краям;
    # - удалите строки с отсутствующей датой, городом, количеством или ценой,
    # а также с неположительным количеством или ценой;
    # - добавьте столбец `revenue = quantity * price` и сбросьте старый индекс.

import pandas as pd


def clean_orders(raw):
    orders = raw.copy()

    orders['created_at'] = pd.to_datetime(orders['created_at'], errors='coerce')

    cities = {
        'москва': 'Москва',
        'санкт-петербург': 'Санкт-Петербург',
        'казань': 'Казань',
    }
    orders['city'] = orders['city'].astype('string').str.strip().str.lower().map(cities)
    orders['status'] = orders['status'].astype('string').str.strip().str.lower()

    orders['quantity'] = pd.to_numeric(orders['quantity'], errors='coerce')

    price = (
        orders['price']
        .astype('string')
        .str.replace('−', '-', regex=False)
        .str.replace(r'(?i)(?:руб|р)\.\s*$', '', regex=True)
        .str.replace(r'[^\d.,+-]', '', regex=True)
        .str.replace(',', '.', regex=False)
    )
    orders['price'] = pd.to_numeric(price, errors='coerce')

    orders = orders.dropna(subset=['created_at', 'city', 'quantity', 'price'])
    orders = orders.loc[(orders['quantity'] > 0) & (orders['price'] > 0)].copy()

    orders['revenue'] = orders['quantity'] * orders['price']
    return orders.reset_index(drop=True)

# Проверка:

raw = pd.DataFrame({
    'order_id': [101, 102, 103, 104, 105],
    'created_at': ['2026-10-01', '2026-10-02', '2026-10-03', 'неизвестно', '2026-10-05'],
    'city': [' Москва ', 'санкт-петербург', 'Казань', 'Москва', None],
    'category': ['книги', 'игры', 'книги', 'игры', 'книги'],
    'quantity': ['2', '1', '—', '3', '1'],
    'price': ['1 250 ₽', '990 ₽', '800 ₽', '0 ₽', '500 ₽'],
    'status': [' Оплачен ', 'ОПЛАЧЕН', 'оплачен', 'отменен', 'оплачен'],
    'customer_id': [1, 2, 3, 4, 5],
})
source = raw.copy(deep=True)
clean = clean_orders(raw)

assert raw.equals(source)
assert clean.index.tolist() == [0, 1]
assert clean['order_id'].tolist() == [101, 102]
assert clean['city'].tolist() == ['Москва', 'Санкт-Петербург']
assert clean['status'].tolist() == ['оплачен', 'оплачен']
assert clean['revenue'].tolist() == [2500, 990]
assert str(clean['created_at'].dtype).startswith('datetime64')

# Проверка дробной цены и полностью пустого столбца.
example = raw.iloc[[0]].assign(price='1 250,50 руб.', status=float('nan'))
checked = clean_orders(example)

assert checked['price'].tolist() == [1250.5]
assert checked['revenue'].tolist() == [2501]
assert pd.isna(checked.loc[0, 'status'])
assert clean_orders(example.assign(city=float('nan'))).empty


### Задание 2. Отчет по городам

# Напишите функцию `city_report(orders, targets)`. В `orders` уже лежат очищенные заказы,
# в `targets` — столбцы `city`, `manager`, `target`.

# Функция должна:
    # - оставить только оплаченные заказы;
    # - для каждого города посчитать число заказов, число уникальных покупателей, выручку и средний чек;
    # - присоединить менеджера и план из `targets`;
    # - добавить `target_gap = revenue - target`;
    # - отсортировать результат по выручке по убыванию.

# Используйте `groupby`, именованные агрегации и `merge` с подходящей проверкой `validate`.
# Исходные таблицы менять нельзя.

import pandas as pd

def city_report(orders, targets):
    paid = orders.loc[orders['status'] == 'оплачен']

    report = paid.groupby('city', as_index=False, observed=True).agg(
        orders=('order_id', 'size'),
        customers=('customer_id', 'nunique'),
        revenue=('revenue', 'sum'),
        avg_check=('revenue', 'mean'),
    )

    report = report.merge(targets, on='city', how='left', validate='one_to_one')
    report['target_gap'] = report['revenue'] - report['target']

    return report.sort_values('revenue', ascending=False).reset_index(drop=True)

orders = pd.DataFrame({
    'order_id': [1, 2, 3, 4],
    'city': ['Москва', 'Москва', 'Казань', 'Санкт-Петербург'],
    'customer_id': [10, 11, 10, 12],
    'status': ['оплачен', 'оплачен', 'оплачен', 'отменен'],
    'revenue': [1500, 500, 700, 900],
})
targets = pd.DataFrame({
    'city': ['Москва', 'Санкт-Петербург', 'Казань'],
    'manager': ['Алина', 'Борис', 'Вера'],
    'target': [1800, 1000, 800],
})
orders_before = orders.copy(deep=True)
targets_before = targets.copy(deep=True)
report = city_report(orders, targets)

assert orders.equals(orders_before)
assert targets.equals(targets_before)
assert report['city'].tolist() == ['Москва', 'Казань']
moscow = report.loc[report['city'] == 'Москва'].iloc[0]
assert (moscow['orders'], moscow['customers'], moscow['revenue']) == (2, 2, 2000)
assert moscow['avg_check'] == 1000
assert moscow['manager'] == 'Алина' and moscow['target_gap'] == 200


### Задание 3*. Выручка по месяцам и категориям

# Напишите функцию `monthly_category_pivot(orders)`. Она оставляет оплаченные заказы, выделяет месяц из `created_at` и строит сводную таблицу:
# строки — месяцы, столбцы — категории, значения — сумма `revenue`. Для сочетаний месяца и категории без продаж должны стоять нули.

# Для таблицы из своего решения напишите два коротких вывода:
# в каком месяце выручка выше и какая категория сильнее всего влияет на результат.


def monthly_category_pivot(orders):
    paid = orders.loc[orders['status'] == 'оплачен'].copy()
    paid['month'] = paid['created_at'].dt.to_period('M')

    return paid.pivot_table(
        index='month',
        columns='category',
        values='revenue',
        aggfunc='sum',
        fill_value=0,
        observed=True,
    ).sort_index()

# Добавляем ноябрьский заказ только в данные для сводной таблицы.
november_order = raw.iloc[[0]].assign(
    order_id=106,
    created_at='2026-11-04',
    quantity='1',
    price='4 000 ₽',
)
raw_for_pivot = pd.concat([raw, november_order], ignore_index=True)
pivot = monthly_category_pivot(clean_orders(raw_for_pivot))

october = pd.Period('2026-10', freq='M')
november = pd.Period('2026-11', freq='M')
assert pivot.loc[october].sum() == 3490
assert pivot.loc[november].sum() == 4000
assert pivot.loc[november, 'игры'] == 0
assert pivot['книги'].sum() == 6500

print(pivot)

# Выводы:
    # 1. В ноябре 2026 года выручка выше: 4000 ₽ против 3490 ₽ в октябре.
    # 2. Наибольший вклад внесли книги – 6500 ₽ из 7490 ₽, или ~87% выручки за два месяца.