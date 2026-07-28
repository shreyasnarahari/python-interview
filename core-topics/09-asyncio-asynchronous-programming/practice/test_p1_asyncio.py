import asyncio
from p1_asyncio import fetch_all_urls

def test_fetch_all_urls():
    results = asyncio.run(fetch_all_urls([1, 2, 3]))
    assert len(results) == 3
    assert results[0] == {"url_id": 1, "status": 200, "data": "content_1"}
    assert results[2]["data"] == "content_3"

if __name__ == "__main__":
    test_fetch_all_urls()
    print("09 asyncio tests passed!")
