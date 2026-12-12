from agents.llm import generate_json


def create_research_plan(query: str, depth: str = "Standard") -> dict:
    question_count = {"Quick": 3, "Standard": 5, "Deep": 7}.get(depth, 5)
    prompt = f"""Create a practical web research plan for this question:
{query}

Depth: {depth}
Return a JSON object with:
- objective: concise objective
- questions: {question_count} focused research questions
- approach: short explanation of research approach
- source_preferences: list of useful source types
Avoid redundant questions. Make questions suitable for web search."""
    data = generate_json(
        "You are an expert research planner. Return valid JSON only.",
        prompt,
        temperature=0.2,
    )
    questions = data.get("questions")
    if not isinstance(questions, list) or not questions:
        raise ValueError("Planner returned no research questions.")
    data["questions"] = [str(q).strip() for q in questions if str(q).strip()]
    return data
