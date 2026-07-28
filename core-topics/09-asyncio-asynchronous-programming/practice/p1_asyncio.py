"""
Practice 09: Async Workers Pipeline
==================================
"""

import asyncio

async def async_fetch_url(url_id: int) -> dict:
    """Simulate fetching a mock URL asynchronously."""
    await asyncio.sleep(0.05)
    return {"url_id": url_id, "status": 200, "data": f"content_{url_id}"}

async def fetch_all_urls(url_ids: list) -> list:
    """Fetch all URLs concurrently using asyncio.gather."""
    tasks = [async_fetch_url(uid) for uid in url_ids]
    return await asyncio.gather(*tasks)
