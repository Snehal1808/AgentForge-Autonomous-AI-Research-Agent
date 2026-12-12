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


## Run the benchmark locally

The runner executes the same planner, search, extraction, synthesis and citation-audit modules used by the Streamlit app. It does not use canned answers.

1. Install project dependencies and configure the same LLM provider used by the app.
2. Make sure the provider is reachable (Ollama running locally, or a valid Gemini key and model configured).
3. Start with a small smoke test:

```bash
python -m evaluation.runner --limit 1 --depth Quick --max-results 2
```

4. Run the full CSV:

```bash
python -m evaluation.runner --dataset evaluation/benchmark_template.csv --depth Standard --max-results 4
```

5. The runner creates a timestamped folder under `evaluation/results/` containing:
   - `results.json`: full per-task plans, sources, research, audit and metrics.
   - `summary.json`: completion rate, macro process metrics, mean latency and provider/model metadata.
   - `human_review.csv`: one row per task with blank human-review columns ready for annotation.

Use `--output-dir path/to/folder` to choose a specific output directory, `--limit N` to smoke-test only N tasks, and `--no-extract` to skip webpage extraction. Failed tasks are recorded and the batch continues.

The benchmark CSV uses semicolon-separated expected terms. Add 30–50 varied, non-duplicative tasks before drawing conclusions. Expected-term coverage is only literal matching against retrieved titles/snippets/text; it is not semantic relevance.

## Human review

For each task, fill the human-review columns in `human_review.csv`:
- `human_source_relevance_1_to_5`: rate the retrieved source set's relevance and authority.
- `human_claim_support_pct`: percentage of sampled factual claims supported by cited source text.
- `human_contradictions_found`: count of material contradictions or unsupported numerical conflicts found.

Keep reviewer notes and the specific claim/source evidence in a separate annotation log if needed. Use the same sampling rubric across model configurations. Compare runs only when dataset, depth, search budget and extraction settings are held constant. Record the model/provider because free hosted models can change or be rate-limited.

The runner is intended for local research experiments. It does not upload benchmark outputs to the Streamlit Cloud app; the cloud filesystem may be ephemeral. Never commit API keys or confidential benchmark data.
