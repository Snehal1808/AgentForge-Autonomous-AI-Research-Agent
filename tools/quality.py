"""Source metadata and freshness helpers."""
from datetime import date, datetime, timezone
from urllib.parse import urlparse


def annotate_sources(sources: list[dict]) -> list[dict]:
    today = datetime.now(timezone.utc).date()
    annotated = []
    for original in sources:
        source = dict(original)
        host = urlparse(source.get("url", "")).netloc.lower()
        source["domain"] = host.removeprefix("www.") or "Unknown publisher"
        raw_date = str(source.get("published_date") or "").strip()
        parsed = None
        if raw_date:
            try:
                parsed = date(int(raw_date[:4]), 1, 1) if len(raw_date) == 4 and raw_date.isdigit() else date.fromisoformat(raw_date[:10])
            except ValueError:
                try:
                    parsed = datetime.fromisoformat(raw_date.replace("Z", "+00:00")).date()
                except ValueError:
                    parsed = None
        if parsed is None:
            source["freshness"] = "Date unknown"
            source["age_days"] = None
        else:
            age = (today - parsed).days
            source["age_days"] = age
            if age < 0:
                source["freshness"] = "Future/invalid date — verify"
            elif age <= 365:
                source["freshness"] = "Published within 1 year"
            elif age <= 3 * 365:
                source["freshness"] = "1–3 years old"
            else:
                source["freshness"] = "Over 3 years old"
        annotated.append(source)
    return annotated
