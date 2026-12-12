import json
from evaluation import runner

def test_load_tasks_parses_semicolon_terms(tmp_path):
    dataset = tmp_path / "tasks.csv"
    dataset.write_text("task_id,query,expected_terms\nT1,Compare batteries,energy density;safety\nT2,,ignored\n", encoding="utf-8")
    tasks = runner.load_tasks(str(dataset))
    assert len(tasks) == 1
    assert tasks[0]["task_id"] == "T1"
    assert tasks[0]["expected_terms"] == ["energy density", "safety"]

def test_run_task_completes_pipeline_with_stubbed_dependencies(monkeypatch):
    monkeypatch.setattr(runner, "create_research_plan", lambda q, d: {"questions": ["battery safety"]})
    monkeypatch.setattr(runner, "search_web", lambda q, max_results: [{"url": "https://example.org/a", "title": "Battery", "snippet": "safety", "content": ""}])
    monkeypatch.setattr(runner, "enrich_results", lambda items: [{**items[0], "content": "battery safety"}])
    monkeypatch.setattr(runner, "annotate_sources", lambda items: items)
    monkeypatch.setattr(runner, "synthesize_research", lambda q, p, s: {"key_findings": ["Battery safety [S1]."]})
    monkeypatch.setattr(runner, "audit_citations", lambda r, s: {"checks": [{"status": "supported"}]})
    result = runner.run_task({"task_id": "T1", "query": "Compare batteries", "expected_terms": ["battery", "safety"]})
    assert result["status"] == "completed"
    assert result["source_count"] == 1
    assert result["metrics"]["citation_coverage_pct"] == 100.0
    assert result["expected_term_screen"]["term_coverage_pct"] == 100.0

def test_failed_task_is_recorded_without_stopping_batch(monkeypatch):
    monkeypatch.setattr(runner, "create_research_plan", lambda q, d: {"questions": ["x"]})
    monkeypatch.setattr(runner, "search_web", lambda q, max_results: [])
    result = runner.run_task({"task_id": "T2", "query": "No results", "expected_terms": []})
    assert result["status"] == "failed"
    assert "No search results" in result["error"]

def test_aggregate_and_save_results(tmp_path):
    results = [{"task_id": "T1", "query": "q", "status": "completed", "latency_seconds": 2.0, "source_count": 1,
                "metrics": {"citation_coverage_pct": 80.0, "invalid_marker_rate_pct": 0.0, "extraction_coverage_pct": 100.0, "publication_date_coverage_pct": 50.0},
                "expected_term_screen": {"term_coverage_pct": 75.0}},
               {"task_id": "T2", "query": "q2", "status": "failed", "latency_seconds": 1.0, "error": "search unavailable"}]
    summary = runner.save_results(results, str(tmp_path))
    assert summary["workflow_completion_pct"] == 50.0
    assert summary["macro_citation_coverage_pct"] == 80.0
    assert json.loads((tmp_path / "summary.json").read_text())["failed_tasks"] == 1
    assert (tmp_path / "results.json").exists()
    assert (tmp_path / "human_review.csv").exists()
