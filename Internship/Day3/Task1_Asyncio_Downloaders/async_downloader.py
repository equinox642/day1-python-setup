"""Fetch several JSON API resources concurrently and save them to disk."""

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

import aiofiles
import aiohttp


API_URLS = [f"https://jsonplaceholder.typicode.com/posts/{post_id}" for post_id in range(1, 6)]
MAX_CONCURRENT_DOWNLOADS = 3


async def download_json(
    session: aiohttp.ClientSession,
    url: str,
    output_dir: Path,
    limit: asyncio.Semaphore,
) -> dict:
    """Download one JSON resource and save it without blocking other tasks."""
    resource_id = url.rstrip("/").split("/")[-1]
    output_path = output_dir / f"post_{resource_id}.json"

    async with limit:
        try:
            async with session.get(url) as response:
                response.raise_for_status()
                resource = await response.json()

            async with aiofiles.open(output_path, "w", encoding="utf-8") as file:
                await file.write(json.dumps(resource, indent=2))

            print(f"Saved {url} -> {output_path.name}")
            return {"url": url, "status": "saved", "file": output_path.name}
        except (aiohttp.ClientError, asyncio.TimeoutError, json.JSONDecodeError) as error:
            message = str(error) or type(error).__name__
            print(f"Failed {url}: {message}")
            return {"url": url, "status": "failed", "error": message}


async def main() -> None:
    output_dir = Path(__file__).resolve().parent / "downloads"
    output_dir.mkdir(parents=True, exist_ok=True)
    limit = asyncio.Semaphore(MAX_CONCURRENT_DOWNLOADS)
    timeout = aiohttp.ClientTimeout(total=20)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        results = await asyncio.gather(
            *(download_json(session, url, output_dir, limit) for url in API_URLS)
        )

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "requested": len(API_URLS),
        "downloaded": sum(result["status"] == "saved" for result in results),
        "failed": sum(result["status"] == "failed" for result in results),
        "results": results,
    }
    summary_path = output_dir / "download_summary.json"
    async with aiofiles.open(summary_path, "w", encoding="utf-8") as file:
        await file.write(json.dumps(summary, indent=2))
    print(f"Finished: {summary['downloaded']} downloaded, {summary['failed']} failed.")
    print(f"Summary saved to {summary_path}")


if __name__ == "__main__":
    asyncio.run(main())
