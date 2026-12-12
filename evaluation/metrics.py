"""Transparent, reproducible metrics for a completed AgentForge run.

These metrics assess process quality, not factual truth. Human-reviewed benchmark
labels are required to measure factual correctness or source relevance rigorously.
"""
import re
from urllib.parse import urlparse

MARKER_RE = re.compile(r"\\[S(\\d+)\\]")


def evaluate_run(research: dict, sources: list[dict]) -> dict:
    findings = research.get("key_findings") or []
    audit = research.get("citation_audit") or {}
    checks = audit.get("checks") or []
    source_ids = {f"S{i}" for i in range(1, len(sources) + 1)}

    finding_markers = [set(f"S{n}" for n in MARKER_RE.findall(str(item))) for item in findings]
    valid_cited_findings = sum(bool(markers & source_ids) for markers in finding_markers)
    all_markers = set().union(*finding_markers) if finding_markers else set()
    invalid_markers = all_markers - source_ids
    audit_counts = {key: sum(1 for item in checks if item.get("status") == key)
                    for key in ("supported", "partially_supported", "unsupported", "unverifiable")}
    domains = {urlparse(s.get("url", "")).netloc.lower().removeprefix("www.")
               for s in sources if urlparse(s.get("url", "")).netloc}
    extracted = sum(bool(s.get("content")) for s in sources)
    dated = sum(bool(s.get("published_date")) for s in sources)

    return {
        "finding_count": len(findings),
        "source_count": len(sources),
        "citation_coverage_pct": round(100 * valid_cited_findings / len(findings), 1) if findings else 0.0,
        "invalid_marker_count": len(invalid_markers),
        "invalid_marker_rate_pct": round(100 * len(invalid_markers) / len(all_markers), 1) if all_markers else 0.0,
        "audit_counts": audit_counts,
        "strict_supported_pct": round(100 * audit_counts["supported"] / len(checks), 1) if checks else None,
        "partially_supported_pct": round(100 * audit_counts["partially_supported"] / len(checks), 1) if checks else None,
        "extraction_coverage_pct": round(100 * extracted / len(sources), 1) if sources else 0.0,
        "publication_date_coverage_pct": round(100 * dated / len(sources), 1) if sources else 0.0,
        "unique_domains": len(domains),
        "domain_list": sorted(domains),
        "interpretation": "Process metrics only. They do not establish factual accuracy, completeness, or source relevance.",
    }


def compare_with_benchmark(run_metrics: dict, expected_terms: list[str], sources: list[dict]) -> dict:
    """Simple transparent term coverage; use only as a screening signal, not semantic relevance."""
    corpus = " ".join(" ".join(str(s.get(k) or "") for k in ("title", "snippet", "content")) for s in sources).lower()
    terms = [str(term).strip().lower() for term in expected_terms if str(term).strip()]
    matched = [term for term in terms if term in corpus]
    return {
        "expected_terms": len(terms),
        "matched_terms": matched,
        "term_coverage_pct": round(100 * len(matched) / len(terms), 1) if terms else None,
        "warning": "Literal term coverage is not a semantic relevance or factual-accuracy score.",
    }
