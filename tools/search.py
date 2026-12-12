"""Free web search through the ddgs metasearch package; no API key is required."""
from ddgs import DDGS


def search_web(query: str, max_results: int = 5) -> list[dict]:
    try:
        raw_results = DDGS().text(
            query, max_results=max_results, safesearch="moderate"
        )
    except Exception as exc:
        raise RuntimeError(
            "Free web search failed. Check internet access and retry. "
            "Public search backends may temporarily throttle automated requests."
        ) from exc

    results = []
    for item in raw_results or []:
        url = item.get("href") or item.get("url") or ""
        if not url:
            continue
        results.append({
            "title": item.get("title") or url,
            "url": url,
            "snippet": item.get("body") or item.get("snippet") or "",
            "content": "",
            "score": None,
            "published_date": None,
        })
    return results
