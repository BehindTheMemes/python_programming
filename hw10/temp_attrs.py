# Задание 3. Временная подмена атрибутов

# В файле `hw11/temp_attrs.py` напишите контекст-менеджер `temporary_attrs(obj, **changes)`. Он на время блока `with` 
# устанавливает объекту атрибуты, а после блока **в любом случае**, даже при исключении, возвращает все как было. 
# Так в тестах временно подменяют настройки или функции (позже вы увидите то же самое в `unittest.mock.patch`).

# Требования:
    # - атрибуты, которых у объекта не было, после блока удаляются;
    # - блок возвращает сам объект (`as obj`);
    # - если один из атрибутов установить не удалось (например, из-за `__slots__`), уже установленные откатываются, а исключение пробрасывается;
    # - **главная тонкость, вспомните лекцию 4:** если атрибут жил в **классе**, а не в экземпляре, то после блока он снова должен браться из класса. Если просто сделать `setattr(obj, name, старое_значение)`, у экземпляра появится собственный атрибут, который затенит атрибут класса. Проверка `'debug' not in vars(s)` это ловит.

import inspect
from contextlib import contextmanager

_MISSING = object() # маркер "своего атрибута не было"


def _own_value(obj, name):
    """Значение, которое хранится в самом объекте (не в классе), иначе _MISSING."""
    # У слота или свойства с сеттером значение может храниться под другим именем.
    descriptor = inspect.getattr_static(type(obj), name, None)
    if inspect.isdatadescriptor(descriptor):
        return getattr(obj, name, _MISSING)

    own = getattr(obj, '__dict__', None)
    if own is not None and name in own:
        return own[name]
    return _MISSING


def _restore(obj, name, old):
    if old is _MISSING:
        try:
            delattr(obj, name)  # снова виден атрибут класса (или его нет вовсе)
        except AttributeError:
            pass
    else:
        setattr(obj, name, old)


@contextmanager
def temporary_attrs(obj, /, **changes):
    saved = []  # (имя, старое значение) для уже установленных
    try:
        for name, value in changes.items():
            old = _own_value(obj, name)
            setattr(obj, name, value)   # может упасть, например из-за __slots__
            saved.append((name, old))
        yield obj
    finally:
        for name, old in reversed(saved):
            _restore(obj, name, old)

if __name__ == '__main__':
    class Settings:
        debug = False   # атрибут класса

        def __init__(self):
            self.timeout = 10   # атрибут экземпляра

    s = Settings()
    with temporary_attrs(s, timeout=1, debug=True, region='eu') as obj:
        assert obj is s and (s.timeout, s.debug, s.region) == (1, True, 'eu')
    assert s.timeout == 10 and s.debug is False and not hasattr(s, 'region')
    assert 'debug' not in vars(s)       # атрибут снова берется из класса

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
        with temporary_attrs(sl, a=2, b=3): # b нельзя создать
            assert False, 'тело не должно выполниться'
    except AttributeError:
        pass
    assert sl.a == 1

    import math
    with temporary_attrs(math, pi=3):
        assert math.pi == 3
    assert math.pi != 3

    # Можно писать через класс или через `@contextmanager`. 
    # В комментарии объясните, почему внутри обязателен `try`/`finally`.
        # В @contextmanager исключение из блока with "вбрасывается" в генератор в точке yield.
        # Без try/finally код после yield просто не выполнится, и подмененные атрибуты останутся
        # навсегда. finally гарантирует откат в любом случае: при обычном выходе, при исключении
        # в теле блока и при ошибке посреди установки атрибутов (тогда откатываются 
        # уже установленные), а само исключение после отката пробрасывается дальше.


    # Свойство с сеттером должно восстановиться даже при исключении в теле with.
    class Timer:
        def __init__(self):
            self._timeout = 10

        @property
        def timeout(self):
            return self._timeout

        @timeout.setter
        def timeout(self, value):
            self._timeout = value

    timer = Timer()
    try:
        with temporary_attrs(timer, timeout=1):
            assert timer.timeout == 1
            raise RuntimeError('ошибка внутри with')
    except RuntimeError:
        pass
    assert timer.timeout == 10
    assert 'timeout' not in vars(timer)

    # Слот без начального значения снова становится пустым.
    del sl.a
    with temporary_attrs(sl, a=5):
        assert sl.a == 5
    assert not hasattr(sl, 'a')
