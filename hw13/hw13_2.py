### Задача 2. Простые числа на всех ядрах (multiprocessing)

# Посчитайте, сколько простых чисел меньше N = 5_000_000. Напишите функцию count_primes(start, end), которая считает простые на отрезке, и три способа запуска:
    # 1.  Последовательно, одним вызовом.
    # 2.  ThreadPoolExecutor: отрезок [0, N) делится на куски.
    # 3.  ProcessPoolExecutor с тем же разбиением.

# Требования:
    # – Таблица в README: время для каждого способа и для 2, 4 и os.cpu_count() процессов.
    # – Подберите размер куска: что будет, если кусков 4, 100 и 10 000? Объясните результат.
    # – Тесты: простых меньше 100 ровно 25, меньше 1 000 000 — 78 498; 
    # все три способа дают одинаковый ответ на небольшом N.
    # – Код запуска процессов — внутри if __name__ == "__main__":.
# Для самопроверки: простых меньше 5 000 000 должно получиться 348 513.

import os
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from math import isqrt
from time import perf_counter


def is_prime(number):
    if number < 2:
        return False
    if number % 2 == 0:
        return number == 2

    for divisor in range(3, isqrt(number) + 1, 2):
        if number % divisor == 0:
            return False
    return True


def count_primes(start, end):
    """Сколько простых чисел в [start, end)."""
    return sum(is_prime(number) for number in range(start, end))


def count_parallel(n, workers, parts, executor_class):
    if parts < 1:
        raise ValueError("Число частей должно быть положительным")
    if n <= 0:
        return 0

    parts = min(parts, n)
    borders = [i * n // parts for i in range(parts + 1)]

    with executor_class(max_workers=workers) as executor:
        counts = executor.map(count_primes, borders[:-1], borders[1:])
        return sum(counts)


if __name__ == "__main__":
    n = 5_000_000
    cpu_count = os.cpu_count() or 1
    print(f"os.cpu_count() = {cpu_count}", flush=True)

    start = perf_counter()
    expected = count_primes(0, n)
    print(f"Последовательно: {perf_counter() - start:.3f} с, ответ {expected}",
          flush=True)
    assert expected == 348_513

    for executor_class in (ThreadPoolExecutor, ProcessPoolExecutor):
        for workers in dict.fromkeys((2, 4, cpu_count)):
            if executor_class is ProcessPoolExecutor and os.name == "nt" and workers > 61:
                print(f"Пропуск {workers} процессов: предел пула в Windows — 61.")
                continue

            for parts in (4, 100, 10_000):
                start = perf_counter()
                result = count_parallel(n, workers, parts, executor_class)
                elapsed = perf_counter() - start

                assert result == expected
                print(f"{executor_class.__name__}  {workers=}  {parts=}  "
                      f"{elapsed:.3f} с  ответ {result}", flush=True)