import hw13_1


def test_successful_download(monkeypatch):
    monkeypatch.setattr(hw13_1, "fetch", lambda url: 1200)

    result = hw13_1.download_all(["page"], max_workers=1)

    assert result == {"page": 1200}


def test_failed_download_keeps_other_results(monkeypatch):
    def fake_fetch(url):
        if url == "broken":
            raise ConnectionError(f"не удалось загрузить {url}")
        return 400

    monkeypatch.setattr(hw13_1, "fetch", fake_fetch)

    result = hw13_1.download_all(["broken", "good"], max_workers=2)

    assert result == {
        "broken": "error: не удалось загрузить broken",
        "good": 400,
    }


def test_all_urls_have_results(monkeypatch):
    urls = ["a", "bb", "ccc", "dddd", "eeeee"]
    monkeypatch.setattr(hw13_1, "fetch", len)

    result = hw13_1.download_all(urls, max_workers=2)

    assert result == {url: len(url) for url in urls}