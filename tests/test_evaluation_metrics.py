from evaluation.metrics import evaluate_run, compare_with_benchmark


def test_evaluate_run_counts_valid_and_invalid_markers():
    research = {
        "key_findings": ["Battery density improved [S1].", "Cost claim [S9].", "No citation here."],
        "citation_audit": {"checks": [
            {"status": "supported"}, {"status": "unsupported"}, {"status": "unverifiable"}
        ]},
    }
    sources = [
        {"url": "https://www.example.com/a", "content": "battery density", "published_date": "2026-01-01"},
        {"url": "https://journal.example.org/paper", "snippet": "battery"},
    ]
    result = evaluate_run(research, sources)
    assert result["citation_coverage_pct"] == 33.3
    assert result["invalid_marker_count"] == 1
    assert result["extraction_coverage_pct"] == 50.0
    assert result["publication_date_coverage_pct"] == 50.0
    assert result["unique_domains"] == 2
    assert result["audit_counts"]["supported"] == 1


def test_empty_run_returns_safe_zero_values():
    result = evaluate_run({}, [])
    assert result["citation_coverage_pct"] == 0.0
    assert result["extraction_coverage_pct"] == 0.0
    assert result["unique_domains"] == 0
    assert result["strict_supported_pct"] is None


def test_expected_term_coverage_is_literal_and_transparent():
    result = compare_with_benchmark({}, ["battery", "safety", "quantum"], [
        {"title": "Battery safety overview", "snippet": "", "content": ""}
    ])
    assert result["term_coverage_pct"] == 66.7
    assert result["matched_terms"] == ["battery", "safety"]
