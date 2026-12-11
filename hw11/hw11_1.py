### Задание 1. Временная подмена атрибутов

# Напишите контекст-менеджер `temporary_attrs(obj, **changes)`. На время блока он меняет атрибуты объекта, 
# а после блока **всегда** восстанавливает исходное состояние. 
# Можно написать класс или функцию с `@contextmanager`.

# Требования:
    # - в `as current` возвращается сам `obj`;
    # - атрибут, которого не было до блока, после блока должен быть удален;
    # - если атрибут был в словаре экземпляра, после блока вернуть прежнее значение;
    # - если атрибут был только в классе, после блока он снова должен браться из класса, 
    # а не остаться скопированным в экземпляр;
    # - восстановление происходит и после исключения;
    # - если установить один из атрибутов нельзя, уже измененные атрибуты 
    # тоже откатываются, а ошибка идет дальше.

# Подсказка: значение атрибута и факт наличия атрибута именно в экземпляре — разные вещи. 
# Для обычного объекта словарь экземпляра можно посмотреть через `vars(obj)`.

# Задание 1: ваше решение здесь

from contextlib import contextmanager, suppress
from inspect import getattr_static, isdatadescriptor


@contextmanager
def temporary_attrs(obj, **changes):
    missing = object()
    saved = []

    try:
        instance_attrs = vars(obj)
    except TypeError:
        instance_attrs = {}  # У объекта с __slots__ может не быть __dict__.

    try:
        for name, new_value in changes.items():
            class_attr = getattr_static(type(obj), name, missing)

            if isdatadescriptor(class_attr):
                # Например, значение слота хранится отдельно от vars(obj).
                old_value = getattr(obj, name, missing)
            else:
                old_value = instance_attrs.get(name, missing)

            setattr(obj, name, new_value)
            saved.append((name, old_value))

        yield obj
    finally:
        for name, old_value in reversed(saved):
            if old_value is missing:
                # Внутри блока временный атрибут могли уже удалить.
                with suppress(AttributeError):
                    delattr(obj, name)
            else:
                setattr(obj, name, old_value)


class Settings:
    debug = False

    def __init__(self):
        self.timeout = 10

s = Settings()
with temporary_attrs(s, timeout=1, debug=True, region='eu') as current:
    assert current is s
    assert (s.timeout, s.debug, s.region) == (1, True, 'eu')

assert s.timeout == 10
assert s.debug is False
assert not hasattr(s, 'region')
assert 'debug' not in vars(s)

try:
    with temporary_attrs(s, timeout=0):
        raise RuntimeError('упали')
except RuntimeError:
    pass
assert s.timeout == 10

class Slotted:
    __slots__ = ('a',)

    def __init__(self):
        self.a = 1

sl = Slotted()
try:
    with temporary_attrs(sl, a=2, b=3):
        assert False, 'тело не должно выполниться'
except AttributeError:
    pass
assert sl.a == 1

print('задание 1: OK')


# В 2–3 предложениях ответьте: почему недостаточно сохранить `old_value = getattr(obj, name)` 
# и затем сделать # `setattr(obj, name, old_value)`? 
# Подсказка: вспомните атрибут `Settings.debug` и разницу между классом и экземпляром.
    # До блока getattr(s, 'debug') вернёт False из класса Settings, 
    # хотя в vars(s) ключа 'debug' нет. Если при выходе выполнить setattr(s, 'debug', False), 
    # у экземпляра останется собственный атрибут, который скроет последующие изменения Settings.debug. 
    # Поэтому при выходе нужно удалить временный s.debug, чтобы значение снова бралось из класса.
