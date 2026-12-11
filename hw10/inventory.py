# Задание 1. Склад: иерархия исключений и транзакции

# В файле `hw11/inventory.py` реализуйте класс `Inventory` (учет остатков товаров) и иерархию исключений к нему.

# Исключения:
    # - `InventoryError(Exception)`: базовое для модуля;
    # - `UnknownItemError`: товара нет на складе. Атрибут `sku`. Должен ловиться и как `InventoryError`, 
        # и как `LookupError`;
    # - `InsufficientStockError`: товара не хватает. Атрибуты `sku`, `requested`, `available`  
        # и вычисляемое свойство `shortage`;
    # - `InvalidQuantityError`: некорректное количество. Ловится и как `InventoryError`, 
        # и как `ValueError`.

# Методы `Inventory`:
    # - `add(sku, qty)` добавляет товар (если товара не было, он появляется);
    # - `remove(sku, qty)` списывает товар;
    # - `quantity(sku)` возвращает остаток;
    # - количество должно быть целым положительным числом, иначе `InvalidQuantityError`. 
    # Обратите внимание: `True` формально является `int`, но количеством считаться не должно;
    # - `UnknownItemError` при обращении к неизвестному товару бросается **без** контекста исходного `KeyError`;
    # - `transaction()` это контекст-менеджер: если внутри блока возникло **любое** исключение (включая `KeyboardInterrupt`), 
    # все изменения внутри блока откатываются, а исключение пробрасывается дальше.

from contextlib import contextmanager

class InventoryError(Exception):
    """Базовое исключение для всего складского модуля."""


class UnknownItemError(InventoryError, LookupError):
    def __init__(self, sku):
        self.sku = sku
        super().__init__(f'товар {sku!r} не найден на складе')


class InsufficientStockError(InventoryError):
    def __init__(self, sku, requested, available):
        self.sku = sku
        self.requested = requested
        self.available = available
        super().__init__(
            f'товара {sku!r} недостаточно: нужно {requested}, доступно {available}'
        )

    @property
    def shortage(self):
        return self.requested - self.available


class InvalidQuantityError(InventoryError, ValueError):
    pass


class Inventory:
    def __init__(self):
        self._stock = {}

    @staticmethod
    def _check_qty(qty):
        # bool наследуется от int, поэтому отсекаем его отдельно
        if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
            raise InvalidQuantityError(
                f'количество должно быть целым положительным числом, получено {qty!r}'
            )

    def quantity(self, sku):
        try:
            return self._stock[sku]
        except KeyError:
            # исходный KeyError - деталь реализации, поэтому from None
            raise UnknownItemError(sku) from None

    def add(self, sku, qty):
        self._check_qty(qty)
        self._stock[sku] = self._stock.get(sku, 0) + qty

    def remove(self, sku, qty):
        self._check_qty(qty)
        available = self.quantity(sku)   # сам бросит UnknownItemError
        if qty > available:
            raise InsufficientStockError(sku, qty, available)
        self._stock[sku] = available - qty

    @contextmanager
    def transaction(self):
        snapshot = dict(self._stock)     # снимок состояния на входе в блок
        try:
            yield self
        except BaseException:            # любое исключение, включая KeyboardInterrupt
            self._stock = snapshot
            raise

if __name__ == '__main__':
    inv = Inventory()
    inv.add('apple', 10)
    inv.add('pear', 3)
    inv.add('apple', 5)
    assert inv.quantity('apple') == 15

    for bad in (0, -1, 2.5, '3', True):
        try:
            inv.add('apple', bad)
            assert False, f'ожидали InvalidQuantityError для {bad!r}'
        except InvalidQuantityError as e:
            assert isinstance(e, ValueError) and isinstance(e, InventoryError)

    try:
        inv.remove('kiwi', 1)
        assert False
    except UnknownItemError as e:
        assert e.sku == 'kiwi' and isinstance(e, LookupError) and 'kiwi' in str(e)
        assert e.__suppress_context__ or e.__context__ is None

    try:
        inv.remove('pear', 5)
        assert False
    except InsufficientStockError as e:
        assert (e.sku, e.requested, e.available, e.shortage) == ('pear', 5, 3, 2)
    assert inv.quantity('pear') == 3

    with inv.transaction():
        inv.remove('apple', 5)
        inv.add('kiwi', 7)
    assert inv.quantity('apple') == 10 and inv.quantity('kiwi') == 7

    try:
        with inv.transaction():
            inv.remove('apple', 4)
            inv.add('plum', 2)
            inv.remove('pear', 100)
        assert False
    except InsufficientStockError:
        pass
    assert inv.quantity('apple') == 10 and inv.quantity('pear') == 3
    try:
        inv.quantity('plum')            # plum добавили внутри отмененной транзакции
        assert False
    except UnknownItemError:
        pass

    try:
        with inv.transaction():
            inv.remove('apple', 1)
            raise KeyboardInterrupt
    except KeyboardInterrupt:
        pass
    assert inv.quantity('apple') == 10


    # В комментарии (2-3 предложения): почему `UnknownItemError` полезно наследовать 
    # и от `LookupError`, а `InsufficientStockError` нет?

    # UnknownItemError по смыслу - это "не найден ключ" (как KeyError/IndexError),
    # поэтому код, который уже ловит LookupError при поиске, корректно обработает и наш случай.
    # InsufficientStockError - не ошибка поиска: товар найден, просто нарушено бизнес-правило
    # (остаток меньше запрошенного), и общий `except LookupError` не должен его перехватывать.

    # 1. Поддержите вложенные транзакции: если внутренняя транзакция упала и ошибку поймали внутри внешней, 
    # откатываются только изменения внутренней. Если упала внешняя, откатывается все, 
    # включая успешно завершенные внутренние.

    with inv.transaction():
        inv.remove('apple', 1)
        try:
            with inv.transaction():
                inv.remove('apple', 2)
                inv.remove('pear', 100)
        except InsufficientStockError:
            pass
        assert inv.quantity('apple') == 9      # откатилось только -2
    assert inv.quantity('apple') == 9

    try:
        with inv.transaction():
            inv.remove('apple', 1)
            with inv.transaction():
                inv.remove('apple', 1)
            raise RuntimeError
    except RuntimeError:
        pass
    assert inv.quantity('apple') == 9          # откатилось все

    # Списание всего остатка сохраняет товар с нулевым количеством.
    inv.remove('apple', 9)
    assert inv.quantity('apple') == 0
    try:
        inv.remove('apple', 1)
    except InsufficientStockError as e:
        assert e.available == 0 and e.shortage == 1
    else:
        raise AssertionError('ожидали InsufficientStockError')
    inv.add('apple', 2)
    assert inv.quantity('apple') == 2
