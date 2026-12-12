"""Resilient free web search using multiple DDGS search backends."""
from ddgs import DDGS

SEARCH_BACKENDS = "google,bing,brave,duckduckgo,yahoo,wikipedia"


def _normalise(raw_results):
    results = []
    seen_urls = set()
    for item in raw_results or []:
        url = item.get("href") or item.get("url") or ""
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        results.append({
            "title": item.get("title") or url,
            "url": url,
            "snippet": item.get("body") or item.get("snippet") or "",
            "content": "",
            "score": None,
            "published_date": item.get("date") or item.get("published") or None,
        })
    return results


def search_web(query: str, max_results: int = 5) -> list[dict]:
    """Try several public engines, then DDGS automatic backend selection."""
    for backend in (SEARCH_BACKENDS, "auto"):
        try:
            raw_results = DDGS(timeout=12).text(
                query,
                max_results=max_results,
                safesearch="moderate",
                backend=backend,
            )
            results = _normalise(raw_results)
            if results:
                return results
        except Exception:
            continue
    # Do not abort the entire research task for one unavailable search query.
    return []
