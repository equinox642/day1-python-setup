import asyncio
import json

import aiohttp
import pytest

import async_downloader as downloader
from async_downloader import Settings, SettingsError, load_settings


def write_config(path, payload):
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def base_config(output_directory="downloads"):
    return {
        "api_urls": ["https://books.example.test/search?q=python"],
        "concurrency": 2,
        "timeout_seconds": 10,
        "output_directory": output_directory,
    }


def test_load_settings_from_json_resolves_relative_output(tmp_path):
    config_path = write_config(tmp_path / "settings.json", base_config())
    settings = load_settings(config_path, environ={})

    assert settings.api_urls == ("https://books.example.test/search?q=python",)
    assert settings.concurrency == 2
    assert settings.timeout_seconds == 10.0
    assert settings.output_directory == (tmp_path / "downloads").resolve()


def test_environment_variables_override_config(tmp_path):
    config_path = write_config(tmp_path / "settings.json", base_config())
    env = {
        "LIBRARY_API_URLS": '["https://books.example.test/one", "https://books.example.test/two"]',
        "LIBRARY_DOWNLOAD_CONCURRENCY": "4",
        "LIBRARY_DOWNLOAD_TIMEOUT_SECONDS": "30.5",
        "LIBRARY_OUTPUT_DIRECTORY": str(tmp_path / "env-output"),
    }
    settings = load_settings(config_path, environ=env)

    assert len(settings.api_urls) == 2
    assert settings.concurrency == 4
    assert settings.timeout_seconds == 30.5
    assert settings.output_directory == (tmp_path / "env-output").resolve()


def test_environment_can_select_config_file(tmp_path):
    config_path = write_config(tmp_path / "other.json", base_config("chosen"))
    settings = load_settings(environ={"LIBRARY_CONFIG_PATH": str(config_path)})
    assert settings.output_directory == (tmp_path / "chosen").resolve()


def test_settings_reject_missing_or_malformed_config(tmp_path):
    with pytest.raises(SettingsError, match="Could not read"):
        load_settings(tmp_path / "missing.json", environ={})

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{oops", encoding="utf-8")
    with pytest.raises(SettingsError, match="not valid JSON"):
        load_settings(bad_json, environ={})

    non_object = write_config(tmp_path / "list.json", [])
    with pytest.raises(SettingsError, match="JSON object"):
        load_settings(non_object, environ={})


@pytest.mark.parametrize(
    "urls",
    [
        [],
        "https://books.example.test",
        [123],
        ["ftp://books.example.test/book"],
        ["https://"],
        ["https://books.example.test/" + "x" * 2048],
        [f"https://books.example.test/{i}" for i in range(51)],
    ],
)
def test_settings_reject_bad_url_values(tmp_path, urls):
    payload = base_config()
    payload["api_urls"] = urls
    config_path = write_config(tmp_path / "bad_urls.json", payload)
    with pytest.raises(SettingsError):
        load_settings(config_path, environ={})


@pytest.mark.parametrize("value", [0, -1, 21, True, 2.5, "many"])
def test_settings_reject_invalid_concurrency(tmp_path, value):
    payload = base_config()
    payload["concurrency"] = value
    config_path = write_config(tmp_path / "bad_concurrency.json", payload)
    with pytest.raises(SettingsError):
        load_settings(config_path, environ={})


@pytest.mark.parametrize("value", [0, -1, 301, True, "soon"])
def test_settings_reject_invalid_timeout(tmp_path, value):
    payload = base_config()
    payload["timeout_seconds"] = value
    config_path = write_config(tmp_path / "bad_timeout.json", payload)
    with pytest.raises(SettingsError):
        load_settings(config_path, environ={})


@pytest.mark.parametrize(
    "env",
    [
        {"LIBRARY_API_URLS": "not-json"},
        {"LIBRARY_API_URLS": "[]"},
        {"LIBRARY_DOWNLOAD_CONCURRENCY": "zero"},
        {"LIBRARY_DOWNLOAD_TIMEOUT_SECONDS": "0"},
        {"LIBRARY_OUTPUT_DIRECTORY": "   "},
        {"LIBRARY_OUTPUT_DIRECTORY": "bad\x00path"},
    ],
)
def test_invalid_environment_overrides_are_rejected(tmp_path, env):
    config_path = write_config(tmp_path / "settings.json", base_config())
    with pytest.raises(SettingsError):
        load_settings(config_path, environ=env)


class FakeResponse:
    def __init__(self, payload=None, error=None, on_start=None, on_finish=None):
        self.payload = payload
        self.error = error
        self.on_start = on_start
        self.on_finish = on_finish

    async def __aenter__(self):
        if self.on_start:
            self.on_start()
        return self

    async def __aexit__(self, *_):
        if self.on_finish:
            self.on_finish()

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


def test_download_resource_saves_json(tmp_path):
    url = "https://books.example.test/one"
    session = FakeSession({url: FakeResponse({"title": "Example Book"})})
    result = asyncio.run(
        downloader.download_resource(session, url, 1, tmp_path, asyncio.Semaphore(1))
    )

    saved_file = tmp_path / "book_resource_001.json"
    assert result == {"url": url, "status": "saved", "file": saved_file.name}
    assert json.loads(saved_file.read_text(encoding="utf-8")) == {"title": "Example Book"}


@pytest.mark.parametrize(
    "error",
    [aiohttp.ClientError("network error"), asyncio.TimeoutError(), json.JSONDecodeError("bad", "", 0)],
)
def test_download_resource_returns_errors_without_crashing(tmp_path, error):
    url = "https://books.example.test/failing"
    session = FakeSession({url: FakeResponse(error=error)})
    result = asyncio.run(
        downloader.download_resource(session, url, 1, tmp_path, asyncio.Semaphore(1))
    )

    assert result["status"] == "failed"
    assert result["url"] == url
    assert "error" in result


def test_run_downloads_limits_concurrency_and_writes_summary(tmp_path, monkeypatch):
    urls = tuple(f"https://books.example.test/{number}" for number in range(5))
    active = 0
    max_active = 0

    def start_request():
        nonlocal active, max_active
        active += 1
        max_active = max(max_active, active)

    def finish_request():
        nonlocal active
        active -= 1

    class SessionContext(FakeSession):
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

    responses = {
        url: FakeResponse({"resource": url}, on_start=start_request, on_finish=finish_request)
        for url in urls
    }
    monkeypatch.setattr(
        downloader.aiohttp, "ClientSession", lambda **_kwargs: SessionContext(responses)
    )
    settings = Settings(urls, 2, 5.0, tmp_path / "downloads")

    summary = asyncio.run(downloader.run_downloads(settings))

    assert summary["requested"] == 5
    assert summary["downloaded"] == 5
    assert summary["failed"] == 0
    assert 1 < max_active <= 2
    output_dir = tmp_path / "downloads"
    assert len(list(output_dir.glob("book_resource_*.json"))) == 5
    saved_summary = json.loads((output_dir / "download_summary.json").read_text(encoding="utf-8"))
    assert saved_summary["downloaded"] == 5


def test_main_loads_config_and_prints_summary(tmp_path, monkeypatch, capsys):
    config_path = write_config(tmp_path / "settings.json", base_config(str(tmp_path / "out")))
    url = "https://books.example.test/search?q=python"

    class SessionContext(FakeSession):
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

    monkeypatch.setattr(
        downloader.aiohttp,
        "ClientSession",
        lambda **_kwargs: SessionContext({url: FakeResponse({"docs": []})}),
    )
    summary = asyncio.run(downloader.main(config_path))

    assert summary["downloaded"] == 1
    assert "1 downloaded, 0 failed" in capsys.readouterr().out
