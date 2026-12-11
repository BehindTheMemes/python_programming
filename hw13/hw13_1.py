### Задача 1. Параллельный загрузчик (threading)

# Напишите функцию download_all(urls, max_workers), которая «скачивает» список адресов через ThreadPoolExecutor 
# и возвращает словарь {url: результат}. Вместо реальной сети используйте заготовку:

import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

def fetch(url):
    time.sleep(random.uniform(0.1, 0.5))
    if random.random() < 0.1:
        raise ConnectionError(f"не удалось загрузить {url}")
    return len(url) * 100  # «размер страницы»



# Требования:
# - Ошибка одной загрузки не роняет всю функцию: 
# в словаре для этого адреса лежит строка "error: <текст ошибки>".
# - Замерьте время для 50 адресов при max_workers = 1, 5, 20, 50 и запишите результаты в README.
# - Тесты: успешная загрузка, загрузка с ошибкой, все адреса есть в результате. 
# Чтобы тесты не зависели от случайности, подменяйте fetch через фикстуру monkeypatch.

def download_all(urls, max_workers):
    results = {}

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Запоминаем адрес каждой задачи, чтобы сопоставить его с результатом.
        future_to_url = {executor.submit(fetch, url): url for url in urls}

        for future in as_completed(future_to_url):
            url = future_to_url[future]
            try:
                results[url] = future.result()
            except Exception as error:
                results[url] = f"error: {error}"

    return results


if __name__ == "__main__":
    urls = [f"https://example.org/page/{i}" for i in range(1, 51)]

    for workers in (1, 5, 20, 50):
        start = time.perf_counter()
        download_all(urls, max_workers=workers)
        elapsed = time.perf_counter() - start
        print(f"max_workers={workers:2d}  {elapsed:.3f} с")


# Вопрос в README: почему после какого-то числа потоков время перестает уменьшаться?

    # При одном потоке задержки всех 50 загрузок складываются. 
    # При нескольких потоках ожидание перекрывается во времени. 
    # При 50 потоках каждая из 50 загрузок уже может выполняться в своём потоке. 
    # Даже если все они начнутся одновременно, функция вернётся лишь после самой долгой загрузки. 
    # Дальнейшее увеличение лимита потоков ничего не даст: свободных задач уже нет. На создание потоков и сбор результатов тоже уходит время.