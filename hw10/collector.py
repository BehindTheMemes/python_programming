# Задание 4*. Сборщик ошибок для пакетной обработки

# При обработке большого пакета данных (строки файла, письма, платежи) обычно нельзя останавливаться на первой ошибке. 
# Нужно обработать все, что получается, а в конце сообщить обо всех ошибках сразу. 
# В файле `hw11/collector.py` напишите класс `ErrorCollector(*exc_types)`:
    # - `collector.catch(item)` это контекст-менеджер. Он перехватывает исключения указанных типов (по умолчанию `Exception`), 
        # добавляет к исключению заметку `при обработке <repr(item)>` через `add_note` и сохраняет пару `(item, исключение)` 
        # в `collector.errors`. Исключения **других** типов пролетают насквозь;
    # - `bool(collector)` показывает, были ли ошибки;
    # - `raise_if_any(message=...)` бросает `ExceptionGroup` со всеми собранными исключениями, 
        # а если ошибок не было, ничего не делает.

from contextlib import contextmanager, suppress


class ErrorCollector:
    def __init__(self, *exc_types):
        self.exc_types = exc_types or (Exception,)
        self.errors = []                       # пары (item, исключение)

    @contextmanager
    def catch(self, item):
        try:
            yield self
        except self.exc_types as e:            # чужие типы пролетают насквозь
            e.add_note(f'при обработке {item!r}')
            self.errors.append((item, e))

    def __bool__(self):
        return bool(self.errors)

    def __len__(self):
        return len(self.errors)

    def raise_if_any(self, message='при пакетной обработке возникли ошибки'):
        if self.errors:
            # BaseExceptionGroup сам станет ExceptionGroup, если все исключения - Exception,
            # и не упадет, если ловили, например, KeyboardInterrupt
            raise BaseExceptionGroup(message, [e for _, e in self.errors])


def _parse_row(header, line):
    parts = line.split(',')
    if len(parts) != len(header):
        raise ValueError(f'неверное число полей: {len(parts)} вместо {len(header)}')
    row = dict(zip(header, parts))
    row['qty'] = int(row['qty'])
    row['price'] = float(row['price'])
    return row


def read_sales(path, collector=None):
    """Генератор словарей-продаж. Битые строки пропускает и, если передан collector,
    сохраняет в нем ((номер строки, текст строки), исключение)."""
    with open(path, encoding='utf-8') as f:
        header = None
        for lineno, line in enumerate(f, 1):
            line = line.rstrip('\r\n')
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            if header is None:
                header = line.split(',')
                continue
            row = None
            if collector is None:
                on_error = suppress(ValueError, KeyError)
            else:
                on_error = collector.catch((lineno, line))
            with on_error:
                row = _parse_row(header, line)
            if row is not None:
                yield row                     # yield вне catch: чужие ошибки не глотаем

if __name__ == '__main__':
    def process(x):
        if x < 0:
            raise ValueError(f'отрицательное число {x}')
        if x == 0:
            raise ZeroDivisionError('деление на ноль')
        return 10 / x

    collector = ErrorCollector(ValueError, ZeroDivisionError)
    results = []
    for x in [5, -1, 2, 0, -7]:
        with collector.catch(x):
            results.append(process(x))

    assert results == [2.0, 5.0] and bool(collector)
    assert [item for item, _ in collector.errors] == [-1, 0, -7]
    assert collector.errors[0][1].__notes__ == ['при обработке -1']

    try:
        with ErrorCollector(ValueError).catch('x'):
            raise TypeError('не наш тип')
        assert False
    except TypeError:
        pass

    got = {}
    try:
        collector.raise_if_any()
    except* ValueError as eg:
        got['value'] = len(eg.exceptions)
    except* ZeroDivisionError as eg:
        got['zero'] = len(eg.exceptions)
    assert got == {'value': 2, 'zero': 1}

    ErrorCollector().raise_if_any()          # ошибок нет, ничего не происходит

    # Используйте `ErrorCollector`, чтобы переписать `read_sales` из ДЗ к лекциям 6-7: 
    # битые строки собираются в коллектор, а не в список `errors`. 
    # В комментарии сравните два подхода.

    from pathlib import Path
    from tempfile import TemporaryDirectory

    sample = '''# выгрузка продаж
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
    with TemporaryDirectory() as directory:
        path = Path(directory) / 'sales_sample.csv'
        path.write_text(sample, encoding='utf-8')
        sales_errors = ErrorCollector(ValueError, KeyError)
        rows = list(read_sales(path, sales_errors))
        assert len(rows) == 5
        assert [lineno for (lineno, _), _ in sales_errors.errors] == [8, 11]
        assert list(read_sales(path)) == rows

        try:
            sales_errors.raise_if_any('битые строки в CSV')
        except ExceptionGroup as group:
            assert group.message == 'битые строки в CSV'
            assert group.exceptions == tuple(e for _, e in sales_errors.errors)
            assert all(isinstance(e, ValueError) for e in group.exceptions)
        else:
            raise AssertionError('ожидали ExceptionGroup')

    # Сравнение подходов:
    # - Список хранил только (номер, строку), а коллектор хранит само исключение с заметкой,
    # поэтому видно, что не так и где.
    # - Логика "поймать -> записать -> пропустить" ушла из read_sales в переиспользуемый коллектор.
    # - raise_if_any() отдает все ошибки одним ExceptionGroup, их можно разобрать через except*.
    # - Минус: исключения с трейсбеками занимают больше памяти, чем список кортежей.