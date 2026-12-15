"""A polished Streamlit starting point for the batch review experience."""

from __future__ import annotations

import os

import requests
import streamlit as st


API_URL = os.getenv("QUALISCAN_API_URL", "http://127.0.0.1:8000").rstrip("/")


def backend_request(method: str, path: str, **kwargs):
    timeout = kwargs.pop("timeout", 30)
    try:
        response = requests.request(method, f"{API_URL}{path}", timeout=timeout, **kwargs)
    except requests.RequestException as error:
        raise RuntimeError(
            "The local QualiScan backend is unavailable. Start it with "
            "`uvicorn app.backend:app --host 127.0.0.1 --port 8000`."
        ) from error
    if not response.ok:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        raise RuntimeError(f"Backend error ({response.status_code}): {detail}")
    return response.json()


@st.cache_data(ttl=15)
def backend_health() -> dict:
    return backend_request("GET", "/api/health", timeout=4)


def render_findings(findings: list[dict]) -> None:
    if not findings:
        st.info("The AI did not identify preliminary observations in the supplied text.")
        return
    for finding in findings:
        verification = (
            "Evidence quote verified"
            if finding["evidence_verified"]
            else "Evidence quote not verified"
        )
        with st.expander(
            f"{finding['title']} · {finding['classification'].replace('_', ' ').title()}"
        ):
            st.write(finding["rationale"])
            st.caption(
                f"{finding['source_filename']} · {finding['location']} · {verification}"
            )
            st.markdown(f"> {finding['quote']}")


def submit_question(batch_id: str | None, question: str) -> None:
    if st.session_state.get("chat_batch_id") != batch_id:
        st.session_state.chat_messages = []
        st.session_state.chat_batch_id = batch_id
    st.session_state.chat_messages.append({"role": "user", "content": question})
    if not batch_id:
        answer = "No analyzed batch is available yet. Upload and analyze records first."
    else:
        try:
            result = backend_request(
                "POST",
                f"/api/batches/{batch_id}/chat",
                json={"question": question},
                timeout=260,
            )
            answer = result["answer"]
        except (RuntimeError, KeyError) as error:
            answer = f"Could not get an evidence-based answer: {error}"
    st.session_state.chat_messages.append({"role": "assistant", "content": answer})


st.set_page_config(
    page_title="QualiScan | Batch Review",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)


BRAND_CSS = """
<style>
:root {
  --ink: #12243a;
  --muted: #64758b;
  --blue: #125aa3;
  --teal: #0e9fa8;
  --mint: #e8f8f5;
  --line: #e3ebf2;
  --paper: #f5f8fc;
}
html, body, [class*="css"] { font-family: 'DM Sans', 'Segoe UI', sans-serif; }
.stApp { background: var(--paper); color: var(--ink); }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #102d4c 0%, #0c426b 58%, #087d89 100%);
  border-right: 0;
}
[data-testid="stSidebar"] * { color: #eef8ff; }
[data-testid="stSidebar"] [data-testid="stRadio"] label {
  padding: .36rem .45rem;
  border-radius: 10px;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
  background: rgba(255,255,255,.10);
}
.brand-lockup { display:flex; align-items:center; gap:12px; margin: 8px 0 34px; }
.brand-mark {
  width:44px; height:44px; display:grid; place-items:center; border-radius:15px;
  color:#fff; font-size:22px; background:linear-gradient(140deg,#21c4b8,#1681c2);
  box-shadow:0 10px 24px rgba(0,0,0,.2);
}
.brand-name { font:800 17px 'Manrope', 'Segoe UI',sans-serif; letter-spacing:-.4px; }
.brand-caption { color:#b8d5e8; font-size:11px; margin-top:1px; }
.side-note {
  border:1px solid rgba(255,255,255,.17); background:rgba(255,255,255,.08);
  border-radius:15px; padding:14px; color:#d5e9f5; font-size:12px; line-height:1.55;
}
.eyebrow {
  color:var(--teal); text-transform:uppercase; letter-spacing:1.7px;
  font-size:11px; font-weight:800; margin-bottom:8px;
}
.hero {
  position:relative; overflow:hidden; padding:40px 42px; border-radius:26px;
  color:white; background:linear-gradient(115deg,#103c69 0%,#12659a 58%,#12a4a6 120%);
  box-shadow:0 18px 45px rgba(25,79,119,.18); animation:rise-in .65s ease both;
}
.hero:after {
  content:""; position:absolute; width:350px; height:350px; border-radius:50%;
  right:-90px; top:-190px; border:1px solid rgba(255,255,255,.18);
  box-shadow:0 0 0 35px rgba(255,255,255,.035),0 0 0 75px rgba(255,255,255,.025);
}
.hero h1 {
  font:800 clamp(30px,4vw,47px)/1.12 'Manrope', 'Segoe UI',sans-serif;
  letter-spacing:-1.6px; margin:7px 0 12px; max-width:700px;
}
.hero p { color:#d8edf8; max-width:650px; line-height:1.7; margin:0; font-size:15px; }
.hero-tag {
  display:inline-flex; align-items:center; gap:8px; padding:7px 11px;
  border-radius:30px; background:rgba(255,255,255,.12); color:#e4fffa;
  font-size:11px; font-weight:700; letter-spacing:.5px;
}
.section-title { font:750 21px 'Manrope', 'Segoe UI',sans-serif; letter-spacing:-.5px; }
.section-subtitle { color:var(--muted); font-size:13px; margin-top:-8px; }
.metric {
  background:white; border:1px solid var(--line); border-radius:18px;
  padding:18px 19px; min-height:114px; box-shadow:0 8px 25px rgba(31,68,101,.035);
  transition:transform .22s ease, box-shadow .22s ease;
}
.metric:hover { transform:translateY(-4px); box-shadow:0 14px 28px rgba(31,68,101,.1); }
.metric-label { color:var(--muted); font-size:12px; font-weight:600; }
.metric-value { font:800 28px 'Manrope', 'Segoe UI',sans-serif; color:var(--ink); margin-top:10px; }
.metric-icon { float:right; font-size:20px; }
.action-card {
  padding:21px; border:1px solid var(--line); background:white; border-radius:19px;
  min-height:142px; transition:transform .22s ease, border-color .22s ease, box-shadow .22s ease;
}
.action-card:hover { transform:translateY(-4px); border-color:#a9d8df; box-shadow:0 12px 28px rgba(31,68,101,.08); }
.action-icon {
  width:40px; height:40px; display:grid; place-items:center; border-radius:13px;
  background:#e9f7f8; font-size:20px; margin-bottom:12px;
}
.action-title { font:750 15px 'Manrope', 'Segoe UI',sans-serif; }
.action-copy { color:var(--muted); font-size:12px; line-height:1.55; margin-top:5px; }
.soft-panel {
  border:1px solid var(--line); border-radius:20px; padding:22px; background:white;
  box-shadow:0 8px 25px rgba(31,68,101,.035);
}
.chat-panel {
  background:linear-gradient(145deg,#fff 0%,#f3fbfc 100%);
  border:1px solid #dcecef; border-radius:20px; padding:21px;
}
.chat-label { color:var(--teal); text-transform:uppercase; font-weight:800; font-size:10px; letter-spacing:1.4px; }
.chat-title { font:750 18px 'Manrope', 'Segoe UI',sans-serif; margin:6px 0 4px; }
.chat-hint { color:var(--muted); font-size:12px; line-height:1.55; }
.notice {
  border-left:3px solid #16a5a3; border-radius:0 10px 10px 0;
  background:#eaf8f6; padding:11px 13px; font-size:12px; color:#345467;
}
.empty-state {
  text-align:center; border:1px dashed #cbd9e5; border-radius:18px;
  background:rgba(255,255,255,.68); padding:29px 20px; color:var(--muted);
}
.empty-icon { font-size:29px; margin-bottom:6px; }
.stButton > button {
  border:0; border-radius:12px; min-height:43px; padding:.55rem 1.05rem;
  background:linear-gradient(100deg,#145fa5,#0b999f); color:white;
  font-weight:700; box-shadow:0 7px 17px rgba(16,111,153,.18);
  transition:transform .18s ease, filter .18s ease, box-shadow .18s ease;
}
.stButton > button:hover {
  transform:translateY(-2px); filter:brightness(1.07);
  box-shadow:0 11px 22px rgba(16,111,153,.26); color:white;
}
.stButton > button:active { transform:translateY(0) scale(.98); }
.stButton > button[kind="secondary"] {
  background:white; color:#175c8d; border:1px solid #d4e4ed; box-shadow:none;
}
.stChatInput textarea, [data-testid="stFileUploader"] section {
  border-radius:14px !important;
}
.stChatMessage { border-radius:15px; }
.footer-note { color:#8291a2; font-size:11px; text-align:center; padding:20px 0 8px; }
@keyframes rise-in { from {opacity:0; transform:translateY(10px)} to {opacity:1; transform:translateY(0)} }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration:.01ms !important; transition-duration:.01ms !important; }
}
</style>
"""

st.markdown(BRAND_CSS, unsafe_allow_html=True)

if "page" not in st.session_state:
    st.session_state.page = "Home"
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []
if "current_batch_id" not in st.session_state:
    st.session_state.current_batch_id = None


def navigate(page: str) -> None:
    st.session_state.page = page


with st.sidebar:
    st.markdown(
        """
        <div class="brand-lockup">
          <div class="brand-mark">Q</div>
          <div><div class="brand-name">QualiScan</div>
          <div class="brand-caption">BATCH REVIEW WORKSPACE</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    selected_page = st.radio(
        "Workspace",
        ["Home", "Upload & Analyze", "Batch Dashboard", "Ask about findings"],
        index=["Home", "Upload & Analyze", "Batch Dashboard", "Ask about findings"].index(
            st.session_state.page
        ),
        label_visibility="collapsed",
    )
    st.session_state.page = selected_page
    st.markdown("---")
    st.markdown(
        """
        <div class="side-note"><b>Human-led decisions</b><br>
        QualiScan organizes evidence and checklist findings. A qualified QA reviewer
        makes every batch decision.</div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Local review workspace · QA has final authority")
    try:
        health = backend_health()
        if health["ai_status"] == "ready":
            st.caption(f"Local AI ready · {health['model']}")
        else:
            st.warning(health["ai_detail"])
    except (RuntimeError, KeyError) as error:
        st.warning(f"Backend health unavailable: {error}")


page = st.session_state.page

if page == "Home":
    st.markdown('<div class="eyebrow">BATCH QUALITY, MADE CLEAR</div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="hero">
          <span class="hero-tag">✦ &nbsp; BMR + ANALYTICAL REVIEW</span>
          <h1>Review with clarity.<br>Release with confidence.</h1>
          <p>Bring manufacturing and analytical records into one thoughtful review
          workspace. Track evidence, surface checklist items, and keep QA in control
          at every step.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write("")
    left, right = st.columns([1.15, 0.85], gap="large")
    with left:
        st.markdown('<div class="section-title">Your review workspace</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="section-subtitle">A simple path from incoming records to an informed QA decision.</div>',
            unsafe_allow_html=True,
        )
        st.write("")
        a, b = st.columns(2, gap="medium")
        with a:
            st.markdown(
                '<div class="action-card"><div class="action-icon">📥</div>'
                '<div class="action-title">Upload & Analyze</div>'
                '<div class="action-copy">Add batch records and prepare them for a structured review.</div></div>',
                unsafe_allow_html=True,
            )
            if st.button("Start a review  →", key="start_review", use_container_width=True):
                navigate("Upload & Analyze")
                st.rerun()
        with b:
            st.markdown(
                '<div class="action-card"><div class="action-icon">📊</div>'
                '<div class="action-title">Batch Dashboard</div>'
                '<div class="action-copy">See review status and findings in one clear overview.</div></div>',
                unsafe_allow_html=True,
            )
            if st.button("Open dashboard  →", key="open_dashboard", use_container_width=True):
                navigate("Batch Dashboard")
                st.rerun()
        st.write("")
        st.markdown(
            """
            <div class="notice"><b>How it works</b> &nbsp; Upload records → check the
            BMR and TDS checklist → review evidence → QA records the final decision.
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        st.markdown(
            """
            <div class="chat-panel">
              <div class="chat-label">YOUR REVIEW COMPANION</div>
              <div class="chat-title">Ask about findings</div>
              <div class="chat-hint">Get help navigating recorded findings. Answers are
              grounded in batch evidence, not guesses.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        question = st.chat_input("Ask about a batch finding…", key="home_chat")
        if question:
            batch_id = st.session_state.current_batch_id
            if not batch_id:
                try:
                    batches = backend_request("GET", "/api/batches")
                    analyzed = [batch for batch in batches if batch["status"] == "analyzed"]
                    if analyzed:
                        batch_id = analyzed[0]["id"]
                except (RuntimeError, KeyError) as error:
                    st.session_state.chat_messages.extend(
                        [
                            {"role": "user", "content": question},
                            {"role": "assistant", "content": f"Backend unavailable: {error}"},
                        ]
                    )
                else:
                    submit_question(batch_id, question)
            else:
                submit_question(batch_id, question)
        if st.session_state.chat_messages:
            for message in st.session_state.chat_messages[-4:]:
                with st.chat_message(message["role"]):
                    st.write(message["content"])
        else:
            st.caption("Try: “Where can I find the BMR checklist?”")
        if st.button("Open findings chat  →", key="open_chat", type="secondary"):
            navigate("Ask about findings")
            st.rerun()
    st.markdown('<div class="footer-note">Built for careful review. Designed for people.</div>', unsafe_allow_html=True)

elif page == "Upload & Analyze":
    st.markdown('<div class="eyebrow">STEP 01 · INTAKE</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Start a batch review</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-subtitle">Add BMR, TDS, chromatograms, certificates, and related supporting records.</div>',
        unsafe_allow_html=True,
    )
    st.write("")
    st.markdown('<div class="soft-panel">', unsafe_allow_html=True)
    files = st.file_uploader(
        "Drop files here or browse",
        type=["pdf", "png", "jpg", "jpeg", "tif", "tiff", "docx", "xlsx"],
        accept_multiple_files=True,
        help="Select up to 100 files. Use dummy data during development.",
    )
    st.markdown("</div>", unsafe_allow_html=True)
    if files and len(files) > 100:
        st.error("Please select no more than 100 files.")
    elif files:
        st.info(f"{len(files)} file(s) selected. Files are stored and processed locally.")
    if st.button(
        "Upload & analyze records  →",
        disabled=not files or len(files) > 100,
        key="analyze_records",
    ):
        try:
            with st.spinner("Saving records and running local AI review…"):
                batch = backend_request(
                    "POST",
                    "/api/batches",
                    files=[
                        ("files", (uploaded.name, uploaded.getvalue(), "application/octet-stream"))
                        for uploaded in files
                    ],
                    timeout=180,
                )
                batch_id = batch["id"]
                st.session_state.current_batch_id = batch_id
                st.session_state.current_batch_status = "uploaded"
                if any(document["exact_duplicate"] for document in batch["documents"]):
                    st.warning(
                        "One or more exact duplicate files were detected. They were retained "
                        "and not automatically removed."
                    )
                analysis = backend_request(
                    "POST", f"/api/batches/{batch_id}/analyze", timeout=260
                )
                st.session_state.current_batch_status = "analyzed"
            st.success(f"Analysis complete for batch {batch_id[:8]}. AI output is preliminary.")
            render_findings(analysis["findings"])
        except (RuntimeError, KeyError) as error:
            st.error(str(error))
            st.caption(
                "The uploaded batch is retained locally. Retry its analysis below after fixing "
                "the backend or Ollama issue."
            )
    if st.session_state.get("current_batch_status") == "uploaded":
        batch_id = st.session_state.current_batch_id
        if st.button(f"Retry analysis for batch {batch_id[:8]}", key="retry_batch_analysis"):
            try:
                with st.spinner("Retrying local AI review…"):
                    analysis = backend_request(
                        "POST", f"/api/batches/{batch_id}/analyze", timeout=260
                    )
                st.session_state.current_batch_status = "analyzed"
                st.success("Analysis complete. AI output is preliminary.")
                render_findings(analysis["findings"])
            except (RuntimeError, KeyError) as error:
                st.error(str(error))
    st.markdown(
        '<div class="notice">Records are intended to remain on the company server. '
        'Use dummy records only until local intake, storage, and audit logging are configured.</div>',
        unsafe_allow_html=True,
    )

elif page == "Batch Dashboard":
    st.markdown('<div class="eyebrow">REVIEW OVERVIEW</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Batch dashboard</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-subtitle">A clear view of review activity, with no decisions hidden in the process.</div>',
        unsafe_allow_html=True,
    )
    st.write("")
    backend_available = True
    try:
        batches = backend_request("GET", "/api/batches")
    except RuntimeError as error:
        batches = []
        backend_available = False
        st.error(str(error))
    columns = st.columns(4, gap="medium")
    for column, icon, label, value in zip(
        columns,
        ["🧾", "🟢", "🟠", "🔴"],
        ["Batches", "Analyzed", "Preliminary findings", "Uploaded"],
        [
            str(len(batches)) if backend_available else "—",
            str(sum(batch["status"] == "analyzed" for batch in batches)) if backend_available else "—",
            str(sum(batch["finding_count"] for batch in batches)) if backend_available else "—",
            str(sum(batch["status"] == "uploaded" for batch in batches)) if backend_available else "—",
        ],
    ):
        with column:
            st.markdown(
                f'<div class="metric"><span class="metric-icon">{icon}</span>'
                f'<div class="metric-label">{label}</div><div class="metric-value">{value}</div></div>',
                unsafe_allow_html=True,
            )
    st.write("")
    if batches:
        st.dataframe(
            [
                {
                    "Batch": batch["id"][:8],
                    "Created": batch["created_at"],
                    "Status": batch["status"],
                    "Documents": batch["document_count"],
                    "Preliminary findings": batch["finding_count"],
                }
                for batch in batches
            ],
            use_container_width=True,
            hide_index=True,
        )
        selected = st.selectbox(
            "View findings for batch",
            batches,
            format_func=lambda batch: (
                f"{batch['id'][:8]} · {batch['status']} · "
                f"{batch['finding_count']} findings"
            ),
        )
        if selected["status"] == "uploaded" and st.button(
            "Analyze uploaded batch", key="analyze_existing_batch"
        ):
            try:
                with st.spinner("Running local AI review…"):
                    analysis = backend_request(
                        "POST", f"/api/batches/{selected['id']}/analyze", timeout=260
                    )
                st.session_state.current_batch_id = selected["id"]
                st.session_state.current_batch_status = "analyzed"
                render_findings(analysis["findings"])
            except (RuntimeError, KeyError) as error:
                st.error(str(error))
        if selected["status"] == "analyzed" and st.button("Load findings", key="load_findings"):
            details = backend_request("GET", f"/api/batches/{selected['id']}")
            st.session_state.current_batch_id = selected["id"]
            st.session_state.current_batch_status = "analyzed"
            render_findings(details["findings"])
    elif backend_available and not any(batch["status"] == "uploaded" for batch in batches):
        st.markdown(
            '<div class="empty-state"><div class="empty-icon">🗂️</div>'
            '<b>No batch reviews yet</b><br>Upload records to start a local review.</div>',
            unsafe_allow_html=True,
        )
    st.write("")
    if st.button("Upload records  →", key="dashboard_upload"):
        navigate("Upload & Analyze")
        st.rerun()

elif page == "Ask about findings":
    st.markdown('<div class="eyebrow">EVIDENCE-BASED ASSISTANCE</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Ask about findings</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-subtitle">Answers should cite stored record evidence. This panel never makes a release decision.</div>',
        unsafe_allow_html=True,
    )
    st.write("")
    st.markdown(
        '<div class="notice">The findings assistant is read-only. It can only answer from '
        'analyzed records and must say when evidence is not found.</div>',
        unsafe_allow_html=True,
    )
    batches = []
    try:
        batches = backend_request("GET", "/api/batches")
    except RuntimeError as error:
        st.error(str(error))
    analyzed_batches = [batch for batch in batches if batch["status"] == "analyzed"]
    batch_id = st.session_state.current_batch_id
    if analyzed_batches:
        selected_batch = st.selectbox(
            "Batch records",
            analyzed_batches,
            index=next(
                (index for index, batch in enumerate(analyzed_batches) if batch["id"] == batch_id),
                0,
            ),
            format_func=lambda batch: f"{batch['id'][:8]} · {batch['created_at']}",
        )
        batch_id = selected_batch["id"]
        st.session_state.current_batch_id = batch_id
    else:
        st.info("Analyze a batch before asking evidence-based questions.")
    if st.session_state.get("chat_batch_id") != batch_id:
        st.session_state.chat_messages = []
        st.session_state.chat_batch_id = batch_id
    for message in st.session_state.chat_messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])
    question = st.chat_input("Ask about a batch finding or evidence…", key="findings_chat")
    if question:
        submit_question(batch_id, question)
        st.rerun()
    if not st.session_state.chat_messages:
        st.markdown(
            '<div class="empty-state"><div class="empty-icon">💬</div><b>Ready when findings are available</b><br>'
            'Once a batch has been analyzed, ask about checklist items, evidence, and page references.</div>',
            unsafe_allow_html=True,
        )

st.caption("QualiScan · Review assistance only · Final disposition belongs to QA")
