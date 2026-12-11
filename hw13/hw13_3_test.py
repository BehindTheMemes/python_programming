import asyncio

import hw13_3 as client


def test_concurrency_limit(monkeypatch):
    active = peak = 0
    seen = []

    async def tracked_api(request_id):
        nonlocal active, peak
        seen.append(request_id)
        active += 1
        peak = max(peak, active)
        try:
            await asyncio.sleep(0)
            return {"id": request_id}
        finally:
            active -= 1

    monkeypatch.setattr(client, "fake_api", tracked_api)
    asyncio.run(client.main())

    assert peak == 5
    assert sorted(seen) == list(range(1, 51))


def test_success_on_third_attempt(monkeypatch):
    calls = 0

    async def unstable_api(request_id):
        nonlocal calls
        calls += 1
        if calls <= 2:
            raise ConnectionError("сервер вернул 500")
        return {"id": request_id}

    monkeypatch.setattr(client, "fake_api", unstable_api)
    response, retries = asyncio.run(client.fetch_with_retry(7))

    assert response == {"id": 7}
    assert calls == 3
    assert retries == 2


def test_repeated_timeout(monkeypatch):
    calls = 0

    async def stalled_api(request_id):
        nonlocal calls
        calls += 1
        await asyncio.Event().wait()

    monkeypatch.setattr(client, "fake_api", stalled_api)
    monkeypatch.setattr(client, "TIMEOUT", 0.01)
    response, retries = asyncio.run(client.fetch_with_retry(9))

    assert response is None
    assert calls == 4
    assert retries == 3