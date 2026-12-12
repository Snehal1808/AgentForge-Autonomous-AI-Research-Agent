import requests
import trafilatura
from bs4 import BeautifulSoup

def extract_page_text(url: str) -> str:
    if not url:
        return ""
    try:
        downloaded = trafilatura.fetch_url(url)
        if downloaded:
            text = trafilatura.extract(downloaded, include_comments=False, include_tables=True)
            if text:
                return text[:12000]
    except Exception:
        pass
    try:
        response = requests.get(
            url, timeout=20,
            headers={"User-Agent": "Mozilla/5.0 (compatible; AgentForgeResearch/0.1)"}
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        return soup.get_text(" ", strip=True)[:12000]
    except Exception:
        return ""

def enrich_results(results: list[dict]) -> list[dict]:
    enriched = []
    for item in results:
        copy = dict(item)
        if not copy.get("content"):
            copy["content"] = extract_page_text(copy.get("url", ""))
        enriched.append(copy)
    return enriched
