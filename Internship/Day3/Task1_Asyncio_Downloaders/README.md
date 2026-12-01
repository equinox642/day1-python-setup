# Day 3 Task 1: Asynchronous IO with asyncio

This script concurrently fetches five JSON posts using `asyncio` and `aiohttp`, then writes each response and a download summary to the `downloads/` folder. A semaphore limits the number of simultaneous requests. Local file writes use `aiofiles` so they do not block the event loop.

## Install and run (from the repository root in PowerShell)

```powershell
py -m pip install -r Internship\Day3\Task1_Asyncio_Downloaders\requirements.txt
py Internship\Day3\Task1_Asyncio_Downloaders\async_downloader.py
```

The example fetches posts from JSONPlaceholder. You can change `API_URLS` in `async_downloader.py` to use other JSON API endpoints.
