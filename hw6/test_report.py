# Тесты к report.py / report_fixed.py.

# Запуск:
    # python test_report.py report --- исходная версия, все проверки падают
    # python test_report.py report_fixed --- исправленная версия, все проверки проходят

import importlib
import os
import sys
import tempfile
import tracemalloc
import warnings

module = importlib.import_module(sys.argv[1] if len(sys.argv) > 1 else 'report_fixed')

TEST_DATA = 'anna,100\nbob,50\n\nanna,700\nkate,300\nbob,30\n'
TMP = tempfile.mkdtemp()

def make_file(text, name='orders.txt'):
    path = os.path.join(TMP, name)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    return path

# 1. read_orders: генератор возвращается из-под with, и файл уже закрыт
def test_read_orders_file_is_open():
    path = make_file(TEST_DATA)
    assert list(module.read_orders(path)) == [
        ['anna', '100'], ['bob', '50'], ['anna', '700'], ['kate', '300'], ['bob', '30']]

# 2. build_report: один генератор на несколько проходов
def test_build_report_each_pass_gets_fresh_data():
    path = make_file(TEST_DATA)
    original = module.read_orders

    def correct_read_orders(p):               
        with open(p, encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    yield line.strip().split(',')

    module.read_orders = correct_read_orders
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            report = module.build_report(path, ['anna'], [10_000])
    finally:
        module.read_orders = original
    assert report['orders'] == 5
    assert report['totals'] != {}, 'генератор исчерпан подсчётом count'

# 3. totals_by_user: groupby на неотсортированных данных
def test_totals_unsorted_users():
    orders = [['anna', '100'], ['bob', '50'], ['anna', '700']]
    assert module.totals_by_user(orders) == {'anna': 800.0, 'bob': 50.0}

# 4. has_large_orders: bool(генератор) всегда True
def test_has_large_orders_false_when_none():
    assert module.has_large_orders([['anna', '100'], ['bob', '50']]) is False

# 5. vip_over_limit: zip молча отбрасывает клиента без лимита
def test_vip_missing_limit_is_reported():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        result = module.vip_over_limit({'anna': 800.0, 'kate': 300.0}, ['anna', 'kate'], [500])
    assert result == ['anna']
    assert any('kate' in str(w.message) for w in caught), 'клиент без лимита пропущен молча'

# 6. last_orders: readlines() читает весь файл в память
def test_last_orders_constant_memory():
    path = make_file(''.join(f'user{i},{i % 900}\n' for i in range(200_000)), 'big.txt')
    tracemalloc.start()
    tail = module.last_orders(path, 3)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert tail == ['user199997,197', 'user199998,198', 'user199999,199']
    assert peak < 1024 * 1024, f'пик памяти {peak / 1024 / 1024:.1f} МБ'

# Итоговая проверка
def test_full_report():
    path = make_file(TEST_DATA)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        report = module.build_report(path, ['anna', 'bob', 'kate'], [500, 10])
    assert report == {
        'orders': 5,
        'totals': {'anna': 800.0, 'bob': 80.0, 'kate': 300.0},
        'has_large': False,
        'vip_over_limit': ['anna', 'bob'],
        'last': ['anna,700', 'kate,300', 'bob,30'],
    }

if __name__ == '__main__':
    tests = [obj for name, obj in list(globals().items()) if name.startswith('test_')]
    failed = 0
    for test in tests:
        try:
            test()
            print(f'OK    {test.__name__}')
        except Exception as e:
            failed += 1
            print(f'FAIL  {test.__name__}: {type(e).__name__}: {e}')
    print(f'\nмодуль {module.__name__}: {len(tests) - failed} из {len(tests)} прошли')
    sys.exit(1 if failed else 0)