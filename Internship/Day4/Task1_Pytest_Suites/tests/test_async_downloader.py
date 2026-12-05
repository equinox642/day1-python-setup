import asyncio
import json

import aiohttp
import pytest

import async_downloader as downloader


class FakeResponse:
    def __init__(self, payload=None, error=None, on_enter=None, on_exit=None):
        self.payload = payload
        self.error = error
        self.on_enter = on_enter
        self.on_exit = on_exit

    async def __aenter__(self):
        if self.on_enter:
            self.on_enter()
        return self

    async def __aexit__(self, *_):
        if self.on_exit:
            self.on_exit()

    def raise_for_status(self):
        if self.error and not isinstance(self.error, json.JSONDecodeError):
            raise self.error

    async def json(self):
        if isinstance(self.error, json.JSONDecodeError):
            raise self.error
        await asyncio.sleep(0.01)
        return self.payload


class FakeSession:
    def __init__(self, responses):
        self.responses = responses

    def get(self, url):
        return self.responses[url]


def test_download_json_saves_response(tmp_path):
    url = "https://example.test/posts/1"
    session = FakeSession({url: FakeResponse({"id": 1, "title": "Hello"})})
    result = asyncio.run(downloader.download_json(session, url, tmp_path, asyncio.Semaphore(1)))

    assert result == {"url": url, "status": "saved", "file": "post_1.json"}
    assert json.loads((tmp_path / "post_1.json").read_text(encoding="utf-8")) == {"id": 1, "title": "Hello"}


@pytest.mark.parametrize(
    "error",
    [aiohttp.ClientError("network error"), asyncio.TimeoutError(), json.JSONDecodeError("bad json", "", 0)],
)
def test_download_json_reports_request_errors(tmp_path, error):
    url = "https://example.test/posts/2"
    session = FakeSession({url: FakeResponse(error=error)})
    result = asyncio.run(downloader.download_json(session, url, tmp_path, asyncio.Semaphore(1)))

    assert result["status"] == "failed"
    assert result["url"] == url
    assert "error" in result
    assert not (tmp_path / "post_2.json").exists()


def test_main_downloads_concurrently_and_writes_summary(tmp_path, monkeypatch):
    urls = [f"https://example.test/posts/{number}" for number in range(1, 6)]
    active = 0
    max_active = 0

    def enter_request():
        nonlocal active, max_active
        active += 1
        max_active = max(max_active, active)

    def exit_request():
        nonlocal active
        active -= 1

    class SessionContext(FakeSession):
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

    responses = {
        url: FakeResponse({"url": url}, on_enter=enter_request, on_exit=exit_request)
        for url in urls
    }
    monkeypatch.setattr(downloader, "API_URLS", urls)
    monkeypatch.setattr(downloader, "__file__", str(tmp_path / "async_downloader.py"))
    monkeypatch.setattr(downloader.aiohttp, "ClientSession", lambda **_: SessionContext(responses))

    asyncio.run(downloader.main())

    downloads = tmp_path / "downloads"
    summary = json.loads((downloads / "download_summary.json").read_text(encoding="utf-8"))
    assert summary["requested"] == 5
    assert summary["downloaded"] == 5
    assert summary["failed"] == 0
    assert 1 < max_active <= downloader.MAX_CONCURRENT_DOWNLOADS
    assert len(list(downloads.glob("post_*.json"))) == 5
