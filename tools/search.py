"""Key-free search with public web and scholarly metadata fallbacks."""
import requests
from ddgs import DDGS

HEADERS = {"User-Agent": "AgentForgeResearch/0.2 (educational research assistant)"}

def _normalise(raw_results):
    results, seen = [], set()
    for item in raw_results or []:
        url = item.get("href") or item.get("url") or ""
        if not url or url in seen:
            continue
        seen.add(url)
        results.append({"title": item.get("title") or url, "url": url, "snippet": item.get("body") or item.get("snippet") or "", "content": "", "score": None, "published_date": item.get("date") or item.get("published") or None})
    return results

def _wikipedia_search(query: str, limit: int) -> list[dict]:
    response = requests.get("https://en.wikipedia.org/w/api.php", params={"action":"query","list":"search","srsearch":query,"srlimit":min(limit,5),"format":"json"}, headers=HEADERS, timeout=8)
    response.raise_for_status()
    hits = response.json().get("query", {}).get("search", [])
    results = []
    for hit in hits:
        page = hit.get("title", "")
        if page:
            url = "https://en.wikipedia.org/wiki/" + requests.utils.quote(page.replace(" ", "_"), safe="()_")
            snippet = hit.get("snippet", "").replace("<span class=\"searchmatch\">", "").replace("</span>", "")
            results.append({"title":page,"url":url,"snippet":snippet,"content":"","score":None,"published_date":None})
    return results

def _crossref_search(query: str, limit: int) -> list[dict]:
    response = requests.get("https://api.crossref.org/works", params={"query":query,"rows":min(limit,5),"select":"title,author,published,DOI,URL,container-title"}, headers=HEADERS, timeout=10)
    response.raise_for_status()
    items = response.json().get("message", {}).get("items", [])
    results = []
    for item in items:
        title = (item.get("title") or [""])[0]
        url = item.get("URL") or ("https://doi.org/" + item["DOI"] if item.get("DOI") else "")
        if not title or not url:
            continue
        authors = item.get("author") or []
        author_text = ", ".join(" ".join(filter(None,[a.get("given"),a.get("family")])) for a in authors[:3])
        parts = item.get("published", {}).get("date-parts", [[]])
        year = str(parts[0][0]) if parts and parts[0] else ""
        journal = (item.get("container-title") or [""])[0]
        snippet = " · ".join(x for x in [author_text,journal,year] if x)
        results.append({"title":title,"url":url,"snippet":snippet,"content":"","score":None,"published_date":year or None})
    return results

def search_web(query: str, max_results: int = 5) -> list[dict]:
    """Search DDGS first, then independent encyclopedia and scholarly APIs."""
    try:
        raw = DDGS(timeout=8).text(query,max_results=max_results,safesearch="moderate",backend="auto")
        results = _normalise(raw)
        if results:
            return results[:max_results]
    except Exception:
        pass
    fallback, seen = [], set()
    for provider in (_wikipedia_search,_crossref_search):
        try:
            for item in provider(query,max_results):
                if item["url"] not in seen:
                    seen.add(item["url"]); fallback.append(item)
        except Exception:
            continue
    return fallback[:max_results]
