# AgentForge evaluation protocol

## What is measured

The in-app metrics report citation coverage, invalid source markers, reviewer audit labels, extracted-text coverage, publication-date coverage and unique publisher domains. These are workflow/process indicators, not proof of factual correctness.

The optional expected-term coverage is a transparent lexical screening metric. It does not understand synonyms or context and must not be presented as semantic relevance.

## Build a manually verified benchmark

1. Expand `benchmark_template.csv` to 30–50 distinct research tasks across several domains.
2. For every task, record expected concepts, 3–8 authoritative sources, publication date requirements, and reviewer notes.
3. Run each task at a fixed depth and search-result budget. Record model/provider, model name, date, latency and whether the workflow completed.
4. A human reviewer checks a sample of generated claims against the original sources and labels each claim supported, partially supported, unsupported or unverifiable.
5. Report macro averages across tasks; do not let one source-rich task dominate the score.

## Recommended metrics

- Workflow completion rate = completed runs / attempted runs.
- Citation coverage = key findings with at least one valid source marker / all key findings.
- Invalid marker rate = invalid distinct markers / all distinct markers.
- Strict citation support = human-verified supported claims / all human-reviewed claims. Keep partial support separate.
- Source relevance = human-rated relevant sources / human-rated sources.
- Evidence extraction coverage = sources with extracted page text / retrieved sources.
- Freshness coverage = sources with a parseable publication date / retrieved sources.
- Latency = wall-clock seconds per run, recorded by the runner/operator.
- Factual consistency = human review of contradictions, unsupported numbers and conflicts between sections.

Never use the LLM citation reviewer as the sole ground truth for evaluation. It is one system component being evaluated.
