"""Download configured book API resources concurrently and save JSON results."""

import argparse
import asyncio
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping
from urllib.parse import urlparse

import aiofiles
import aiohttp


DEFAULT_CONFIG_PATH = Path(__file__).resolve().with_name("config.json")
MAX_URLS = 50
MAX_CONCURRENCY = 20
MAX_TIMEOUT_SECONDS = 300


class SettingsError(ValueError):
    """Raised when config file settings or environment overrides are invalid."""


@dataclass(frozen=True)
class Settings:
    api_urls: tuple[str, ...]
    concurrency: int
    timeout_seconds: float
    output_directory: Path


def _validate_urls(value: object) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise SettingsError("api_urls must be a non-empty JSON array.")
    if len(value) > MAX_URLS:
        raise SettingsError(f"api_urls cannot contain more than {MAX_URLS} entries.")

    urls = []
    for index, raw_url in enumerate(value):
        if not isinstance(raw_url, str):
            raise SettingsError(f"api_urls[{index}] must be a string.")
        url = raw_url.strip()
        parsed = urlparse(url)
        if len(url) > 2048 or parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise SettingsError(f"api_urls[{index}] must be a valid HTTP or HTTPS URL under 2048 characters.")
        urls.append(url)
    return tuple(urls)


def _parse_integer(value: object, setting: str) -> int:
    if isinstance(value, bool):
        raise SettingsError(f"{setting} must be an integer, not a boolean.")
    try:
        parsed = int(value)
    except (TypeError, ValueError) as error:
        raise SettingsError(f"{setting} must be an integer.") from error
    if isinstance(value, float) and value != parsed:
        raise SettingsError(f"{setting} must be a whole number.")
    return parsed


def _validate_concurrency(value: object) -> int:
    concurrency = _parse_integer(value, "concurrency")
    if not 1 <= concurrency <= MAX_CONCURRENCY:
        raise SettingsError(f"concurrency must be between 1 and {MAX_CONCURRENCY}.")
    return concurrency


def _validate_timeout(value: object) -> float:
    if isinstance(value, bool):
        raise SettingsError("timeout_seconds must be a number.")
    try:
        timeout = float(value)
    except (TypeError, ValueError) as error:
        raise SettingsError("timeout_seconds must be a number.") from error
    if not 0 < timeout <= MAX_TIMEOUT_SECONDS:
        raise SettingsError(f"timeout_seconds must be greater than 0 and at most {MAX_TIMEOUT_SECONDS}.")
    return timeout


def load_settings(
    config_path: Path | str | None = None,
    environ: Mapping[str, str] | None = None,
) -> Settings:
    """Load JSON settings and apply optional environment variable overrides."""
    env = os.environ if environ is None else environ
    env_config_path = env.get("LIBRARY_CONFIG_PATH")
    selected_config = Path(config_path or env_config_path or DEFAULT_CONFIG_PATH).expanduser()
    try:
        config = json.loads(selected_config.read_text(encoding="utf-8"))
    except OSError as error:
        raise SettingsError(f"Could not read config file: {selected_config}") from error
    except json.JSONDecodeError as error:
        raise SettingsError(f"Config file is not valid JSON: {selected_config}") from error
    if not isinstance(config, dict):
        raise SettingsError("Config file must contain a JSON object.")

    urls_value = config.get("api_urls")
    if "LIBRARY_API_URLS" in env:
        try:
            urls_value = json.loads(env["LIBRARY_API_URLS"])
        except json.JSONDecodeError as error:
            raise SettingsError("LIBRARY_API_URLS must be a JSON array of URLs.") from error
    urls = _validate_urls(urls_value)

    concurrency_value = env.get("LIBRARY_DOWNLOAD_CONCURRENCY", config.get("concurrency", 3))
    timeout_value = env.get("LIBRARY_DOWNLOAD_TIMEOUT_SECONDS", config.get("timeout_seconds", 20))
    output_value = env.get("LIBRARY_OUTPUT_DIRECTORY", config.get("output_directory", "downloads"))
    if not isinstance(output_value, str) or not output_value.strip() or "\x00" in output_value:
        raise SettingsError("output_directory must be a non-empty path string.")

    output_directory = Path(output_value.strip()).expanduser()
    if not output_directory.is_absolute():
        output_directory = selected_config.resolve().parent / output_directory

    return Settings(
        api_urls=urls,
        concurrency=_validate_concurrency(concurrency_value),
        timeout_seconds=_validate_timeout(timeout_value),
        output_directory=output_directory.resolve(),
    )


async def download_resource(
    session: aiohttp.ClientSession,
    url: str,
    index: int,
    output_directory: Path,
    semaphore: asyncio.Semaphore,
) -> dict:
    """Fetch one JSON response and save it asynchronously."""
    output_path = output_directory / f"book_resource_{index:03d}.json"
    async with semaphore:
        try:
            async with session.get(url) as response:
                response.raise_for_status()
                payload = await response.json()
            async with aiofiles.open(output_path, "w", encoding="utf-8") as output_file:
                await output_file.write(json.dumps(payload, indent=2))
            return {"url": url, "status": "saved", "file": output_path.name}
        except (aiohttp.ClientError, asyncio.TimeoutError, json.JSONDecodeError, OSError) as error:
            message = str(error) or type(error).__name__
            return {"url": url, "status": "failed", "error": message}


async def run_downloads(settings: Settings) -> dict:
    """Run configured downloads concurrently and save a summary report."""
    settings.output_directory.mkdir(parents=True, exist_ok=True)
    semaphore = asyncio.Semaphore(settings.concurrency)
    timeout = aiohttp.ClientTimeout(total=settings.timeout_seconds)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        results = await asyncio.gather(
            *(
                download_resource(session, url, index, settings.output_directory, semaphore)
                for index, url in enumerate(settings.api_urls, start=1)
            )
        )

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "requested": len(settings.api_urls),
        "downloaded": sum(result["status"] == "saved" for result in results),
        "failed": sum(result["status"] == "failed" for result in results),
        "results": results,
    }
    summary_path = settings.output_directory / "download_summary.json"
    async with aiofiles.open(summary_path, "w", encoding="utf-8") as summary_file:
        await summary_file.write(json.dumps(summary, indent=2))
    return summary


async def main(config_path: Path | str | None = None) -> dict:
    settings = load_settings(config_path)
    summary = await run_downloads(settings)
    print(
        f"Finished: {summary['downloaded']} downloaded, {summary['failed']} failed. "
        f"Files saved in {settings.output_directory}"
    )
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download configured library API resources concurrently.")
    parser.add_argument("--config", type=Path, default=None, help="Path to a JSON settings file")
    arguments = parser.parse_args()
    asyncio.run(main(arguments.config))
