from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import pytest

from hw13_2 import count_parallel, count_primes


@pytest.mark.parametrize(("n", "expected"), [(100, 25), (1_000_000, 78_498)])
def test_known_counts(n, expected):
    assert count_primes(0, n) == expected


def test_half_open_interval():
    assert count_primes(11, 13) == 1
    assert count_primes(13, 13) == 0


def test_all_methods_agree():
    n = 101
    expected = count_primes(0, n)

    assert count_parallel(n, 2, 7, ThreadPoolExecutor) == expected
    assert count_parallel(n, 2, 7, ProcessPoolExecutor) == expected