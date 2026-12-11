# Задание 2. Загрузчик конфига с понятными ошибками

# В файле `hw11/config.py` напишите функцию `load_config(path, schema)`. Она читает файл формата `ключ = значение` 
# (пустые строки и строки с `#` пропускаются) и возвращает словарь, приведенный к типам из `schema`, 
# например `{'host': str, 'port': int, 'debug': bool, 'timeout': float}`. Ключи, которых нет в схеме, игнорируются.

# Для `bool` допустимы значения `true/false`, `yes/no`, `1/0` в любом регистре. 
# Обратите внимание, что `bool('false')` в Python равно `True`.

# Исключения:
    # - `ConfigError(Exception)`: базовое;
    # - `ConfigNotFoundError`: файла нет. Ловится и как `ConfigError`, и как `FileNotFoundError`. 
        # Исходная ошибка ОС сохраняется в `__cause__`. Сообщение содержит путь;
    # - `ConfigSyntaxError`: строка без `=` или с пустым ключом. Атрибуты `lineno` (номер строки в файле) 
        # и `line` (текст строки без пробелов по краям);
    # - `MissingKeyError`: в файле нет ключа из схемы. Атрибут `key`;
    # - `InvalidValueError`: значение не приводится к типу. Ловится и как `ConfigError`, и как `ValueError`.
        # Атрибуты `key`, `value` (исходная строка), `expected` (тип).
        # Если приведение упало с исключением, оно сохраняется в `__cause__`.

# Функция бросает **первую** найденную ошибку: сначала проверяется синтаксис всего файла, 
# затем ключи схемы в порядке их объявления.

import errno
import os

class ConfigError(Exception):
    """Базовое исключение для загрузчика конфига."""


class ConfigNotFoundError(ConfigError, FileNotFoundError):
    def __init__(self, path):
        self.path = path
        # сохраняем "честные" атрибуты OSError: errno, strerror, filename
        super().__init__(errno.ENOENT, os.strerror(errno.ENOENT), path)

    def __str__(self):
        # иначе OSError.__str__ выдаст '[Errno 2] No such file or directory: ...'
        return f'файл конфига не найден: {self.path}'


class ConfigSyntaxError(ConfigError):
    def __init__(self, lineno, line):
        self.lineno = lineno
        self.line = line
        super().__init__(f'строка {lineno}: ожидается "ключ = значение", получено {line!r}')


class MissingKeyError(ConfigError):
    def __init__(self, key):
        self.key = key
        super().__init__(f'в конфиге нет обязательного ключа {key!r}')


class InvalidValueError(ConfigError, ValueError):
    def __init__(self, key, value, expected):
        self.key = key
        self.value = value
        self.expected = expected
        super().__init__(
            f'ключ {key!r}: значение {value!r} не приводится к типу {expected.__name__}'
        )


_TRUE = {'true', 'yes', '1'}
_FALSE = {'false', 'no', '0'}


def _to_bool(value):
    low = value.lower()
    if low in _TRUE:
        return True
    if low in _FALSE:
        return False
    raise ValueError(f'не булево значение: {value!r}')


def _convert(key, value, expected):
    converter = _to_bool if expected is bool else expected
    try:
        return converter(value)
    except Exception as e:
        raise InvalidValueError(key, value, expected) from e


def _parse(lines):
    """Возвращает (словарь сырых значений, список синтаксических ошибок)."""
    raw, errors = {}, []
    for lineno, line in enumerate(lines, start=1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        key, sep, value = line.partition('=')
        key = key.strip()
        if not sep or not key:
            errors.append(ConfigSyntaxError(lineno, line))
            continue
        raw[key] = value.strip()
    return raw, errors


def load_config(path, schema, strict=True):
    try:
        with open(path, encoding='utf-8') as f:
            raw, errors = _parse(f)
    except FileNotFoundError as e:
        error = ConfigNotFoundError(path)
        if strict:
            raise error from e
        error.__cause__ = e
        raise ExceptionGroup(f'ошибка чтения конфига {path}', [error]) from e

    if strict and errors:
        raise errors[0]

    result = {}
    for key, expected in schema.items():   # порядок объявления в схеме
        try:
            if key not in raw:
                raise MissingKeyError(key)
            result[key] = _convert(key, raw[key], expected)
        except ConfigError as e:
            if strict:
                raise
            errors.append(e)

    if errors:
        raise ExceptionGroup(f'в конфиге {path} найдено ошибок: {len(errors)}', errors)
    return result

if __name__ == '__main__':
    from decimal import Decimal, InvalidOperation
    from pathlib import Path
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as directory:
        folder = Path(directory)
        SCHEMA = {'host': str, 'port': int, 'debug': bool, 'timeout': float}

        with open(folder / 'good.cfg', 'w', encoding='utf-8') as f:
            f.write('# сервер\nhost = localhost\nport = 8080\n\ndebug = yes\ntimeout = 2.5\nextra = ignored\n')
        assert load_config(folder / 'good.cfg', SCHEMA) == {
            'host': 'localhost', 'port': 8080, 'debug': True, 'timeout': 2.5}

        try:
            load_config(folder / 'nope.cfg', SCHEMA)
            assert False
        except ConfigNotFoundError as e:
            assert isinstance(e, FileNotFoundError) and isinstance(e, ConfigError)
            assert isinstance(e.__cause__, FileNotFoundError) and 'nope.cfg' in str(e)

        with open(folder / 'bad.cfg', 'w', encoding='utf-8') as f:
            f.write('host = localhost\nport = eighty\nэто не строка конфига\ndebug = maybe\n')
        try:
            load_config(folder / 'bad.cfg', SCHEMA)
            assert False
        except ConfigSyntaxError as e:
            assert (e.lineno, e.line) == (3, 'это не строка конфига')

        with open(folder / 'bad2.cfg', 'w', encoding='utf-8') as f:
            f.write('host = localhost\nport = eighty\ndebug = no\n')
        try:
            load_config(folder / 'bad2.cfg', SCHEMA)
            assert False
        except InvalidValueError as e:
            assert (e.key, e.value, e.expected) == ('port', 'eighty', int)
            assert isinstance(e.__cause__, ValueError) and isinstance(e, ValueError)

        with open(folder / 'bad3.cfg', 'w', encoding='utf-8') as f:
            f.write('host = localhost\nport = 80\ndebug = no\n')
        try:
            load_config(folder / 'bad3.cfg', SCHEMA)
            assert False
        except MissingKeyError as e:
            assert e.key == 'timeout'

        # В комментарии ответьте:
        # 1. Почему для `ConfigNotFoundError` нужен `from e`, а не `from None`?
            # FileNotFoundError от ОС - это не деталь реализации, а настоящая причина ошибки:
            # в нем errno, strerror и точный путь, который пытались открыть. from e сохраняет его
            # в __cause__, и благодаря этому видна цепочка "причина -> наша ошибка". 
            # from None скрыл бы эту информацию, которая необходима для диагностики (нет файла? не та папка?).

        # 2. Если унаследовать `ConfigNotFoundError` от `FileNotFoundError`, `str(e)` может выглядеть неожиданно. 
        # Проверьте, что выводит `str(e)` при наследовании от `OSError`, 
        # и объясните, как вы добились понятного сообщения.
            # OSError особым образом разбирает аргументы: если передать (errno, strerror, filename),
            # то str(e) будет "[Errno 2] No such file or directory: 'nope.cfg'", а не наше сообщение.
            # Чтобы сообщение было понятным, я передал в super().__init__ корректные
            # (ENOENT, strerror, path), поэтому e.errno и e.filename сработали как обычно,
            # и переопределил __str__, чтобы он возвращал "файл конфига не найден: <путь>".


        # 2*. Добавьте параметр `strict=True`. При `strict=False` функция не останавливается на первой ошибке, 
        # а собирает **все** и бросает их одним `ExceptionGroup`. Вызывающий код обрабатывает их через `except*`:

        caught = []
        try:
            load_config(folder / 'bad.cfg', SCHEMA, strict=False)
        except* ConfigSyntaxError as eg:
            caught.append(('syntax', [e.lineno for e in eg.exceptions]))
        except* InvalidValueError as eg:
            caught.append(('value', sorted(e.key for e in eg.exceptions)))
        except* MissingKeyError as eg:
            caught.append(('missing', [e.key for e in eg.exceptions]))
        assert sorted(caught) == [('missing', ['timeout']), ('syntax', [3]), ('value', ['debug', 'port'])]

        # Варианты bool и знак равенства внутри значения.
        path = folder / 'extra.cfg'
        for raw, expected in [('TrUe', True), ('FaLsE', False), ('YES', True),
                              ('no', False), ('1', True), ('0', False)]:
            path.write_text(f'debug = {raw}\ntext = a=b\n', encoding='utf-8')
            assert load_config(path, {'debug': bool, 'text': str}) == {
                'debug': expected, 'text': 'a=b'}

        # Decimal выбрасывает InvalidOperation при неверном числе.
        path.write_text('price = неверно\n', encoding='utf-8')
        try:
            load_config(path, {'price': Decimal})
        except InvalidValueError as e:
            assert (e.key, e.value, e.expected) == ('price', 'неверно', Decimal)
            assert isinstance(e.__cause__, InvalidOperation)
        else:
            raise AssertionError('ожидали InvalidValueError')

        # При strict=False даже единственную ошибку можно обработать как группу.
        try:
            load_config(folder / 'nope.cfg', {}, strict=False)
        except ExceptionGroup as group:
            assert len(group.exceptions) == 1
            error = group.exceptions[0]
            assert isinstance(error, ConfigNotFoundError)
            assert isinstance(error.__cause__, FileNotFoundError)
        else:
            raise AssertionError('ожидали ExceptionGroup')
