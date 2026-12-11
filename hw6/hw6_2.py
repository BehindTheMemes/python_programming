# Задание 2. Свой диапазон дат

# Напишите класс DateRange(start, stop, step=1), аналог range для дат: от start включительно до stop не включительно, step в днях. 
# Это повторение протокола итерации (лекция 6) и протокола контейнера (лекция 7).

# Требования:
    # по объекту можно пройти сколько угодно раз, и вложенные циклы по одному объекту работают правильно;
    # len(r), r[i] с отрицательными индексами и IndexError за пределами;
    # d in r работает за O(1), без перебора дат (проверка ниже на диапазоне в 3.6 млн дней должна выполняться мгновенно);
    # reversed(r) работает без создания списка всех дат;
    # step <= 0 вызывает ValueError;
    # __repr__ и __eq__.

from datetime import date, datetime, timedelta

class DateRange:
    """Аналог range для дат: [start, stop) с шагом step дней.

    Объект хранит только три значения (start, stop, step), а сами даты
    вычисляет по формуле start + i * step. Поэтому len, r[i], in и reversed
    работают за O(1) по памяти и не перебирают даты (in и r[i] к тому же за O(1) по времени).
    """

    def __init__(self, start: date, stop: date, step: int = 1) -> None:
        # datetime является подклассом date, но сравнивать его с date нельзя (TypeError),
        # поэтому принимаем только «чистые» даты.
        for name, value in (('start', start), ('stop', stop)):
            if not isinstance(value, date) or isinstance(value, datetime):
                raise TypeError(f'{name} должен быть datetime.date')
        if not isinstance(step, int) or isinstance(step, bool):
            raise TypeError('step должен быть целым числом')
        if step <= 0:
            raise ValueError('step должен быть положительным')
        self._start, self._stop, self._step = start, stop, step

    # Только чтение: объект неизменяемый, как range. 
    # Это важно, потому что ниже определён __hash__.
    @property
    def start(self) -> date:
        return self._start

    @property
    def stop(self) -> date:
        return self._stop

    @property
    def step(self) -> int:
        return self._step

    def _at(self, i: int) -> date:
        """i-я дата диапазона (без проверки границ)."""
        return self._start + timedelta(days=i * self._step)

    ### Протокол контейнера

    def __len__(self) -> int:
        days = (self._stop - self._start).days
        if days <= 0:   # пустой или «перевёрнутый» диапазон
            return 0
        return (days + self._step - 1) // self._step    # округление вверх без float

    def __contains__(self, d) -> bool:
        # O(1): попадает в границы и стоит «на шаге» от start. Ничего не перебираем.
        if not isinstance(d, date) or isinstance(d, datetime):
            return False
        if not (self._start <= d < self._stop):
            return False
        return (d - self._start).days % self._step == 0

    def __getitem__(self, index):
        if isinstance(index, slice):
            # 2*: range(len(self))[срез] сам нормализует None, отрицательные индексы
            # и выход за границы и возвращает range с готовыми start/stop/step
            idx = range(len(self))[index]
            if idx.step < 0:
                # у DateRange step > 0 по условию, обратный порядок даёт reversed()
                raise ValueError('отрицательный шаг среза не поддерживается, используйте reversed()')
            new_step = self._step * idx.step
            if not idx:
                return DateRange(self._start, self._start, new_step)    # пустой диапазон
            first, last = self._at(idx[0]), self._at(idx[-1])
            # stop = последняя дата + 1 день, а не start + idx.stop * step:
            # так мы никогда не выйдем за date.max (иначе OverflowError)
            return DateRange(first, last + timedelta(days=1), new_step)

        if not isinstance(index, int):
            raise TypeError(f'индекс должен быть int или slice, а не {type(index).__name__}')
        n = len(self)
        if index < 0:   # отрицательные индексы как у списка
            index += n
        if not 0 <= index < n:
            raise IndexError('индекс DateRange вне диапазона')
        return self._at(index)

    ### Протокол итерации

    def __iter__(self):
        # __iter__ является генератором, поэтому каждый вызов iter(r) создаёт НОВЫЙ независимый итератор.
        # Идём по индексу, а не через current += step: 
        # последняя дата + step может не поместиться в date.max.
        for i in range(len(self)):
            yield self._at(i)

    def __reversed__(self):
        # Тоже генератор: даты считаются с конца по формуле, список не создаётся.
        for i in range(len(self) - 1, -1, -1):
            yield self._at(i)

    ### Представление и сравнение

    def __repr__(self) -> str:
        # шаг 1 не показываем, как у range
        if self._step == 1:
            return f'DateRange({self._start!r}, {self._stop!r})'
        return f'DateRange({self._start!r}, {self._stop!r}, {self._step})'

    def _key(self):
        # Сравниваем как range: равны диапазоны, дающие одну и ту же последовательность дат.
        n = len(self)
        return (n,
                self._start if n > 0 else None,     # у пустых start не важен
                self._step if n > 1 else None)      # у одноэлементных не важен step

    def __eq__(self, other):
        if not isinstance(other, DateRange):
            return NotImplemented   # как Vector.__eq__ в лекции 7
        return self._key() == other._key()

    def __hash__(self) -> int:
        # После переопределия __eq__, без __hash__ объект станет нехешируемым.
        # Хеш согласован с __eq__.
        return hash(self._key())


if __name__ == '__main__':
    from datetime import date
    r = DateRange(date(2026, 10, 1), date(2026, 10, 11), 3)
    assert list(r) == [date(2026, 10, 1), date(2026, 10, 4), date(2026, 10, 7), date(2026, 10, 10)]
    assert list(r) == list(r)
    assert sum(1 for a in r for b in r) == 16
    assert len(r) == 4
    assert len(DateRange(date(2026, 1, 1), date(2026, 1, 1))) == 0
    assert len(DateRange(date(2026, 1, 5), date(2026, 1, 1))) == 0
    assert r[0] == date(2026, 10, 1) and r[-1] == date(2026, 10, 10)
    try:
        r[4]
        assert False, 'ожидали IndexError'
    except IndexError:
        pass
    assert date(2026, 10, 7) in r
    assert date(2026, 10, 8) not in r and date(2026, 10, 13) not in r
    assert list(reversed(r))[0] == date(2026, 10, 10)
    assert repr(r) == 'DateRange(datetime.date(2026, 10, 1), datetime.date(2026, 10, 11), 3)'
    assert DateRange(date(2026, 1, 1), date(2026, 1, 3)) == DateRange(date(2026, 1, 1), date(2026, 1, 3))
    big = DateRange(date(1, 1, 1), date(9999, 12, 31))
    assert date(2026, 10, 17) in big and len(big) == 3652058

# В комментарии объясните: 
    # Чем ваш класс отличается от варианта, где __iter__ возвращает self?
        # Здесь DateRange является ИТЕРИРУЕМЫМ объектом, но не ИТЕРАТОРОМ: у него нет __next__,
        # а __iter__ при каждом вызове создаёт новый генератор со своим счётчиком.
        # Сам объект хранит только start/stop/step и во время обхода не меняется.
    # и какой баг был бы во втором варианте?
        # Если __iter__ возвращает self, объект сам является итератором и хранит текущую позицию.
        # Все циклы делят одно состояние: второй list(r) вернёт [], а во вложенном цикле
        # внутренний цикл исчерпает итератор за внешний — получится 3 пары вместо 16.

# 2*. Поддержите срезы: r[1:3] и r[::2] возвращают новый DateRange, а не список. 
# Подсказка: посмотрите, что возвращает range(len(self))[срез].

    s = r[1:3]
    assert isinstance(s, DateRange) and list(s) == [date(2026, 10, 4), date(2026, 10, 7)]
    assert list(r[::2]) == [date(2026, 10, 1), date(2026, 10, 7)]

    # step <= 0
    try:
        DateRange(date(2026, 1, 1), date(2026, 2, 1), 0)
        assert False, 'ожидали ValueError'
    except ValueError:
        pass
    print('Все тесты пройдены')