import os
import streamlit as st
from dotenv import load_dotenv

from agents.planner import create_research_plan
from agents.researcher import synthesize_research
from database import init_db, save_research, list_research, get_research
from report.generator import build_markdown_report, markdown_to_pdf
from tools.search import search_web
from tools.extractor import enrich_results

load_dotenv()
try:
    for key in ["OPENAI_API_KEY", "TAVILY_API_KEY", "OPENAI_MODEL"]:
        if key in st.secrets:
            os.environ[key] = str(st.secrets[key])
except Exception:
    pass

st.set_page_config(page_title="AgentForge | Research Assistant", page_icon="🔎", layout="wide")
init_db()

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; max-width: 1400px;}
.hero {padding: 1.3rem 1.5rem; border-radius: 16px; background: linear-gradient(120deg,#172554,#4338ca); color:white; margin-bottom:1rem;}
.hero h1 {margin:0; font-size:2.1rem;}
.hero p {margin:.4rem 0 0 0; opacity:.9;}
.small-muted {color:#64748b;font-size:.88rem;}
.source-card {border:1px solid #e2e8f0;border-radius:10px;padding:12px;margin:8px 0;}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.title("🔎 AgentForge")
    st.caption("Autonomous AI Research Agent — prototype")
    page = st.radio("Workspace", ["New research", "Research history", "About"])
    st.divider()
    st.caption("Configuration")
    has_openai = bool(os.getenv("OPENAI_API_KEY"))
    has_tavily = bool(os.getenv("TAVILY_API_KEY"))
    st.write(("🟢" if has_openai else "🔴") + " OpenAI API")
    st.write(("🟢" if has_tavily else "🔴") + " Tavily Search API")
    st.caption("Add keys to `.env` and restart the app.")

if page == "New research":
    st.markdown('<div class="hero"><h1>AgentForge</h1><p>Plan, investigate, evaluate and synthesize research with source-linked evidence.</p></div>', unsafe_allow_html=True)
    st.subheader("Start a research task")
    query = st.text_area("Research question", placeholder="Example: Compare recent advances in solid-state batteries, their technical limitations, leading companies and commercialization outlook.", height=115)
    c1, c2, c3 = st.columns([1,1,1])
    with c1:
        max_results = st.slider("Search results per query", 3, 8, 5)
    with c2:
        depth = st.selectbox("Research depth", ["Quick", "Standard", "Deep"], index=1)
    with c3:
        include_page_text = st.checkbox("Extract webpage text", value=True)
    run = st.button("🚀 Start research", type="primary", use_container_width=True, disabled=not query.strip())

    if run:
        if not has_openai or not has_tavily:
            st.error("Configure OPENAI_API_KEY and TAVILY_API_KEY in your .env file before starting.")
        else:
            try:
                with st.status("Planning research...", expanded=True) as status:
                    plan = create_research_plan(query, depth)
                    st.write("Research plan created.")
                    st.markdown("\n".join([f"- {q}" for q in plan["questions"]]))
                    all_results = []
                    seen = set()
                    for i, question in enumerate(plan["questions"], start=1):
                        st.write(f"Searching ({i}/{len(plan['questions'])}): {question}")
                        results = search_web(question, max_results=max_results)
                        for result in results:
                            url = result.get("url")
                            if url and url not in seen:
                                seen.add(url)
                                all_results.append(result)
                    if include_page_text:
                        st.write(f"Extracting content from {min(len(all_results), 12)} sources...")
                        all_results = enrich_results(all_results[:12])
                    else:
                        all_results = all_results[:20]
                    st.write(f"Collected {len(all_results)} unique sources.")
                    status.update(label="Analyzing evidence and drafting report...", state="running")
                    research = synthesize_research(query, plan, all_results)
                    report_md = build_markdown_report(query, plan, research, all_results)
                    research_id = save_research(query, plan, research, all_results, report_md)
                    status.update(label="Research completed", state="complete", expanded=False)

                st.session_state["latest"] = {
                    "id": research_id, "query": query, "plan": plan,
                    "research": research, "sources": all_results, "report": report_md
                }
            except Exception as exc:
                st.exception(exc)

    result = st.session_state.get("latest")
    if result:
        st.divider()
        st.subheader("Research results")
        a, b, c = st.columns(3)
        a.metric("Sources collected", len(result["sources"]))
        b.metric("Research questions", len(result["plan"].get("questions", [])))
        c.metric("Research session", f"#{result['id']}")
        tabs = st.tabs(["Executive summary", "Research plan", "Sources", "Full report"])
        with tabs[0]:
            st.markdown(result["research"].get("executive_summary", "No summary returned."))
            st.markdown("#### Key findings")
            for finding in result["research"].get("key_findings", []):
                st.markdown(f"- {finding}")
            st.markdown("#### Limitations and uncertainties")
            for item in result["research"].get("limitations", []):
                st.markdown(f"- {item}")
        with tabs[1]:
            st.markdown("#### Research questions")
            for item in result["plan"].get("questions", []):
                st.markdown(f"- {item}")
            st.markdown("#### Suggested approach")
            st.write(result["plan"].get("approach", ""))
        with tabs[2]:
            for idx, source in enumerate(result["sources"], 1):
                with st.expander(f"[S{idx}] {source.get('title') or source.get('url')}"):
                    st.write(source.get("content") or source.get("snippet") or "No extracted text.")
                    st.link_button("Open source", source.get("url", "#"))
        with tabs[3]:
            st.markdown(result["report"])
            st.download_button("⬇️ Download Markdown report", result["report"], file_name="agentforge_report.md", mime="text/markdown")
            pdf_bytes = markdown_to_pdf(result["report"])
            if pdf_bytes:
                st.download_button("⬇️ Download PDF report", pdf_bytes, file_name="agentforge_report.pdf", mime="application/pdf")
            st.caption("Citation markers [S1], [S2], etc. map to the source list in this report.")

elif page == "Research history":
    st.title("Research history")
    records = list_research()
    if not records:
        st.info("No saved research sessions yet.")
    else:
        for row in records:
            with st.expander(f"#{row['id']} · {row['query'][:100]} · {row['created_at']}"):
                item = get_research(row["id"])
                st.markdown(item["report"])
                st.download_button("Download Markdown", item["report"], file_name=f"agentforge_{row['id']}.md", key=f"dl_{row['id']}")
elif page == "About":
    st.title("About AgentForge")
    st.markdown("""
**AgentForge** is a prototype autonomous research assistant. It demonstrates a research workflow:

1. A planner decomposes a broad question into focused research questions.
2. A web-search tool gathers candidate sources.
3. A synthesis agent organizes evidence and drafts findings.
4. Source identifiers connect citations in the report to retrieved URLs.
5. SQLite stores research sessions for later review.

**Prototype limitations:** this version uses a single synthesis call rather than independent autonomous LLM agents; source relevance and citation support still require human review. A citation marker confirms a source was retrieved, not that every associated claim has been independently proven.
""")
