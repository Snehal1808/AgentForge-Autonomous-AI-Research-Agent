import requests
import streamlit as st
from dotenv import load_dotenv

from config import LLM_PROVIDER, OLLAMA_BASE_URL, OLLAMA_MODEL, GEMINI_MODEL, GEMINI_API_KEY
from agents.planner import create_research_plan
from agents.researcher import synthesize_research
from agents.reviewer import audit_citations
from database import init_db, save_research, list_research, get_research
from report.generator import build_markdown_report, markdown_to_pdf
from tools.search import search_web
from tools.extractor import enrich_results
from tools.quality import annotate_sources
from evaluation.metrics import evaluate_run

load_dotenv()
st.set_page_config(page_title="AgentForge | Research Assistant", page_icon="🔎", layout="wide")
init_db()


def check_llm() -> tuple[bool, str]:
    if LLM_PROVIDER == "gemini":
        if not GEMINI_API_KEY:
            return False, "Gemini API key is missing. Add GEMINI_API_KEY in Streamlit Cloud Secrets."
        try:
            response = requests.get(
                f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}",
                headers={"x-goog-api-key": GEMINI_API_KEY},
                timeout=8,
            )
            if response.status_code == 404:
                return False, f"Gemini model '{GEMINI_MODEL}' is unavailable. Update GEMINI_MODEL in Secrets."
            if response.status_code == 400 or response.status_code == 401 or response.status_code == 403:
                return False, "Gemini API rejected the key or model request. Check the API key and API access."
            response.raise_for_status()
            model_info = response.json()
            methods = model_info.get("supportedGenerationMethods", [])
            if "generateContent" not in methods:
                return False, f"Gemini model '{GEMINI_MODEL}' does not support generateContent."
            return True, f"Gemini API connected · {GEMINI_MODEL}"
        except requests.Timeout:
            return False, "Gemini model check timed out. Retry shortly."
        except requests.RequestException:
            return False, "Could not verify Gemini model availability. Check API access and network."
    if LLM_PROVIDER == "ollama":
        try:
            response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=4)
            response.raise_for_status()
            installed = [m.get("name", "") for m in response.json().get("models", [])]
            ready = any(name == OLLAMA_MODEL or name.startswith(OLLAMA_MODEL + ":") for name in installed)
            if ready:
                return True, f"Ollama is running and {OLLAMA_MODEL} is installed."
            return False, f"Model not installed. Run: ollama pull {OLLAMA_MODEL}"
        except Exception:
            return False, "Ollama is not reachable. For cloud deployment, configure Gemini in Secrets."
    return False, f"Unsupported LLM_PROVIDER: {LLM_PROVIDER}. Choose ollama or gemini."

with st.sidebar:
    st.title("🔎 AgentForge")
    st.caption("Autonomous AI Research Agent · Local + hosted free-tier modes")
    page = st.radio("Workspace", ["New research", "Research history", "Evaluation", "About"])
    st.divider()
    st.caption("System status")
    llm_ok, llm_status = check_llm()
    provider_label = "Gemini · Hosted LLM" if LLM_PROVIDER == "gemini" else "Ollama · Local LLM"
    st.write(("🟢 " if llm_ok else "🔴 ") + provider_label)
    st.caption(llm_status)
    st.write("🟢 Public web + academic search · No key")
    st.write("🟢 SQLite · Local history")
    st.caption("No paid API subscription required; hosted free-tier quotas apply.")

if page == "New research":
    st.markdown("""
    <div style="padding:1.25rem 1.5rem;border-radius:16px;background:linear-gradient(120deg,#172554,#4338ca);color:white;margin-bottom:1rem">
      <h1 style="margin:0">AgentForge</h1>
      <p style="margin:.4rem 0 0 0">Plan, investigate and synthesize research using local or hosted AI inference and free web search.</p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("Start a research task")
    query = st.text_area(
        "Research question",
        placeholder="Example: Compare recent advances in solid-state batteries, technical limitations, leading companies and commercialization outlook.",
        height=115,
    )
    col1, col2, col3 = st.columns(3)
    with col1:
        max_results = st.slider("Search results per question", 2, 6, 4)
    with col2:
        depth = st.selectbox("Research depth", ["Quick", "Standard", "Deep"], index=1)
    with col3:
        extract_text = st.checkbox("Extract webpage text", value=True)

    run = st.button(
        "🚀 Start research",
        type="primary",
        use_container_width=True,
        disabled=not query.strip(),
    )

    if run:
        if not llm_ok:
            st.error(llm_status)
            if LLM_PROVIDER == "ollama":
                st.info(
                    "Install Ollama from https://ollama.com, then run "
                    f"ollama pull {OLLAMA_MODEL} in a terminal. Keep Ollama running while AgentForge is open."
                )
            else:
                st.info("Add GEMINI_API_KEY under Streamlit Cloud → Manage app → Settings → Secrets, then reboot the app.")
        else:
            try:
                with st.status("Running research workflow...", expanded=True) as status:
                    st.write("1. Planning research questions with the configured AI model")
                    plan = create_research_plan(query, depth)
                    for question in plan["questions"]:
                        st.markdown(f"- {question}")

                    st.write("2. Searching the web across multiple free search engines")
                    collected, seen = [], set()
                    for index, question in enumerate(plan["questions"], start=1):
                        st.write(f"Searching question {index}/{len(plan['questions'])}")
                        for result in search_web(question, max_results=max_results):
                            url = result.get("url")
                            if url and url not in seen:
                                seen.add(url)
                                collected.append(result)

                    if not collected:
                        st.error(
                            "No search results were returned by the available public search engines. "
                            "They may be temporarily rate-limiting the app. Please retry in a few minutes."
                        )
                        st.stop()

                    if extract_text:
                        st.write("3. Extracting readable content from retrieved webpages")
                        sources = enrich_results(collected[:12])
                    else:
                        sources = collected[:20]

                    sources = annotate_sources(sources)
                    st.write(f"Retrieved {len(sources)} unique source records.")
                    st.write("4. Synthesizing findings with the configured AI model")
                    research = synthesize_research(query, plan, sources)

                    st.write("5. Auditing claim-to-source support")
                    research["citation_audit"] = audit_citations(research, sources)

                    st.write("6. Generating report and saving research history")
                    report_md = build_markdown_report(query, plan, research, sources)
                    research_id = save_research(query, plan, research, sources, report_md)
                    status.update(label="Research completed", state="complete", expanded=False)

                st.session_state["latest"] = {
                    "id": research_id,
                    "query": query,
                    "plan": plan,
                    "research": research,
                    "sources": sources,
                    "report": report_md,
                }
            except Exception as exc:
                st.error("The research workflow could not be completed.")
                st.warning(str(exc))
                with st.expander("Technical details"):
                    st.exception(exc)

    result = st.session_state.get("latest")
    if result:
        st.divider()
        st.subheader("Research results")
        m1, m2, m3 = st.columns(3)
        m1.metric("Sources collected", len(result["sources"]))
        m2.metric("Research questions", len(result["plan"].get("questions", [])))
        m3.metric("Research session", f"#{result['id']}")

        summary_tab, plan_tab, audit_tab, sources_tab, report_tab = st.tabs(
            ["Executive summary", "Research plan", "Citation audit", "Sources", "Full report"]
        )
        with summary_tab:
            st.markdown(result["research"].get("executive_summary", "No summary returned."))
            st.markdown("#### Key findings")
            for finding in result["research"].get("key_findings", []):
                st.markdown(f"- {finding}")
            st.markdown("#### Limitations and uncertainties")
            for limitation in result["research"].get("limitations", []):
                st.markdown(f"- {limitation}")

        with plan_tab:
            st.markdown(f"**Objective:** {result['plan'].get('objective', '')}")
            for question in result["plan"].get("questions", []):
                st.markdown(f"- {question}")
            st.markdown("#### Research approach")
            st.write(result["plan"].get("approach", ""))

        with audit_tab:
            audit = result["research"].get("citation_audit", {})
            counts = audit.get("counts", {})
            st.caption(audit.get("notice", "AI-assisted screening only; verify important claims manually."))
            metrics = evaluate_run(result["research"], result["sources"])
            q1, q2, q3, q4 = st.columns(4)
            q1.metric("Citation coverage", f"{metrics['citation_coverage_pct']}%")
            q2.metric("Invalid markers", metrics["invalid_marker_count"])
            q3.metric("Text extraction", f"{metrics['extraction_coverage_pct']}%")
            q4.metric("Publisher domains", metrics["unique_domains"])
            st.caption("Process indicators only; these do not establish factual accuracy.")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Supported", counts.get("supported", 0))
            c2.metric("Partially supported", counts.get("partially_supported", 0))
            c3.metric("Unsupported", counts.get("unsupported", 0))
            c4.metric("Unverifiable", counts.get("unverifiable", 0))
            for check in audit.get("checks", []):
                with st.expander(f"{check.get('claim_id')} · {check.get('status', 'unverifiable').replace('_', ' ').title()}"):
                    st.write(check.get("claim", ""))
                    refs = check.get("citations", [])
                    st.caption("Citations: " + (", ".join("[" + x + "]" for x in refs) or "None"))
                    st.write(check.get("reason", "No reviewer explanation available."))

        with sources_tab:
            if not result["sources"]:
                st.warning("No search results were returned. Try a different query.")
            for index, source in enumerate(result["sources"], 1):
                title = source.get("title") or source.get("url") or "Untitled source"
                with st.expander(f"[S{index}] {title}"):
                    st.caption("Publisher/domain: " + str(source.get("domain") or "Unknown"))
                    st.caption("Publication date: " + str(source.get("published_date") or "Not supplied"))
                    st.caption("Freshness: " + str(source.get("freshness") or "Date unknown"))
                    st.caption("Evidence extracted: " + ("Yes" if source.get("content") else "No — snippet/metadata only"))
                    st.write(source.get("content") or source.get("snippet") or "No page text extracted.")
                    if source.get("url"):
                        st.link_button("Open original source", source["url"])

        with report_tab:
            st.markdown(result["report"])
            st.download_button(
                "⬇️ Download Markdown report",
                result["report"],
                file_name="agentforge_report.md",
                mime="text/markdown",
            )
            pdf = markdown_to_pdf(result["report"])
            if pdf:
                st.download_button(
                    "⬇️ Download PDF report",
                    pdf,
                    file_name="agentforge_report.pdf",
                    mime="application/pdf",
                )
            st.caption("Source markers [S1], [S2], etc. refer to the Sources section.")

elif page == "Research history":
    st.title("Research history")
    records = list_research()
    if not records:
        st.info("No saved research sessions yet.")
    for row in records:
        with st.expander(f"#{row['id']} · {row['query'][:100]} · {row['created_at']}"):
            item = get_research(row["id"])
            if item:
                st.markdown(item["report"])
                st.download_button(
                    "Download Markdown",
                    item["report"],
                    file_name=f"agentforge_{row['id']}.md",
                    key=f"download_{row['id']}",
                )

elif page == "Evaluation":
    st.title("Evaluation dashboard")
    st.write("Process-quality metrics across saved runs. These do not establish factual correctness.")
    records = list_research()
    rows = []
    for record in records:
        saved = get_research(record["id"])
        if saved:
            m = evaluate_run(saved["research"], saved["sources"])
            rows.append({"Run": record["id"], "Task": record["query"][:70], "Sources": m["source_count"], "Findings": m["finding_count"], "Citation coverage %": m["citation_coverage_pct"], "Invalid markers": m["invalid_marker_count"], "Extraction coverage %": m["extraction_coverage_pct"], "Domains": m["unique_domains"]})
    if rows:
        st.dataframe(rows, use_container_width=True, hide_index=True)
        import csv, io
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        st.download_button("Download evaluation CSV", output.getvalue(), file_name="agentforge_evaluation.csv", mime="text/csv")
    else:
        st.info("Complete a research run to populate evaluation metrics.")
    st.caption("For factual accuracy and source relevance, manually review a 30–50 task benchmark. LLM audit labels are not ground truth.")
elif page == "About":
    st.title("About AgentForge")
    st.markdown("""
AgentForge is a local-first research assistant. It requires no paid API credentials.

- LLM inference: choose local Ollama or hosted Gemini. Gemini can power the public Streamlit deployment; free-tier quotas and availability apply.
- Web search: DDGS public web search with Wikipedia and Crossref API fallbacks; no search API key required.
- Page extraction: Trafilatura and BeautifulSoup extract readable content from public pages.
- Persistence: SQLite stores research sessions locally.
- Reports: Markdown and PDF exports are supported.

Privacy: prompts and extracted webpage text are sent to the configured inference provider (Ollama locally or Google Gemini when selected). Search queries may be sent to DDGS-backed public search providers, Wikipedia, and Crossref. Do not submit confidential information.

Limitations: public search engines and free metadata APIs can throttle automated requests; scholarly metadata is not a substitute for reading full papers; some sites block extraction; Gemini free-tier quotas may limit usage, while local model quality and speed depend on hardware. Citations link to retrieved sources but are not proof that every claim is independently verified.
""")
