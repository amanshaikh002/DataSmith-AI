import httpx


async def fetch_url(url: str, timeout: int = 15) -> dict:
    """Fetch plain text content from a URL."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; DataSmithAI/1.0)"}
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=timeout) as client:
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
            # Strip HTML tags simply
            import re
            text = re.sub(r"<[^>]+>", " ", resp.text)
            text = re.sub(r"\s+", " ", text).strip()
            return {"url": url, "text": text[:8000], "status_code": resp.status_code}
    except httpx.HTTPStatusError as exc:
        return {"error": f"HTTP {exc.response.status_code} for {url}"}
    except Exception as exc:
        return {"error": f"Fetch failed: {exc}"}
