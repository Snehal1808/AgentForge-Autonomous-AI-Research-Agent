# AgentForge — Autonomous AI Research Agent

**Live demo:** https://agentforge18.streamlit.app/

AgentForge plans a research task, searches the web, extracts available page text, synthesizes findings with source markers, and exports a Markdown/PDF report.

## Free inference options

| Mode | Provider | Best use | Credentials |
|---|---|---|---|
| Local | Ollama + Qwen 2.5 3B | Private local development; no API key | None |
| Hosted | Google Gemini API (AI Studio) | Public Streamlit Cloud demo | Free-tier API key; quotas apply |

The hosted provider is optional. Local Ollama remains the default when no Gemini key is configured.

## Run locally with Ollama

1. Install Ollama from https://ollama.com.
2. Pull the default model:

       ollama pull qwen2.5:3b

3. Create and activate a virtual environment:

   **Windows PowerShell**
   
       python -m venv .venv
       .venv\Scripts\Activate.ps1
       pip install -r requirements.txt
       Copy-Item .env.example .env

   **macOS/Linux**

       python -m venv .venv
       source .venv/bin/activate
       pip install -r requirements.txt
       cp .env.example .env

4. Start Ollama if it is not already running:

       ollama serve

5. Launch the app:

       streamlit run app.py

Open http://localhost:8501. The default local configuration is:

       LLM_PROVIDER=ollama
       OLLAMA_BASE_URL=http://localhost:11434
       OLLAMA_MODEL=qwen2.5:3b
       OLLAMA_TIMEOUT=180

## Enable hosted Gemini mode

1. Create an API key in Google AI Studio: https://aistudio.google.com/app/apikey
2. In the repository, open the Streamlit Community Cloud app and choose **Manage app → Settings → Secrets**.
3. Add the following TOML (replace the placeholder with your own key):

       LLM_PROVIDER = "gemini"
       GEMINI_API_KEY = "YOUR_GOOGLE_AI_STUDIO_KEY"
       GEMINI_MODEL = "gemini-3.5-flash-lite"
       LLM_TIMEOUT = "180"

4. Save the secrets and reboot the app.

Do not commit the API key to GitHub, put it in README/screenshots, or share it publicly. If the key is absent, the app uses local Ollama by default; on Streamlit Cloud, configure Gemini because cloud containers cannot reach Ollama running on your personal computer. Gemini free-tier availability, model access and rate limits depend on Google's current terms and account eligibility.

## How it works

1. The LLM planner turns the research prompt into focused research questions.
2. DuckDuckGo search retrieves candidate webpages for each question.
3. Trafilatura and BeautifulSoup attempt to extract readable page text.
4. The LLM synthesizes the collected evidence and includes source markers such as [S1].
5. A citation reviewer checks whether each key finding appears supported by the retrieved excerpts and flags unsupported, partial, missing or unverifiable citations.
6. Source domains, publication dates, freshness and extraction coverage are displayed where available.
7. AgentForge generates Markdown/PDF reports with the audit summary and stores sessions in SQLite.
8. The Evaluation dashboard reports citation coverage, invalid markers, extraction coverage and source-domain diversity across saved runs.

## Reproducible benchmark

Run a smoke test locally after configuring Ollama or Gemini:

    python -m evaluation.runner --limit 1 --depth Quick --max-results 2

Run the full benchmark dataset:

    python -m evaluation.runner --dataset evaluation/benchmark_template.csv --depth Standard --max-results 4

Each run creates a timestamped folder in `evaluation/results/` with per-task `results.json`, aggregate `summary.json`, and a `human_review.csv` annotation sheet. Expand the starter CSV to 30–50 manually verified tasks before drawing conclusions. See [evaluation/README.md](evaluation/README.md) for metric definitions and the human-review protocol. Generated run outputs are ignored by Git because they may contain prompts and retrieved webpage text.

## Technology

- Streamlit
- Ollama or Google Gemini REST API
- DuckDuckGo via the `ddgs` package
- Trafilatura and BeautifulSoup
- SQLite
- ReportLab

## Troubleshooting

- **Ollama unreachable:** confirm Ollama is running and http://localhost:11434 is accessible.
- **Model missing:** run `ollama pull qwen2.5:3b` or set `OLLAMA_MODEL` to an installed model.
- **Gemini key missing:** set `GEMINI_API_KEY` in Streamlit Cloud Secrets and set `LLM_PROVIDER = "gemini"`.
- **Gemini quota/rate limit:** wait for the quota window to reset, reduce research depth/results, or use local Ollama.
- **Search errors:** retry later; public search endpoints may throttle automated requests.
- **Extraction gaps:** some sites block automated requests or require JavaScript.

## Deployment and privacy notes

Streamlit Community Cloud cannot normally access an Ollama service running on your personal computer. Hosted Gemini mode is therefore the supported path for the public demo. The app sends prompts and extracted webpage text to the selected LLM provider; do not submit confidential material.

SQLite on ephemeral hosting may be reset when the app restarts or rebuilds. Treat cloud research history as temporary unless persistent storage is configured.

## Current limitations

- This is a sequential research prototype, not yet a full LangGraph multi-agent architecture.
- Search and extraction are best-effort and may be incomplete.
- Gemini free-tier usage is subject to quota, model availability and provider terms.
- Citation review is AI-assisted screening of retrieved excerpts, not independent fact verification; reviewers can make mistakes.
- Evaluation metrics are process indicators. Factual accuracy and source relevance require human annotation; see `evaluation/README.md` and `evaluation/benchmark_template.csv`.
- Publication dates may be missing or inconsistently formatted. Unknown dates are labelled rather than guessed.
- Source markers identify retrieved records; open original sources and verify important claims, numerical values and conflicting evidence.

## Roadmap

- LangGraph orchestration and checkpointed state.
- Independent technical, market and critical-analysis agents.
- Claim-level evidence mapping and citation auditing.
- Human approval checkpoints.
- Evaluation on a manually verified 30–50 task research benchmark (template and protocol now in `evaluation/`).
