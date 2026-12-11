# Задача 3. Надежный async-клиент (asyncio)
# Есть «сервер», который отвечает с разной задержкой и иногда падает:


import asyncio
import random
from functools import lru_cache
from time import perf_counter


async def fake_api(request_id):
    delay = random.uniform(0.1, 2.0)
    await asyncio.sleep(delay)
    if random.random() < 0.1:
        raise ConnectionError(f"запрос {request_id}: сервер вернул 500")
    return {"id": request_id, "delay": round(delay, 2)}

# Напишите fetch_with_retry(request_id) и main(), которые отправляют 50 запросов со следующими правилами:
    # – Одновременно не больше 5 запросов (asyncio.Semaphore).
    # – Таймаут на один запрос — 1 секунда (asyncio.wait_for).
    # – При ошибке или таймауте до 3 повторов с паузой 0.1, 0.2, 0.4 секунды (экспоненциальная задержка).
    # – В конце вывести статистику: сколько успешных, сколько упало окончательно, сколько всего было повторов, общее время.

# Тесты:
    # – Ограничение соблюдается: подмените fake_api на функцию, которая считает текущее число одновременных вызовов, и проверьте, что максимум не больше 5.
    # – Повторы работают: подмените fake_api на функцию, которая падает два раза и отвечает на третий, и проверьте, что результат получен.
    # – Запускайте корутины в тестах через asyncio.run(...).

TIMEOUT = 1.0
RETRY_DELAYS = (0.1, 0.2, 0.4)

@lru_cache(maxsize=1)
def get_semaphore(loop):
    # Все запросы одного запуска asyncio.run используют общий семафор.
    return asyncio.Semaphore(5)


async def fetch_with_retry(request_id):
    semaphore = get_semaphore(asyncio.get_running_loop())

    for retries, delay in enumerate((0, *RETRY_DELAYS)):
        if retries:
            await asyncio.sleep(delay)

        try:
            async with semaphore:
                response = await asyncio.wait_for(
                    fake_api(request_id), timeout=TIMEOUT
                )
            return response, retries
        except (ConnectionError, asyncio.TimeoutError):
            continue

    return None, len(RETRY_DELAYS)


async def main():
    start = perf_counter()
    results = await asyncio.gather(*(fetch_with_retry(i) for i in range(1, 51)))
    elapsed = perf_counter() - start

    successful = sum(response is not None for response, _ in results)
    print(f"Успешных запросов: {successful}")
    print(f"Окончательно упало: {len(results) - successful}")
    print(f"Всего повторов: {sum(retries for _, retries in results)}")
    print(f"Общее время: {elapsed:.2f} с")


if __name__ == "__main__":
    asyncio.run(main())

# Вопрос в README: что сломается, если внутри fake_api заменить asyncio.sleep на time.sleep, и почему?

    # Во время `await` `asyncio.sleep(delay)` цикл событий может выполнять другие запросы. 
    # Вызов `time.sleep(delay)` блокирует поток, в котором работает цикл событий. Остальные запросы тоже ждут, поэтому задержки складываются. 
    # Таймаут в одну секунду перестаёт надёжно ограничивать время запроса. Например, при `time.sleep(1.5)` цикл не сможет вовремя обработать отмену, 
    # и запрос может вернуть ответ через *1,5* секунды.