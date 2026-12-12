# AgentForge — Autonomous AI Research Agent

AgentForge is a Streamlit prototype that turns a broad research question into a structured research plan, searches the web, extracts source content, synthesizes findings, and creates a report with source-linked citation markers.

## Features

- LLM-powered research planning and question decomposition
- Tavily web search
- Optional webpage text extraction
- Evidence-grounded research synthesis
- Inline source markers such as `[S1]` and a source bibliography
- Markdown and PDF report export
- SQLite research history
- Streamlit interface

> This is a prototype. It currently uses a planner LLM call and a synthesis LLM call; it is not yet a fully autonomous multi-agent LangGraph system. Citation markers connect to retrieved sources, but do not guarantee that every claim has been independently verified.

## Requirements

- Python 3.10+
- OpenAI API key
- Tavily API key

## Setup

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API keys

Copy `.env.example` to `.env` and fill in your keys:

```env
OPENAI_API_KEY=...
TAVILY_API_KEY=...
OPENAI_MODEL=gpt-4o-mini
```

Never commit `.env` or publish API keys.

### 4. Run the application

```bash
streamlit run app.py
```

## Suggested test queries

1. Compare recent solid-state battery developments and commercialization challenges.
2. Assess the use of retrieval-augmented generation in enterprise knowledge systems.
3. Compare predictive maintenance approaches for aircraft turbofan engines.

## Project structure

```text
AgentForge/
├── agents/             # Planner and research synthesis
├── tools/              # Search and webpage extraction
├── report/             # Markdown and PDF generation
├── data/               # Local SQLite database (created at runtime)
├── app.py              # Streamlit application
├── database.py         # Research history persistence
├── config.py           # Environment configuration
└── requirements.txt
```

## Deployment

For Streamlit Community Cloud:

1. Push this repository to GitHub.
2. Create a new app in Streamlit Community Cloud.
3. Set the main file path to `app.py`.
4. Add `OPENAI_API_KEY`, `TAVILY_API_KEY`, and optionally `OPENAI_MODEL` in app secrets.
5. Deploy.

The app loads environment variables through `python-dotenv`; Streamlit secrets can also be mapped into environment variables if needed. For hosted deployment, add this near the top of `app.py` after `load_dotenv()` if using Streamlit secrets:

```python
for key in ["OPENAI_API_KEY", "TAVILY_API_KEY", "OPENAI_MODEL"]:
    if key in st.secrets:
        os.environ[key] = str(st.secrets[key])
```

SQLite on ephemeral hosting may not provide durable storage across rebuilds. Use managed persistent storage for production.

## Roadmap

- Replace the sequential prototype with a LangGraph stateful workflow.
- Add independent technical, market, and critical-analysis agents.
- Add bounded iterative research based on evaluator feedback.
- Add claim-level evidence records and stronger citation verification.
- Add human approval checkpoints.
- Add evaluation on a manually verified 30–50 task benchmark.
- Add structured observability, cost and latency tracking.

## Responsible use

Review original sources before relying on the report. Search ranking, extracted page text, model synthesis, and citation relevance can all be imperfect. Do not use the prototype as the sole basis for high-stakes decisions.
