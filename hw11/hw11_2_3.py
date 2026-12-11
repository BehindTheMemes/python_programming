### Задание 2. Блокировка редактирования

# Реализуйте класс `EditableText(text)`. У него есть атрибут `text` и метод `replace(old, new)`, 
# который заменяет подстроку в тексте. Добавьте метод `locked()`, возвращающий контекст-менеджер.

    # - Внутри `with doc.locked():` любой вызов `replace` должен бросать `RuntimeError('документ заблокирован')`.
    # - После успешного выхода из блока документ снова можно менять.
    # - После исключения в теле блока документ тоже обязан разблокироваться.
    # - Контекст-менеджер должен вернуть сам документ в `as current`.

# Не используйте глобальную переменную: признак блокировки должен храниться внутри объекта. 
# Можно реализовать менеджер отдельным внутренним классом.

# Задание 2: ваше решение здесь

from contextlib import contextmanager


class EditableText:
    def __init__(self, text):
        self.text = text
        self._lock_count = 0

    def replace(self, old, new):
        if self._lock_count > 0:
            raise RuntimeError('документ заблокирован')
        self.text = self.text.replace(old, new)

    @contextmanager
    def locked(self):
        self._lock_count += 1
        try:
            yield self
        finally:
            self._lock_count -= 1

doc = EditableText('кот и котенок')
doc.replace('кот', 'пёс')
assert doc.text == 'пёс и пёсенок'

try:
    with doc.locked() as current:
        assert current is doc
        doc.replace('пёс', 'кот')
    assert False, 'ожидали RuntimeError'
except RuntimeError as e:
    assert str(e) == 'документ заблокирован'

assert doc.text == 'пёс и пёсенок'
doc.replace('пёс', 'кот')
assert doc.text == 'кот и котенок'

try:
    with doc.locked():
        raise ValueError('ошибка в другом коде')
except ValueError:
    pass
doc.replace('котенок', 'щенок')
assert doc.text == 'кот и щенок'

print('задание 2: OK')

### Задание 3*. Вложенные блокировки

# Сделайте так, чтобы вложенные `with doc.locked():` работали корректно: после выхода из внутреннего блока 
# документ должен оставаться заблокированным, пока не завершился внешний. Добавьте собственный `assert`, который это проверяет. 
# Подсказка: булева переменная недостаточна; пригодится счетчик глубины.

doc = EditableText('кот')

with doc.locked():
    with doc.locked():
        pass

    try:
        doc.replace('кот', 'пёс')
    except RuntimeError as error:
        assert str(error) == 'документ заблокирован'
    else:
        raise AssertionError('Документ разблокировался до выхода из внешнего блока')

    assert doc.text == 'кот'

doc.replace('кот', 'пёс')
assert doc.text == 'пёс'

print('задание 3: OK')