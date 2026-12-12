"""Claim-level citation audit for generated research findings.

This is an LLM-assisted review, not proof of truth. It checks whether the
retrieved excerpts appear to support each finding and flags missing references.
"""
import re
from agents.llm import generate_json

MARKER_RE = re.compile(r"\[S(\d+)\]")


def audit_citations(research: dict, sources: list[dict]) -> dict:
    source_map = {f"S{i}": source for i, source in enumerate(sources, 1)}
    findings = research.get("key_findings") or []
    checks = []
    for index, finding in enumerate(findings, 1):
        markers = sorted(set(f"S{n}" for n in MARKER_RE.findall(str(finding))), key=lambda x: int(x[1:]))
        missing = [marker for marker in markers if marker not in source_map]
        checks.append({
            "claim_id": f"F{index}",
            "claim": str(finding),
            "citations": markers,
            "missing_citations": missing,
        })

    evidence_blocks = []
    used = sorted({ref for check in checks for ref in check["citations"] if ref in source_map},
                  key=lambda x: int(x[1:]))
    for ref in used:
        source = source_map[ref]
        excerpt = (source.get("content") or source.get("snippet") or "")[:3500]
        evidence_blocks.append(
            f"[{ref}] {source.get('title','Untitled')}\nURL: {source.get('url','')}\n"
            f"Date: {source.get('published_date') or 'Unknown'}\nEvidence: {excerpt}"
        )

    if checks and evidence_blocks:
        prompt = f"""Audit each research finding against ONLY the supplied source excerpts.
Return JSON with key "reviews", an array with one object per claim:
claim_id, status (supported, partially_supported, unsupported, unverifiable),
reason (brief explanation), source_refs (array).
Do not use outside knowledge. A title/snippet alone is weak evidence. If an excerpt
does not explicitly support the material claim, mark unsupported or unverifiable.
Flag outdated or undated evidence in the reason when relevant.

FINDINGS:
{checks}

SOURCE EXCERPTS:
{chr(10).join(evidence_blocks)}
"""
        try:
            raw = generate_json(
                "You are a skeptical citation auditor. Do not assume a citation supports a claim merely because it is attached. Return valid JSON only.",
                prompt,
                temperature=0.1,
            )
            reviews = raw.get("reviews", [])
            by_id = {str(item.get("claim_id")): item for item in reviews if isinstance(item, dict)}
            for check in checks:
                review = by_id.get(check["claim_id"], {})
                status = review.get("status", "unverifiable")
                if status not in {"supported", "partially_supported", "unsupported", "unverifiable"}:
                    status = "unverifiable"
                check["status"] = "unsupported" if check["missing_citations"] else status
                check["reason"] = (
                    "Invalid source marker(s): " + ", ".join(check["missing_citations"])
                    if check["missing_citations"] else str(review.get("reason", "Reviewer returned no assessment."))
                )
        except Exception as exc:
            for check in checks:
                check["status"] = "unverifiable" if not check["missing_citations"] else "unsupported"
                check["reason"] = "Automated evidence review unavailable; " + str(exc)[:240]
    else:
        for check in checks:
            check["status"] = "unsupported" if check["missing_citations"] else "unverifiable"
            check["reason"] = "No usable cited source excerpt was available for review."

    counts = {key: sum(1 for c in checks if c["status"] == key)
              for key in ("supported", "partially_supported", "unsupported", "unverifiable")}
    return {
        "checks": checks,
        "counts": counts,
        "notice": "AI-assisted screening of retrieved excerpts only; not independent fact verification.",
    }
