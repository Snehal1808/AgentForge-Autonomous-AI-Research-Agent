from agents.llm import generate_json


def synthesize_research(query: str, plan: dict, sources: list[dict]) -> dict:
    blocks = []
    for i, source in enumerate(sources, 1):
        excerpt = (source.get("content") or source.get("snippet") or "")[:4500]
        blocks.append(
            f"[S{i}] TITLE: {source.get('title', 'Untitled')}\n"
            f"URL: {source.get('url', '')}\n"
            f"DATE: {source.get('published_date') or 'Not provided'}\n"
            f"EXCERPT: {excerpt}"
        )

    evidence = "\n\n".join(blocks) if blocks else "No external sources retrieved."
    prompt = f"""Research question:
{query}

Research plan:
{plan}

Retrieved evidence:
{evidence}

Write an evidence-grounded research synthesis. Cite supplied sources inline as [S1], [S2], etc.
Only cite a source when its excerpt supports the nearby claim. Never invent facts, quotations,
URLs, dates, statistics, or citations. Distinguish evidence from inference and uncertainty.
If evidence is insufficient or contradictory, explicitly say so.

Return ONLY a JSON object with:
- executive_summary: string
- key_findings: array of strings
- detailed_analysis: string with Markdown headings and source markers
- limitations: array of strings
- open_questions: array of strings
- conclusion: string"""
    data = generate_json(
        "You are a rigorous research analyst. Ground claims in supplied evidence. Return valid JSON only.",
        prompt,
        temperature=0.2,
    )
    defaults = {
        "executive_summary": "Insufficient evidence to produce a summary.",
        "key_findings": [],
        "detailed_analysis": "",
        "limitations": [],
        "open_questions": [],
        "conclusion": "",
    }
    for key, value in defaults.items():
        data.setdefault(key, value)
    return data
