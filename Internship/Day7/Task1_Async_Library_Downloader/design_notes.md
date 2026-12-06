# Design Notes

## Structure

- `config.json` stores public API URLs, concurrency, timeout, and output directory.
- `async_downloader.py` loads and validates settings, fetches each JSON resource, writes it asynchronously, and creates a summary report.
- One `aiohttp.ClientSession` is shared across requests. An `asyncio.Semaphore` limits simultaneous requests.
- `aiofiles` handles local file writes without blocking the event loop.

## Configuration and input checks

Environment variables override the JSON file: `LIBRARY_CONFIG_PATH`, `LIBRARY_API_URLS` (JSON array), `LIBRARY_DOWNLOAD_CONCURRENCY`, `LIBRARY_DOWNLOAD_TIMEOUT_SECONDS`, and `LIBRARY_OUTPUT_DIRECTORY`. URL schemes, URL lengths, array size, concurrency, timeout, and output paths are validated before requests start.

## Error handling and limits

Individual HTTP, timeout, JSON decoding, and file write errors are recorded in the summary while other downloads continue. Concurrency is limited to 20 and at most 50 URLs are accepted. Failed URLs appear in `download_summary.json`.

The sample URLs use Open Library's public search endpoint. No API credentials are stored in the repository.
