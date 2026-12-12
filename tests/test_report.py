from report.generator import build_markdown_report

def test_report_contains_query_and_source():
    report = build_markdown_report(
        "Test question",
        {"objective": "Test objective", "questions": ["Question one"]},
        {
            "executive_summary": "Summary",
            "key_findings": ["Finding [S1]"],
            "detailed_analysis": "Analysis",
            "limitations": ["Limitation"],
            "open_questions": [],
            "conclusion": "Conclusion",
        },
        [{"title": "Example source", "url": "https://example.com", "published_date": None}],
    )
    assert "Test question" in report
    assert "[S1]" in report
    assert "https://example.com" in report
