import os
import requests

TAVILY_ENDPOINT = "https://api.tavily.com/search"

def search_web(query: str, max_results: int = 5) -> list[dict]:
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        raise RuntimeError("TAVILY_API_KEY is missing. Add it to your .env file.")
    payload = {
        "api_key": api_key,
        "query": query,
        "search_depth": "advanced",
        "max_results": max_results,
        "include_answer": False,
        "include_raw_content": False,
    }
    response = requests.post(TAVILY_ENDPOINT, json=payload, timeout=45)
    response.raise_for_status()
    data = response.json()
    results = []
    for item in data.get("results", []):
        results.append({
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "snippet": item.get("content", ""),
            "content": item.get("raw_content") or "",
            "score": item.get("score"),
            "published_date": item.get("published_date"),
        })
    return results
