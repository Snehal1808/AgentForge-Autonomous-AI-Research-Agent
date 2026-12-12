# AgentForge — Free, Local-First AI Research Agent

**Live demo:** https://agentforge18.streamlit.app/


AgentForge is a Streamlit research assistant designed to run without paid LLM or search API credentials.

## Free technology stack

| Component | Technology | API key required? |
|---|---|---|
| Local LLM | Ollama + Qwen 2.5 3B | No |
| Web search | DuckDuckGo via ddgs | No |
| Page extraction | Trafilatura + BeautifulSoup | No |
| User interface | Streamlit | No |
| Research history | SQLite | No |
| PDF export | ReportLab | No |

## 1. Install Ollama

Download and install Ollama from https://ollama.com.

Open PowerShell or a terminal and download the default model:

    ollama pull qwen2.5:3b

Ollama normally runs as a background service after installation. If it is not running, start it with:

    ollama serve

Keep Ollama running while using AgentForge.

Model suggestions:
- qwen2.5:1.5b: smaller download and lower memory use.
- qwen2.5:3b: default balance for a typical development laptop.
- qwen2.5:7b: potentially stronger results, but needs more memory and compute.

Download the model you want and set OLLAMA_MODEL in .env accordingly.

## 2. Set up AgentForge

Windows PowerShell:

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    Copy-Item .env.example .env

macOS/Linux:

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env

No API keys need to be entered in .env.

Default .env configuration:

    LLM_PROVIDER=ollama
    OLLAMA_BASE_URL=http://localhost:11434
    OLLAMA_MODEL=qwen2.5:3b
    OLLAMA_TIMEOUT=180

## 3. Run AgentForge

From the project root:

    streamlit run app.py

Open the local URL printed by Streamlit, usually http://localhost:8501.

## How the prototype works

1. The local Ollama model converts the research query into focused research questions.
2. DuckDuckGo is queried for each question using the ddgs package.
3. Trafilatura and BeautifulSoup attempt to extract readable content from returned webpages.
4. The local model synthesizes the collected evidence and uses source markers such as [S1].
5. AgentForge builds Markdown/PDF output and stores research history in SQLite.

## Troubleshooting

- Ollama not reachable: confirm Ollama is running and that http://localhost:11434 is accessible.
- Model missing: run ollama pull qwen2.5:3b or change OLLAMA_MODEL to a model installed locally.
- Model too slow / timeout: use a smaller model or increase OLLAMA_TIMEOUT.
- Search errors: check internet access and retry later. DuckDuckGo's public search interface may throttle automated requests.
- No webpage content: some websites block automated requests or render their content with JavaScript.

## Deployment note

This configuration is intended for local execution on your laptop. Streamlit Community Cloud cannot normally access an Ollama service running on your personal computer. A public hosted app needs a separately hosted inference endpoint or a self-hosted server. Do not expose an unauthenticated Ollama port directly to the public internet.

SQLite data on ephemeral hosting may be lost when the app restarts or rebuilds. Use persistent storage for a production deployment.

## Current limitations

- This is a sequential research prototype, not yet the complete LangGraph multi-agent architecture.
- DuckDuckGo results and extraction are best-effort and may be incomplete.
- Local model quality and speed depend on laptop hardware.
- Citation markers link generated claims to retrieved source records; they do not independently prove that each source supports every claim. Review the original sources before relying on the report.

## Roadmap

- LangGraph orchestration and checkpointed state.
- Independent technical, market, and critical-analysis research agents.
- Iterative research evaluation and bounded refinement.
- Claim-level evidence mapping and citation auditing.
- Human approval checkpoints.
- Evaluation over a manually verified 30–50 task research benchmark.
