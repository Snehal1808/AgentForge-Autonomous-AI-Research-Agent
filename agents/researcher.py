from openai import OpenAI
from config import OPENAI_MODEL

def synthesize_research(query: str, plan: dict, sources: list[dict]) -> dict:
    client = OpenAI()
    source_blocks = []
    for i, source in enumerate(sources, 1):
        text = source.get("content") or source.get("snippet") or ""
        text = text[:5000]
        source_blocks.append(
            f"[S{i}] TITLE: {source.get('title','Untitled')}\n"
            f"URL: {source.get('url','')}\n"
            f"EXCERPT: {text}"
        )
    prompt = f"""Research question:
{query}

Research plan:
{plan}

Retrieved sources:
{chr(10).join(source_blocks)}

Write a careful evidence-grounded research synthesis. Cite retrieved sources inline using [S1], [S2], etc.
Only cite a source when its supplied excerpt is relevant. Do not invent facts, quotations, source details, or citations.
Clearly distinguish well-supported findings from uncertainty. If the supplied evidence is insufficient, say so.
Return ONLY valid JSON with:
- "executive_summary": string
- "key_findings": array of strings, with inline source markers
- "detailed_analysis": string, organized with useful Markdown headings and inline source markers
- "limitations": array of strings
- "open_questions": array of strings
- "conclusion": string"""
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": "You are a rigorous research analyst. Ground every factual claim in supplied evidence. Output valid JSON only."},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    import json
    return json.loads(response.choices[0].message.content)
