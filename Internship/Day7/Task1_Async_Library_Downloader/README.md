# Day 7 Task 1: Async Library API Downloader

Fetches public book search resources concurrently and saves each JSON response plus a summary. Settings live in `config.json`; environment variables can override URLs, concurrency, timeout, config path, and output directory.

## Install and run

From the repository root in PowerShell:

```powershell
cd Internship\Day7\Task1_Async_Library_Downloader
..\..\..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\..\..\.venv\Scripts\python.exe async_downloader.py
```

To override settings for the current PowerShell window:

```powershell
$env:LIBRARY_DOWNLOAD_CONCURRENCY = "2"
$env:LIBRARY_DOWNLOAD_TIMEOUT_SECONDS = "30"
$env:LIBRARY_OUTPUT_DIRECTORY = "my_downloads"
..\..\..\.venv\Scripts\python.exe async_downloader.py
```

To override the API URLs, provide a JSON array:

```powershell
$env:LIBRARY_API_URLS = '["https://openlibrary.org/search.json?q=dune&limit=5"]'
```

Results and `download_summary.json` are saved under the configured output directory.

## Run tests and coverage

Run this from the task folder:

```powershell
..\..\..\.venv\Scripts\python.exe -m pytest tests --basetemp=test_temp
```

The edge-case suite checks invalid config, empty and wrong-type settings, very large URL lists and request errors, plus concurrent download behavior. It writes an HTML report to `htmlcov/`.
