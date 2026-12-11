import warnings
from collections import deque
from itertools import zip_longest


def read_orders(path):
    """Лениво читает заказы из файла: на каждой строке user,amount.

    Файл открывается при первом next() и остаётся
    открытым, пока идёт обход. Пустые строки пропускаются.
    """
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                yield line.split(',')


def totals_by_user(orders):
    """Сумма заказов по каждому пользователю (порядок строк не важен)."""
    result = {}
    for user, amount in orders:
        result[user] = result.get(user, 0) + float(amount)
    return result


def has_large_orders(orders, threshold=1000):
    """Есть ли хотя бы один заказ дороже threshold."""
    return any(float(amount) > threshold for _, amount in orders)


def vip_over_limit(totals, vip_users, vip_limits):
    """VIP-клиенты, превысившие свой лимит."""
    vip_users, vip_limits = list(vip_users), list(vip_limits)
    if len(vip_limits) > len(vip_users):
        raise ValueError(f'лимитов ({len(vip_limits)}) больше, чем VIP-клиентов ({len(vip_users)})')
    result = []
    for user, limit in zip_longest(vip_users, vip_limits, fillvalue=None):
        if limit is None:
            warnings.warn(f'для VIP-клиента {user!r} не задан лимит, проверка пропущена',
                          stacklevel=2)
            continue
        if totals.get(user, 0) > limit:
            result.append(user)
    return result


def last_orders(path, n=5):
    """Последние n строк файла заказов."""
    with open(path, encoding='utf-8') as f:
        tail = deque((line.strip() for line in f), maxlen=n)
    return list(tail)


def build_report(path, vip_users, vip_limits):
    totals = totals_by_user(read_orders(path))
    return {
        'orders': sum(1 for _ in read_orders(path)),
        'totals': totals,
        'has_large': has_large_orders(read_orders(path)),
        'vip_over_limit': vip_over_limit(totals, vip_users, vip_limits),
        'last': last_orders(path, 3),
    }