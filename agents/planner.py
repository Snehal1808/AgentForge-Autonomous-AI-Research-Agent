import json
from openai import OpenAI
from config import OPENAI_MODEL

def create_research_plan(query: str, depth: str = "Standard") -> dict:
    client = OpenAI()
    prompt = f"""Create a practical web research plan for this question:
{query}

Depth: {depth}
Return ONLY valid JSON with:
- "objective": concise objective
- "questions": list of 4 to 7 focused research questions
- "approach": short explanation of research approach
- "source_preferences": list of useful source types
Avoid redundant questions."""
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": "You are an expert research planner. Output valid JSON only."},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    data = json.loads(response.choices[0].message.content)
    if not isinstance(data.get("questions"), list) or not data["questions"]:
        raise ValueError("Planner returned no research questions.")
    return data
