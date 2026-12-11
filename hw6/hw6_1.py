# Задание 1. Ленивая обработка выгрузки продаж

# Напишите набор функций-этапов для обработки CSV-выгрузки продаж. Файл может быть больше оперативной памяти, поэтому все этапы, 
# кроме итоговых загрузок, должны быть генераторами. Модуль csv использовать можно, но и split(',') достаточно.

# Формат файла: первая непустая и не-комментарная строка это заголовок date,category,product,qty,price. 
# Строки, начинающиеся с #, и пустые строки пропускаются. Файл упорядочен по дате.

# Функции:
# read_sales(path, errors=None): генератор словарей вида {'date': '2026-10-01', 'category': 'food', 'product': 'tea', 'qty': 3, 'price': 120.5}. 
    #  Битые строки (не то число полей, нечисловые qty или price) пропускаются. Если передан список errors, в него добавляется пара (номер строки в файле, текст строки);
# daily_revenue(rows): генератор пар (дата, выручка за день), выручка округлена до 2 знаков. 
    # Используйте то, что файл упорядочен по дате;
# running_revenue(daily): генератор пар (дата, выручка нарастающим итогом);
# revenue_by_category(rows): словарь {категория: выручка};
# best_days(daily, n=3): список из n самых прибыльных дней, по убыванию выручки. 
    # Подумайте, как сделать это без сортировки всех дней (подсказка: модуль heapq).

import heapq
import random
import tracemalloc
from itertools import groupby
from datetime import date, timedelta


def read_sales(path, errors=None):
    """Генератор словарей-продаж. Битые строки пропускает и, если передан errors,
    кладёт в него пары (номер строки в файле, текст строки)."""
    with open(path, encoding='utf-8') as f:            # файловый объект сам ленивый итератор
        header = None
        for lineno, line in enumerate(f, 1):           # нумерация с 1, как в редакторе
            line = line.rstrip('\r\n')
            if not line.strip() or line.lstrip().startswith('#'):
                continue                               # пустые строки и комментарии
            if header is None:                         # первая «настоящая» строка это заголовок
                header = line.split(',')
                continue
            parts = line.split(',')
            try:
                if len(parts) != len(header):
                    raise ValueError('неверное число полей')
                row = dict(zip(header, parts))
                row['qty'] = int(row['qty'])
                row['price'] = float(row['price'])
            except (ValueError, KeyError):
                if errors is not None:
                    errors.append((lineno, line))
                continue
            yield row


def daily_revenue(rows):
    """Генератор пар (дата, выручка за день). Файл упорядочен по дате,
    поэтому groupby собирает каждый день в одну группу, и в памяти только текущий день."""
    for day, group in groupby(rows, key=lambda r: r['date']):
        yield day, round(sum(r['qty'] * r['price'] for r in group), 2)


def running_revenue(daily):
    """Генератор пар (дата, выручка нарастающим итогом).
    (Можно и через itertools.accumulate, но тогда пришлось бы
    протаскивать дату через пары; явный цикл проще.)"""
    total = 0
    for day, revenue in daily:
        total += revenue
        yield day, round(total, 2)    # выдача нарастающего итога с округлением до двух знаков


def revenue_by_category(rows):
    """Итоговый агрегат: {категория: выручка}. Память O(число категорий)."""
    result = {}
    for r in rows:
        result[r['category']] = result.get(r['category'], 0) + r['qty'] * r['price']
    return {cat: round(v, 2) for cat, v in result.items()}


def best_days(daily, n=3):
    """n самых прибыльных дней по убыванию выручки.
    heapq.nlargest держит кучу всего из n элементов: O(n) памяти и O(D·log n) времени,
    вместо sorted(...)[:n], которому нужны все D дней в памяти и O(D·log D)."""
    return heapq.nlargest(n, daily, key=lambda pair: pair[1])

###

SAMPLE = '''# выгрузка продаж
date,category,product,qty,price

2026-10-01,books,Dune,2,500
2026-10-01,food,tea,3,120.5
2026-10-02,books,Solaris,1,450
# комментарий посреди файла
2026-10-02,food,coffee,много,300
2026-10-02,toys,ball,4,250
2026-10-03,food,tea,10,120.5
2026-10-03,books,Dune
'''

if __name__ == '__main__':
    import types
    with open('sales_sample.csv', 'w', encoding='utf-8') as f:
        f.write(SAMPLE)

    errors = []
    rows = list(read_sales('sales_sample.csv', errors))
    assert len(rows) == 5
    assert rows[1] == {'date': '2026-10-01', 'category': 'food', 'product': 'tea', 'qty': 3, 'price': 120.5}
    assert [no for no, _ in errors] == [8, 11]

    daily = list(daily_revenue(read_sales('sales_sample.csv')))
    assert daily == [('2026-10-01', 1361.5), ('2026-10-02', 1450.0), ('2026-10-03', 1205.0)]
    assert list(running_revenue(iter(daily))) == [
        ('2026-10-01', 1361.5), ('2026-10-02', 2811.5), ('2026-10-03', 4016.5)]
    assert revenue_by_category(read_sales('sales_sample.csv')) == {
        'books': 1450.0, 'food': 1566.5, 'toys': 1000.0}
    assert best_days(daily_revenue(read_sales('sales_sample.csv')), 2) == [
        ('2026-10-02', 1450.0), ('2026-10-01', 1361.5)]
    assert isinstance(read_sales('sales_sample.csv'), types.GeneratorType)
    assert isinstance(daily_revenue([]), types.GeneratorType)

# Проверка на большом файле. 
# Сгенерируйте выгрузку за год (около 1 млн строк, 30 МБ) скриптом ниже и измерьте через tracemalloc пик памяти для best_days(daily_revenue(read_sales('sales_big.csv'))). 
# Пик должен быть меньше 1 МБ. Результат замера запишите в комментарий.

def make_big(path='sales_big.csv', days=365, rows_per_day=3000):
    random.seed(0)
    cats = {'books': ['Dune', 'Solaris'], 'food': ['tea', 'coffee'], 'toys': ['ball', 'lego']}
    start = date(2025, 1, 1)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('date,category,product,qty,price\n')
        for d in range(days):
            day = (start + timedelta(days=d)).isoformat()
            for _ in range(rows_per_day):
                c = random.choice(list(cats))
                qty = random.randint(1, 5) if random.random() > 0.001 else 'oops'
                f.write(f'{day},{c},{random.choice(cats[c])},{qty},{random.randint(50, 900)}\n')


if __name__ == '__main__':
    make_big()

    tracemalloc.start()
    result = best_days(daily_revenue(read_sales('sales_big.csv')))
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print('Лучшие дни:', result)
    print(f'Пик памяти: {peak / 1024:.1f} КБ')

# Лучшие дни: [('2025-06-28', 4418529.0), ('2025-07-14', 4417593.0), ('2025-11-27', 4405766.0)]
# Пик памяти: 160.6 КБ

# В комментарии ответьте: 
    # почему daily_revenue дал бы неправильный результат на неупорядоченном файле?
        # groupby объединяет только ПОДРЯД идущие элементы с одинаковым ключом, 
        # и при смене ключа начинается новая группа.
        # Если дни перемешаны, например 01, 02, 01, то один и тот же
        # день выдаётся несколько раз с частичными суммами:
        # ('01', x), ('02', y), ('01', z). 
        # Общая сумма всех продаж сохранится, но running_revenue выдаст
        # несколько промежуточных итогов для одной даты.
        # best_days может вернуть один день дважды или пропустить
        # самый прибыльный день, если его выручка разбилась на части.
    
    # и как бы вы решили задачу в этом случае (какой ценой по памяти)?
        # 1) Словарь-аккумулятор {дата: сумма} за один проход (как revenue_by_category).
            # Память O(D), где D это число РАЗНЫХ дней, а не строк. За год это 365 ключей,
            # и десятки КБ. Минус: функция перестаёт быть по-настоящему потоковой,
            # потому что первый результат появится только после чтения всего файла.
            # Для выдачи по порядку дат в конце нужен sorted(d.items()) (O(D log D)).
        # 2) sorted(rows, key=date) + groupby 
            # Требует держать в памяти ВСЕ строки, то есть O(N).
            # Для файла больше оперативной памяти это не подходит.
        # 3) Внешняя сортировка
            # (разбить файл на отсортированные куски на диске и слить их через
            # heapq.merge) и потом прежний groupby. Память O(размер куска),
            # цена --- дополнительное место на диске и лишние проходы по данным.