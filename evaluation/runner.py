"""Run a reproducible benchmark through the real AgentForge research pipeline."""
import argparse
import csv
import json
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

from agents.planner import create_research_plan
from agents.researcher import synthesize_research
from agents.reviewer import audit_citations
from evaluation.metrics import evaluate_run, compare_with_benchmark
from tools.search import search_web
from tools.extractor import enrich_results
from tools.quality import annotate_sources
from config import LLM_PROVIDER, OLLAMA_MODEL, GEMINI_MODEL

def load_tasks(dataset_path: str) -> list[dict]:
    with open(dataset_path, newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    tasks = []
    for row in rows:
        query = (row.get("query") or "").strip()
        if not query:
            continue
        terms = [term.strip() for term in (row.get("expected_terms") or "").split(";") if term.strip()]
        tasks.append({"task_id": (row.get("task_id") or f"T{len(tasks)+1:03d}").strip(),
                      "query": query, "expected_terms": terms})
    return tasks

def run_task(task: dict, depth: str = "Standard", max_results: int = 4, extract_text: bool = True) -> dict:
    started = time.perf_counter()
    record = {"task_id": task["task_id"], "query": task["query"], "status": "failed",
              "depth": depth, "max_results_per_question": max_results, "source_count": 0}
    try:
        plan = create_research_plan(task["query"], depth)
        collected, seen = [], set()
        for question in plan.get("questions", []):
            for item in search_web(question, max_results=max_results):
                url = item.get("url")
                if url and url not in seen:
                    seen.add(url)
                    collected.append(item)
        if not collected:
            raise RuntimeError("No search results returned for this task.")
        sources = enrich_results(collected[:12]) if extract_text else collected[:20]
        sources = annotate_sources(sources)
        research = synthesize_research(task["query"], plan, sources)
        research["citation_audit"] = audit_citations(research, sources)
        metrics = evaluate_run(research, sources)
        lexical = compare_with_benchmark(metrics, task["expected_terms"], sources)
        record.update({"status": "completed", "plan": plan, "research": research,
                       "citation_audit": research["citation_audit"], "sources": sources,
                       "metrics": metrics, "expected_term_screen": lexical,
                       "source_count": len(sources)})
    except Exception as exc:
        record["error"] = f"{type(exc).__name__}: {exc}"
    record["latency_seconds"] = round(time.perf_counter() - started, 2)
    return record

def aggregate_results(results: list[dict]) -> dict:
    completed = [item for item in results if item.get("status") == "completed"]
    def macro(key):
        values = [item["metrics"][key] for item in completed if item.get("metrics", {}).get(key) is not None]
        return round(statistics.mean(values), 2) if values else None
    return {"attempted_tasks": len(results), "completed_tasks": len(completed),
            "failed_tasks": len(results) - len(completed),
            "workflow_completion_pct": round(100 * len(completed) / len(results), 2) if results else 0.0,
            "macro_citation_coverage_pct": macro("citation_coverage_pct"),
            "macro_invalid_marker_rate_pct": macro("invalid_marker_rate_pct"),
            "macro_extraction_coverage_pct": macro("extraction_coverage_pct"),
            "macro_freshness_coverage_pct": macro("publication_date_coverage_pct"),
            "macro_expected_term_coverage_pct": round(statistics.mean([x["expected_term_screen"]["term_coverage_pct"] for x in completed if x["expected_term_screen"]["term_coverage_pct"] is not None]), 2) if any(x["expected_term_screen"]["term_coverage_pct"] is not None for x in completed) else None,
            "mean_latency_seconds": round(statistics.mean([x["latency_seconds"] for x in results]), 2) if results else 0.0,
            "total_sources": sum(x.get("source_count", 0) for x in completed),
            "interpretation": "Macro averages give each completed task equal weight. Process and lexical metrics are not factual-accuracy or semantic-relevance scores."}

def save_results(results: list[dict], output_dir: str) -> dict:
    folder = Path(output_dir)
    folder.mkdir(parents=True, exist_ok=True)
    summary = aggregate_results(results)
    summary["provider"] = LLM_PROVIDER
    summary["model"] = GEMINI_MODEL if LLM_PROVIDER == "gemini" else OLLAMA_MODEL
    summary["created_at_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (folder / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    (folder / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    fields = ["task_id", "query", "status", "latency_seconds", "source_count",
              "citation_coverage_pct", "invalid_marker_rate_pct", "extraction_coverage_pct",
              "publication_date_coverage_pct", "expected_term_coverage_pct",
              "human_source_relevance_1_to_5", "human_claim_support_pct",
              "human_contradictions_found", "error"]
    with (folder / "human_review.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for item in results:
            metrics = item.get("metrics", {})
            lexical = item.get("expected_term_screen", {})
            writer.writerow({"task_id": item.get("task_id"), "query": item.get("query"),
                "status": item.get("status"), "latency_seconds": item.get("latency_seconds"),
                "source_count": item.get("source_count", 0),
                "citation_coverage_pct": metrics.get("citation_coverage_pct"),
                "invalid_marker_rate_pct": metrics.get("invalid_marker_rate_pct"),
                "extraction_coverage_pct": metrics.get("extraction_coverage_pct"),
                "publication_date_coverage_pct": metrics.get("publication_date_coverage_pct"),
                "expected_term_coverage_pct": lexical.get("term_coverage_pct"), "error": item.get("error", "")})
    return summary

def main():
    parser = argparse.ArgumentParser(description="Run AgentForge over a CSV benchmark dataset.")
    parser.add_argument("--dataset", default="evaluation/benchmark_template.csv")
    parser.add_argument("--output-dir", default=None, help="Output folder; defaults to a timestamped folder under evaluation/results/.")
    parser.add_argument("--depth", choices=["Quick", "Standard", "Deep"], default="Standard")
    parser.add_argument("--max-results", type=int, default=4)
    parser.add_argument("--limit", type=int, default=0, help="Run only the first N tasks; 0 runs all.")
    parser.add_argument("--no-extract", action="store_true", help="Skip webpage text extraction.")
    args = parser.parse_args()
    tasks = load_tasks(args.dataset)
    if args.limit > 0:
        tasks = tasks[:args.limit]
    if not tasks:
        parser.error("The dataset contains no non-empty query rows.")
    results = []
    for index, task in enumerate(tasks, 1):
        print(f"[{index}/{len(tasks)}] {task['task_id']}: {task['query']}")
        result = run_task(task, args.depth, args.max_results, not args.no_extract)
        results.append(result)
        print(f"  {result['status']} · {result['latency_seconds']}s" + (f" · {result.get('error')}" if result.get("error") else ""))
    output_dir = args.output_dir or str(Path("evaluation/results") / datetime.now(timezone.utc).strftime("run_%Y%m%d_%H%M%S"))
    summary = save_results(results, output_dir)
    print(json.dumps(summary, indent=2))
    print(f"Saved results to {Path(output_dir).resolve()}")

if __name__ == "__main__":
    main()
