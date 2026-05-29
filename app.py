"""
app.py - AI Resume Analyzer v3
Upgrades: fake-file rejection gate, profile quality banners, dynamic salary display,
domain confidence widget, Gemini salary note, professional UI messages
"""

import streamlit as st
import plotly.graph_objects as go
import time
import json

st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Premium Dark CSS ─────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

html, body, [class*="css"] { font-family: 'Space Grotesk', sans-serif; }
.stApp { background: #070D1A; color: #E2E8F0; }

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0D1B2A 0%, #0A1628 100%);
    border-right: 1px solid #1E3A5F;
}

.main-header {
    background: linear-gradient(135deg, #0D1B2A 0%, #0F2744 50%, #0D1B2A 100%);
    border: 1px solid #1E3A5F; border-radius: 16px;
    padding: 2.5rem; margin-bottom: 2rem; position: relative; overflow: hidden;
}
.main-header::before {
    content: ''; position: absolute; top:-50%; left:-50%;
    width:200%; height:200%;
    background: radial-gradient(ellipse at center, rgba(56,189,248,0.05) 0%, transparent 70%);
    pointer-events: none;
}
.main-header h1 {
    font-size: 2.8rem; font-weight: 700;
    background: linear-gradient(135deg, #38BDF8 0%, #818CF8 50%, #A78BFA 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;
    margin: 0; line-height: 1.2;
}
.main-header p { color: #94A3B8; font-size: 1.05rem; margin: 0.8rem 0 0 0; }

.metric-card {
    background: linear-gradient(135deg, #0D1B2A 0%, #111827 100%);
    border: 1px solid #1E3A5F; border-radius: 12px; padding: 1.5rem;
    text-align: center; transition: transform 0.2s, border-color 0.2s;
}
.metric-card:hover { transform: translateY(-2px); border-color: #38BDF8; }
.metric-value {
    font-size: 2.5rem; font-weight: 700; font-family: 'JetBrains Mono', monospace;
    background: linear-gradient(135deg, #38BDF8, #818CF8);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;
}
.metric-label { color: #64748B; font-size: 0.82rem; text-transform: uppercase; letter-spacing: 0.1em; margin-top: 0.4rem; }

.section-header {
    display: flex; align-items: center; gap: 0.75rem;
    margin: 2rem 0 1rem 0; padding-bottom: 0.75rem; border-bottom: 1px solid #1E3A5F;
}
.section-header h2 { font-size: 1.3rem; font-weight: 600; color: #E2E8F0; margin: 0; }

.info-card {
    background: #0D1B2A; border: 1px solid #1E3A5F; border-radius: 12px;
    padding: 1.25rem; margin: 0.5rem 0;
}
.info-card.strength  { border-left: 3px solid #10B981; }
.info-card.weakness  { border-left: 3px solid #EF4444; }
.info-card.tip       { border-left: 3px solid #818CF8; }
.info-card.reco      { border-left: 3px solid #F59E0B; }
.info-card.domain    { border-left: 3px solid #38BDF8; }

.skill-tag {
    display: inline-block; background: rgba(56,189,248,0.1);
    border: 1px solid rgba(56,189,248,0.3); color: #38BDF8;
    border-radius: 20px; padding: 0.25rem 0.75rem;
    font-size: 0.8rem; margin: 0.25rem; font-weight: 500;
}
.missing-skill-tag {
    background: rgba(239,68,68,0.1); border: 1px solid rgba(239,68,68,0.3); color: #FCA5A5;
}

.salary-card {
    background: linear-gradient(135deg, #064E3B 0%, #065F46 100%);
    border: 1px solid #10B981; border-radius: 16px; padding: 2rem; text-align: center;
}
.salary-range-inr { font-family: 'JetBrains Mono', monospace; font-size: 2.2rem; font-weight: 700; color: #6EE7B7; margin: 0.5rem 0; }
.salary-range-usd { font-family: 'JetBrains Mono', monospace; font-size: 1.1rem; font-weight: 500; color: #A7F3D0; }

.confidence-badge {
    display: inline-flex; align-items: center; gap: 0.5rem;
    padding: 0.4rem 1rem; border-radius: 20px; font-size: 0.85rem; font-weight: 600;
}

.roadmap-phase {
    background: #0D1B2A; border: 1px solid #1E3A5F; border-radius: 12px;
    padding: 1.5rem; margin: 1rem 0;
}

.role-match-item {
    display: flex; align-items: center; justify-content: space-between;
    padding: 0.7rem 1rem; background: #0D1B2A; border: 1px solid #1E3A5F;
    border-radius: 8px; margin: 0.35rem 0;
}

.validation-error {
    background: linear-gradient(135deg, #2D0A0A, #3D0F0F);
    border: 1px solid #EF4444; border-radius: 12px; padding: 2.5rem;
    text-align: center; margin: 2rem 0;
}

.weak-profile-banner {
    background: linear-gradient(135deg, #2D1500, #3D1F00);
    border: 1px solid #F97316; border-radius: 12px; padding: 1.25rem;
    margin-bottom: 1.5rem;
}
.strong-profile-banner {
    background: linear-gradient(135deg, #022c22, #064E3B);
    border: 1px solid #10B981; border-radius: 12px; padding: 1.25rem;
    margin-bottom: 1.5rem;
}

.profile-quality-badge {
    display: inline-block; padding: 0.4rem 1.2rem; border-radius: 20px;
    font-size: 0.85rem; font-weight: 700; letter-spacing: 0.05em; margin-left: 0.75rem;
}
.quality-strong  { background: rgba(16,185,129,0.2); color: #10B981; border: 1px solid #10B981; }
.quality-average { background: rgba(245,158,11,0.2); color: #F59E0B; border: 1px solid #F59E0B; }
.quality-weak    { background: rgba(239,68,68,0.2);  color: #EF4444; border: 1px solid #EF4444; }

.domain-bar-outer {
    background: #111827; border-radius: 6px; height: 8px; margin: 0.3rem 0; overflow: hidden;
}
.domain-bar-inner {
    height: 100%; border-radius: 6px;
    background: linear-gradient(90deg, #38BDF8, #818CF8);
}

.stButton > button {
    background: linear-gradient(135deg, #1E40AF, #3B82F6); color: white;
    border: none; border-radius: 10px; padding: 0.75rem 2rem;
    font-weight: 600; font-size: 1rem; font-family: 'Space Grotesk', sans-serif;
    transition: all 0.3s;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #2563EB, #60A5FA);
    transform: translateY(-1px); box-shadow: 0 4px 20px rgba(56,189,248,0.3);
}
.stTextInput input, .stTextArea textarea {
    background: #0D1B2A !important; border: 1px solid #1E3A5F !important;
    color: #E2E8F0 !important; border-radius: 8px;
}
[data-baseweb="tab-list"] { background: #0D1B2A; border-radius: 10px; border: 1px solid #1E3A5F; }
[data-baseweb="tab"] { color: #64748B !important; font-weight: 500; }
[aria-selected="true"][data-baseweb="tab"] { background: #1E3A5F !important; color: #38BDF8 !important; border-radius: 8px; }
[data-testid="stFileUploader"] { background: rgba(13,27,42,0.8); border: 2px dashed #1E3A5F; border-radius: 12px; }
[data-testid="stFileUploader"]:hover { border-color: #38BDF8; }
.loading-text {
    font-family: 'JetBrains Mono', monospace; color: #38BDF8; font-size: 1rem;
    animation: pulse 1.5s ease-in-out infinite;
}
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }
hr { border-color: #1E3A5F !important; }
</style>
""", unsafe_allow_html=True)

# ─── Imports ──────────────────────────────────────────────────────────────────
from utils import (
    extract_text, clean_text, validate_resume,
    get_validation_message, compute_authenticity_score
)
from ai_engine import AIResumeEngine
from pdf_generator import generate_pdf_report

# ─── Session State ────────────────────────────────────────────────────────────
def init_session():
    defaults = {
        'analysis': None, 'resume_text': None, 'api_key': '',
        'analyzing': False, 'engine': None, 'validation_result': None,
        '_last_key': '',
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_session()

# ─── Chart helpers ────────────────────────────────────────────────────────────
BG = 'rgba(0,0,0,0)'
GRID = '#1E3A5F'
TEXT = '#94A3B8'
ACC = '#38BDF8'


def ats_gauge(score: float) -> go.Figure:
    color = "#10B981" if score >= 75 else "#F59E0B" if score >= 60 else "#EF4444"
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=score,
        delta={"reference": 70, "valueformat": ".1f"},
        number={"suffix": "/100", "font": {"size": 36, "color": color, "family": "JetBrains Mono"}},
        gauge={
            "axis": {"range": [0, 100], "tickfont": {"color": TEXT}, "tickcolor": GRID},
            "bar": {"color": color, "thickness": 0.28},
            "bgcolor": "#0D1B2A", "bordercolor": "#1E3A5F", "borderwidth": 2,
            "steps": [
                {"range": [0, 60], "color": "rgba(239,68,68,0.12)"},
                {"range": [60, 75], "color": "rgba(245,158,11,0.12)"},
                {"range": [75, 100], "color": "rgba(16,185,129,0.12)"},
            ],
            "threshold": {"line": {"color": ACC, "width": 3}, "thickness": 0.75, "value": 70},
        },
        title={"text": "ATS Score", "font": {"color": TEXT, "size": 13}},
    ))
    fig.update_layout(paper_bgcolor=BG, plot_bgcolor=BG,
                      margin=dict(t=30, b=10, l=10, r=10), height=280,
                      font={"family": "Space Grotesk"})
    return fig


def role_match_bar(role_matches: dict, top_n: int = 12) -> go.Figure:
    items = list(role_matches.items())[:top_n]
    roles  = [r for r, _ in reversed(items)]
    scores = [s for _, s in reversed(items)]
    colors = ['#10B981' if s >= 70 else '#F59E0B' if s >= 45 else '#EF4444' for s in scores]
    fig = go.Figure(go.Bar(
        x=scores, y=roles, orientation='h',
        marker=dict(color=colors, opacity=0.88,
                    line=dict(color='rgba(255,255,255,0.08)', width=1)),
        text=[f'{s}%' for s in scores], textposition='outside',
        textfont=dict(color=TEXT, size=11, family='JetBrains Mono'),
    ))
    fig.update_layout(
        paper_bgcolor=BG, plot_bgcolor=BG,
        xaxis=dict(range=[0, 115], gridcolor=GRID, color=TEXT, ticksuffix='%', zeroline=False),
        yaxis=dict(color=TEXT, tickfont=dict(size=11)),
        margin=dict(t=20, b=20, l=10, r=70),
        height=max(340, top_n * 40), font=dict(family='Space Grotesk'),
        bargap=0.28, showlegend=False,
    )
    return fig


def radar_chart(categories: list, values: list) -> go.Figure:
    fig = go.Figure(go.Scatterpolar(
        r=values + [values[0]], theta=categories + [categories[0]],
        fill='toself', fillcolor='rgba(56,189,248,0.08)',
        line=dict(color=ACC, width=2), marker=dict(color=ACC, size=7),
    ))
    fig.update_layout(
        polar=dict(
            bgcolor='rgba(13,27,42,0.8)',
            radialaxis=dict(visible=True, range=[0, 100], gridcolor=GRID,
                            color=TEXT, tickfont=dict(size=9)),
            angularaxis=dict(gridcolor=GRID, color=TEXT, tickfont=dict(size=10)),
        ),
        paper_bgcolor=BG, showlegend=False,
        margin=dict(t=30, b=30, l=30, r=30), height=370,
        font=dict(family='Space Grotesk', color=TEXT),
    )
    return fig


def ats_breakdown_bar(breakdown: dict) -> go.Figure:
    cats = list(breakdown.keys())
    vals = list(breakdown.values())
    fig = go.Figure(go.Bar(
        x=cats, y=vals,
        marker=dict(color=vals, colorscale=[[0,'#EF4444'],[0.5,'#F59E0B'],[1,'#10B981']],
                    cmin=0, cmax=100, showscale=False, opacity=0.88),
        text=[f'{v:.0f}%' for v in vals], textposition='outside',
        textfont=dict(color=TEXT, size=11),
    ))
    fig.update_layout(
        paper_bgcolor=BG, plot_bgcolor=BG,
        xaxis=dict(color=TEXT, gridcolor=GRID, tickfont=dict(size=10)),
        yaxis=dict(range=[0, 120], gridcolor=GRID, color=TEXT, ticksuffix='%'),
        margin=dict(t=20, b=20, l=10, r=10), height=300,
        font=dict(family='Space Grotesk'), bargap=0.3,
    )
    return fig


def domain_confidence_chart(domain_scores: dict) -> None:
    """Render domain confidence bars with inline HTML."""
    top5 = list(domain_scores.items())[:5]
    if not top5:
        return
    max_score = max(s for _, s in top5) or 1
    for domain, score in top5:
        pct = round(score / max_score * 100)
        color = '#38BDF8' if pct >= 70 else '#818CF8' if pct >= 40 else '#64748B'
        st.markdown(f"""
        <div style="margin:0.4rem 0;">
            <div style="display:flex;justify-content:space-between;margin-bottom:0.2rem;">
                <span style="color:#CBD5E1;font-size:0.85rem;">{domain}</span>
                <span style="color:{color};font-family:'JetBrains Mono',monospace;font-size:0.8rem;">{score:.1f}%</span>
            </div>
            <div class="domain-bar-outer">
                <div class="domain-bar-inner" style="width:{pct}%;background:{color};"></div>
            </div>
        </div>
        """, unsafe_allow_html=True)


# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center;padding:1rem 0 0.5rem 0;">
        <div style="font-size:3rem;">🚀</div>
        <h2 style="color:#38BDF8;margin:0.5rem 0;font-size:1.3rem;">AI Resume Analyzer</h2>
        <p style="color:#64748B;font-size:0.78rem;margin:0;">Gemini 2.0 Flash · Advanced NLP</p>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("---")

    st.markdown("### 🔑 API Configuration")
    api_key = st.text_input("Gemini API Key", type="password",
                             value=st.session_state.api_key,
                             placeholder="Enter your Gemini API key...")
    if api_key:
        st.session_state.api_key = api_key
        if st.session_state.engine is None or st.session_state._last_key != api_key:
            try:
                st.session_state.engine = AIResumeEngine(api_key)
                st.session_state._last_key = api_key
                st.success("✅ API configured successfully.")
            except Exception as e:
                st.error(f"❌ API configuration failed: {e}")
    st.markdown("---")

    st.markdown("### 📂 Upload Resume")
    uploaded_file = st.file_uploader(
        "Resume file", type=["pdf", "docx", "txt"],
        help="Text-based PDF, DOCX, or TXT only. Scanned image PDFs are not supported.",
        label_visibility="collapsed"
    )
    if uploaded_file:
        st.markdown(f"""
        <div class="info-card">
            <div style="color:#38BDF8;font-weight:600;">📄 {uploaded_file.name}</div>
            <div style="color:#64748B;font-size:0.8rem;margin-top:0.3rem;">
                {uploaded_file.size / 1024:.1f} KB
            </div>
        </div>
        """, unsafe_allow_html=True)
    st.markdown("---")

    analyze_clicked = st.button(
        "🔍 Analyze Resume", use_container_width=True,
        disabled=not (uploaded_file and st.session_state.api_key)
    )

    if not st.session_state.api_key:
        st.warning("⚠️ Enter your Gemini API key to begin.")
    if not uploaded_file:
        st.info("📁 Upload a resume file (PDF, DOCX, or TXT).")

    if st.session_state.analysis:
        a = st.session_state.analysis
        pq = a.get('profile_quality', 'AVERAGE')
        pq_class = {'STRONG':'quality-strong','AVERAGE':'quality-average','WEAK':'quality-weak'}.get(pq,'quality-average')
        st.markdown("---")
        st.markdown("### 📊 Quick Stats")
        st.markdown(f"""
        <div style="font-family:'JetBrains Mono',monospace;font-size:0.85rem;color:#38BDF8;">
            ATS: {a.get('ats_score',0):.1f}/100<br>
            Domain: {a.get('career_domain','N/A')}<br>
            Level: {a.get('experience_level','N/A').title()}<br>
            Profile: <span class="profile-quality-badge {pq_class}">{pq}</span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("""
    <div style="color:#334155;font-size:0.72rem;text-align:center;">
        38 roles · 23 domains · INR + USD salary<br>
        Fake-file detection · Gemini 2.0 Flash
    </div>
    """, unsafe_allow_html=True)


# ─── Main Header ──────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>🚀 AI Resume Analyzer</h1>
    <p>ATS Scoring · Role Matching · Career Coaching · Salary Intelligence · PDF Report</p>
</div>
""", unsafe_allow_html=True)


# ─── Analysis Trigger ─────────────────────────────────────────────────────────
if analyze_clicked and uploaded_file and st.session_state.api_key:
    engine = st.session_state.engine
    if engine is None:
        st.error("❌ Please configure a valid Gemini API key first.")
        st.stop()

    _prog_bar   = st.progress(0)          # progress bar widget
    _status_box = st.empty()              # status message widget
                                          # NOTE: named _status_box (not 'status')
                                          # to avoid any collision with extr_status

    steps = [
        (8,  "📄 Reading uploaded file..."),
        (20, "🔍 Validating resume content..."),
        (35, "🧠 Extracting NLP features..."),
        (50, "🎯 Computing role matches..."),
        (65, "📊 Calculating ATS score..."),
        (80, "🤖 Running Gemini AI analysis..."),
        (95, "💡 Building personalized insights..."),
        (100,"✅ AI analysis completed successfully."),
    ]

    def _step(pct: int, msg: str) -> None:
        """Update progress bar and status message box."""
        _prog_bar.progress(pct)
        _status_box.markdown(
            f'<p class="loading-text">{msg}</p>',
            unsafe_allow_html=True,
        )

    def _abort(msg: str) -> None:
        """Clear progress widgets and stop execution with an error."""
        _prog_bar.empty()
        _status_box.empty()
        st.error(msg)
        st.stop()

    # ══════════════════════════════════════════════════════
    # STEP 1 — Extract text (PyMuPDF → pdfplumber → PyPDF2)
    # ══════════════════════════════════════════════════════
    _step(8, steps[0][1])
    time.sleep(0.15)

    try:
        _raw_result = extract_text(uploaded_file)
    except Exception as _e:
        _abort(f"❌ File extraction raised an exception: {_e}. Please re-upload the file.")

    # Unpack — extract_text() always returns Tuple[str, str] in v5
    if isinstance(_raw_result, tuple) and len(_raw_result) == 2:
        resume_text, extr_status = _raw_result
    elif isinstance(_raw_result, str):
        resume_text, extr_status = _raw_result, "success"
    else:
        resume_text, extr_status = "", "corrupted"

    # Ensure both are plain strings
    if not isinstance(resume_text, str):
        resume_text = str(resume_text) if resume_text is not None else ""
    if not isinstance(extr_status, str):
        extr_status = "success"

    # ══════════════════════════════════════════════════════
    # STEP 2 — Validate: reject non-resumes & empty files
    # ══════════════════════════════════════════════════════
    _step(20, steps[1][1])
    time.sleep(0.1)

    from utils import validate_resume, get_validation_message
    vr = validate_resume(resume_text, extr_status)
    st.session_state.validation_result = vr

    if not vr.is_valid:
        _prog_bar.empty()
        _status_box.empty()
        _title, _desc = get_validation_message(vr)
        st.markdown(f"""
        <div class="validation-error">
            <div style="font-size:3rem;margin-bottom:1rem;">⚠️</div>
            <h2 style="color:#EF4444;margin:0 0 0.75rem 0;">{_title}</h2>
            <p style="color:#FCA5A5;font-size:1rem;max-width:650px;margin:0 auto;line-height:1.75;">{_desc}</p>
            <div style="margin-top:1.5rem;padding-top:1rem;border-top:1px solid rgba(239,68,68,0.3);
                        color:#64748B;font-size:0.85rem;">
                Supported: text-based PDF · DOCX · TXT<br>
                Not supported: scanned/image PDFs · blank files · invoices · screenshots
            </div>
        </div>
        """, unsafe_allow_html=True)
        st.stop()

    # ══════════════════════════════════════════════════════
    # STEP 3 — Clean text
    # ══════════════════════════════════════════════════════
    cleaned = clean_text(resume_text)
    if not cleaned or len(cleaned.strip()) < 30:
        _abort(
            "❌ Extracted resume text is too short or empty after cleaning. "
            "Please upload a text-based (non-scanned) PDF or DOCX file."
        )
    st.session_state.resume_text = cleaned

    # ── Debug info (visible in app while debugging) ──────────────────────
    _debug_placeholder = st.empty()
    _debug_placeholder.info(
        f"📋 **Extraction debug** | Status: `{extr_status}` | "
        f"Raw chars: `{len(resume_text)}` | Cleaned chars: `{len(cleaned)}` | "
        f"Words: `{len(cleaned.split())}`"
    )

    # ══════════════════════════════════════════════════════
    # STEPS 4-6 — NLP + AI analysis
    # ══════════════════════════════════════════════════════
    _step(35, steps[2][1]); time.sleep(0.15)
    _step(50, steps[3][1]); time.sleep(0.2)
    _step(65, steps[4][1]); time.sleep(0.15)
    _step(80, steps[5][1])

    try:
        analysis = engine.generate_full_analysis(cleaned, vr)
        st.session_state.analysis = analysis
    except Exception as _e:
        _abort(f"❌ AI analysis failed: {_e}. Please check your Gemini API key and try again.")

    _step(95, steps[6][1]); time.sleep(0.25)
    _step(100, steps[7][1]); time.sleep(0.35)

    _prog_bar.empty()
    _status_box.empty()
    _debug_placeholder.empty()   # remove debug info after analysis completes
    st.rerun()


# ─── Results ──────────────────────────────────────────────────────────────────
if st.session_state.analysis:
    a           = st.session_state.analysis
    ats_data    = a.get('ats_data', {})
    role_matches = a.get('role_matches', {})
    salary_data = a.get('salary_data', {})
    confidence  = a.get('confidence', {})
    pq          = a.get('profile_quality', 'AVERAGE')
    pq_class    = {'STRONG':'quality-strong','AVERAGE':'quality-average','WEAK':'quality-weak'}.get(pq,'quality-average')
    domain_scores = a.get('domain_scores', {})

    engine     = st.session_state.engine or AIResumeEngine(st.session_state.api_key)
    radar_data = engine.generate_radar_data(a)

    tabs = st.tabs([
        "📊 Overview", "🎯 Role Matching", "💡 AI Insights",
        "🗺️ Career Roadmap", "💰 Salary", "📥 Download"
    ])

    # ══════════════════════════════════════════════════════════════
    # TAB 1 — OVERVIEW
    # ══════════════════════════════════════════════════════════════
    with tabs[0]:
        ats_score  = a.get('ats_score', 0)
        top_match  = list(role_matches.values())[0] if role_matches else 0
        exp_years  = ats_data.get('experience_years', 0)
        domain     = a.get('career_domain', 'N/A')
        auth_score = confidence.get('authenticity_score', 0)
        conf_label = confidence.get('confidence_label', 'N/A')
        conf_color = confidence.get('confidence_color', '#94A3B8')

        # Profile quality banner
        if pq == "WEAK":
            st.markdown(f"""
            <div class="weak-profile-banner">
                <span style="color:#F97316;font-weight:700;font-size:1.05rem;">
                    ⚠️ Limited Technical Depth Detected
                </span>
                <p style="color:#FED7AA;margin:0.5rem 0 0 0;font-size:0.9rem;line-height:1.6;">
                    This resume currently lacks sufficient evidence of specialization, measurable achievements, 
                    or role-specific skills. Analysis and recommendations below reflect this honestly.
                </p>
            </div>
            """, unsafe_allow_html=True)
        elif pq == "STRONG":
            st.markdown(f"""
            <div class="strong-profile-banner">
                <span style="color:#10B981;font-weight:700;font-size:1.05rem;">
                    ✅ Competitive Profile Detected
                </span>
                <p style="color:#A7F3D0;margin:0.5rem 0 0 0;font-size:0.9rem;line-height:1.6;">
                    Strong professional profile with measurable achievements and relevant skill depth.
                    AI analysis completed successfully.
                </p>
            </div>
            """, unsafe_allow_html=True)

        # Top metrics row
        c1, c2, c3, c4, c5 = st.columns(5)
        for col, (val, label) in zip([c1,c2,c3,c4,c5], [
            (f"{ats_score:.0f}", "ATS Score"),
            (f"{top_match:.0f}%", "Top Role Match"),
            (f"{ats_data.get('word_count',0)}", "Word Count"),
            (f"{exp_years:.1f} yrs", "Exp (Inferred)"),
            (f"{auth_score}%", "Authenticity"),
        ]):
            with col:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value" style="font-size:2rem;">{val}</div>
                    <div class="metric-label">{label}</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Profile summary bar
        st.markdown(f"""
        <div class="info-card" style="display:flex;align-items:center;gap:1.5rem;flex-wrap:wrap;">
            <div>
                <span style="color:#64748B;font-size:0.8rem;text-transform:uppercase;">Profile Quality</span><br>
                <span class="profile-quality-badge {pq_class}" style="margin:0;">{pq}</span>
            </div>
            <div>
                <span style="color:#64748B;font-size:0.8rem;text-transform:uppercase;">Analysis Confidence</span><br>
                <span class="confidence-badge" style="background:rgba(56,189,248,0.1);border:1px solid {conf_color};color:{conf_color};">
                    {conf_label}
                </span>
            </div>
            <div>
                <span style="color:#64748B;font-size:0.8rem;text-transform:uppercase;">Detected Domain</span><br>
                <span style="color:#E2E8F0;font-weight:600;">{domain}</span>
            </div>
            <div>
                <span style="color:#64748B;font-size:0.8rem;text-transform:uppercase;">Career Level</span><br>
                <span style="color:#E2E8F0;font-weight:600;">{a.get('experience_level','N/A').title()}</span>
            </div>
            <div>
                <span style="color:#64748B;font-size:0.8rem;text-transform:uppercase;">Action Verbs</span><br>
                <span style="color:#38BDF8;font-family:'JetBrains Mono',monospace;font-weight:700;">
                    {ats_data.get('action_verbs',0)}
                </span>
            </div>
            <div>
                <span style="color:#64748B;font-size:0.8rem;text-transform:uppercase;">Metrics Found</span><br>
                <span style="color:#38BDF8;font-family:'JetBrains Mono',monospace;font-weight:700;">
                    {ats_data.get('metrics_count',0)}
                </span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Gauge + Radar
        col_g, col_r = st.columns(2)
        with col_g:
            st.markdown('<div class="section-header"><span>📈</span><h2>ATS Score Gauge</h2></div>', unsafe_allow_html=True)
            st.plotly_chart(ats_gauge(ats_score), use_container_width=True)
            if ats_score >= 75:
                lbl, lc = "🟢 Strong Resume — Competitive for target roles", "#10B981"
            elif ats_score >= 60:
                lbl, lc = "🟡 Average Resume — Targeted improvements needed", "#F59E0B"
            else:
                lbl, lc = "🔴 Weak Resume — Significant gaps detected", "#EF4444"
            st.markdown(f'<div style="text-align:center;color:{lc};font-weight:600;margin-top:-1rem;">{lbl}</div>', unsafe_allow_html=True)

        with col_r:
            st.markdown('<div class="section-header"><span>🕸️</span><h2>Skills Radar</h2></div>', unsafe_allow_html=True)
            st.plotly_chart(radar_chart(radar_data['categories'], radar_data['values']), use_container_width=True)

        # ATS Factor Breakdown
        st.markdown('<div class="section-header"><span>🔬</span><h2>ATS Factor Breakdown</h2></div>', unsafe_allow_html=True)
        breakdown = ats_data.get('breakdown', {})
        if breakdown:
            st.plotly_chart(ats_breakdown_bar(breakdown), use_container_width=True)

        # Sections + Summary
        col_sec, col_sum = st.columns([1, 2])

        with col_sec:
            st.markdown('<div class="section-header"><span>📋</span><h2>Resume Sections</h2></div>', unsafe_allow_html=True)
            for sec, found in ats_data.get('sections', {}).items():
                icon, color = ("✅", "#10B981") if found else ("❌", "#EF4444")
                st.markdown(f"""
                <div style="display:flex;justify-content:space-between;padding:0.4rem 0.75rem;
                     background:#0D1B2A;border-radius:6px;margin:0.2rem 0;border:1px solid #1E3A5F;">
                    <span style="color:#94A3B8;">{sec.title()}</span>
                    <span style="color:{color};">{icon}</span>
                </div>
                """, unsafe_allow_html=True)

            # Domain confidence
            if domain_scores:
                st.markdown('<div class="section-header" style="margin-top:1.5rem;"><span>🌐</span><h2>Domain Signals</h2></div>', unsafe_allow_html=True)
                domain_confidence_chart(domain_scores)

        with col_sum:
            st.markdown('<div class="section-header"><span>📝</span><h2>AI Professional Summary</h2></div>', unsafe_allow_html=True)
            st.markdown(f"""
            <div class="info-card">
                <p style="color:#CBD5E1;line-height:1.85;font-size:1rem;margin:0;">
                    {a.get('professional_summary','N/A')}
                </p>
            </div>
            """, unsafe_allow_html=True)

            st.markdown('<div class="section-header" style="margin-top:1.5rem;"><span>⚖️</span><h2>Score Justification</h2></div>', unsafe_allow_html=True)
            st.markdown(f"""
            <div class="info-card">
                <p style="color:#94A3B8;line-height:1.75;margin:0;">{a.get('resume_score_justification','')}</p>
            </div>
            """, unsafe_allow_html=True)

        # Detected skills
        skills = a.get('key_skills_found', [])
        if skills:
            st.markdown('<div class="section-header"><span>🛠️</span><h2>Detected Skills</h2></div>', unsafe_allow_html=True)
            tags = "".join(f'<span class="skill-tag">{s}</span>' for s in skills)
            st.markdown(f'<div style="padding:0.5rem 0;">{tags}</div>', unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════
    # TAB 2 — ROLE MATCHING
    # ══════════════════════════════════════════════════════════════
    with tabs[1]:
        st.markdown('<div class="section-header"><span>🎯</span><h2>Career Role Matching</h2></div>', unsafe_allow_html=True)

        if role_matches:
            st.plotly_chart(role_match_bar(role_matches, top_n=12), use_container_width=True)

            st.markdown('<div class="section-header"><span>📋</span><h2>All Role Match Scores</h2></div>', unsafe_allow_html=True)
            items = list(role_matches.items())
            mid = len(items) // 2
            col_l, col_r = st.columns(2)
            for col, half in [(col_l, items[:mid]), (col_r, items[mid:])]:
                with col:
                    for role, pct in half:
                        bc = '#10B981' if pct >= 70 else '#F59E0B' if pct >= 45 else '#EF4444'
                        st.markdown(f"""
                        <div class="role-match-item">
                            <span style="color:#E2E8F0;font-weight:500;">{role}</span>
                            <span style="font-family:'JetBrains Mono',monospace;font-weight:700;color:{bc};">{pct}%</span>
                        </div>
                        """, unsafe_allow_html=True)

        # Missing skills
        st.markdown('<div class="section-header" style="margin-top:2rem;"><span>🔍</span><h2>Missing Skills Analysis</h2></div>', unsafe_allow_html=True)
        missing = a.get('missing_skills', {})
        if missing:
            for role, skills in missing.items():
                tags = "".join(f'<span class="skill-tag missing-skill-tag">{s}</span>' for s in skills)
                st.markdown(f"""
                <div class="info-card" style="margin:0.75rem 0;">
                    <div style="color:#F59E0B;font-weight:600;margin-bottom:0.75rem;">🎯 Missing for {role}</div>
                    <div>{tags}</div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No missing skills data available. Run analysis with a valid Gemini API key.")

    # ══════════════════════════════════════════════════════════════
    # TAB 3 — AI INSIGHTS
    # ══════════════════════════════════════════════════════════════
    with tabs[2]:
        # Weak profile explicit warning
        if pq == "WEAK":
            st.markdown("""
            <div class="weak-profile-banner">
                <span style="color:#F97316;font-weight:700;">⚠️ Honest Assessment Mode Active</span>
                <p style="color:#FED7AA;margin:0.5rem 0 0 0;font-size:0.88rem;">
                    This profile has significant gaps. Feedback below reflects realistic market expectations.
                    Inflated positivity would not serve your career interests.
                </p>
            </div>
            """, unsafe_allow_html=True)

        col_s, col_w = st.columns(2)
        with col_s:
            st.markdown('<div class="section-header"><span>💪</span><h2>Strengths</h2></div>', unsafe_allow_html=True)
            for s in a.get('strengths', []):
                st.markdown(f'<div class="info-card strength"><p style="color:#CBD5E1;line-height:1.7;margin:0;">✅ {s}</p></div>', unsafe_allow_html=True)
        with col_w:
            st.markdown('<div class="section-header"><span>⚠️</span><h2>Weaknesses</h2></div>', unsafe_allow_html=True)
            for w in a.get('weaknesses', []):
                st.markdown(f'<div class="info-card weakness"><p style="color:#CBD5E1;line-height:1.7;margin:0;">⚠️ {w}</p></div>', unsafe_allow_html=True)

        # ATS Recommendations
        st.markdown('<div class="section-header"><span>📌</span><h2>ATS Optimization Recommendations</h2></div>', unsafe_allow_html=True)
        for i, rec in enumerate(a.get('ats_recommendations', []), 1):
            st.markdown(f"""
            <div class="info-card reco">
                <div style="display:flex;gap:1rem;align-items:flex-start;">
                    <span style="color:#F59E0B;font-weight:700;font-size:1.2rem;">{i}</span>
                    <p style="color:#CBD5E1;line-height:1.65;margin:0;">{rec}</p>
                </div>
            </div>
            """, unsafe_allow_html=True)

        # Interview tips
        st.markdown('<div class="section-header" style="margin-top:2rem;"><span>🎤</span><h2>Interview Preparation Tips</h2></div>', unsafe_allow_html=True)
        for tip in a.get('interview_tips', []):
            st.markdown(f'<div class="info-card tip"><p style="color:#CBD5E1;line-height:1.65;margin:0;">💬 {tip}</p></div>', unsafe_allow_html=True)

        # Raw text
        with st.expander("📄 View Extracted Resume Text"):
            if st.session_state.resume_text:
                st.text_area("", value=st.session_state.resume_text, height=280,
                             disabled=True, label_visibility="collapsed")

    # ══════════════════════════════════════════════════════════════
    # TAB 4 — CAREER ROADMAP
    # ══════════════════════════════════════════════════════════════
    with tabs[3]:
        st.markdown('<div class="section-header"><span>🗺️</span><h2>Personalized Career Roadmap</h2></div>', unsafe_allow_html=True)
        st.markdown(f"""
        <div class="info-card" style="margin-bottom:1.5rem;">
            <div style="color:#64748B;font-size:0.8rem;text-transform:uppercase;">TARGET ROLE · DOMAIN</div>
            <div style="color:#38BDF8;font-size:1.3rem;font-weight:600;margin-top:0.3rem;">
                {a.get('top_role','N/A')} · {a.get('career_domain','N/A')}
            </div>
            <div style="color:#64748B;font-size:0.85rem;margin-top:0.2rem;">
                {a.get('experience_level','N/A').title()} Level · Profile Quality: {pq}
            </div>
        </div>
        """, unsafe_allow_html=True)

        roadmap = a.get('career_roadmap', {})
        phases = [
            ("🚀 30-Day Sprint", roadmap.get('30_days', []), "#38BDF8"),
            ("📈 90-Day Growth", roadmap.get('90_days', []), "#818CF8"),
            ("🎯 6-Month Milestone", roadmap.get('6_months', []), "#A78BFA"),
        ]
        for name, actions, color in phases:
            if actions:
                rows = "".join(
                    f'<div style="display:flex;gap:0.75rem;align-items:flex-start;'
                    f'padding:0.5rem 0;border-bottom:1px solid #1E3A5F;">'
                    f'<span style="color:{color};font-weight:700;">→</span>'
                    f'<p style="color:#CBD5E1;margin:0;line-height:1.65;">{act}</p></div>'
                    for act in actions
                )
                st.markdown(f"""
                <div class="roadmap-phase">
                    <div style="color:{color};font-size:1.1rem;font-weight:600;margin-bottom:1rem;">{name}</div>
                    {rows}
                </div>
                """, unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════
    # TAB 5 — SALARY
    # ══════════════════════════════════════════════════════════════
    with tabs[4]:
        st.markdown('<div class="section-header"><span>💰</span><h2>Salary Estimation</h2></div>', unsafe_allow_html=True)

        if salary_data:
            st.markdown(f"""
            <div class="salary-card">
                <div style="color:#6EE7B7;font-size:0.8rem;text-transform:uppercase;letter-spacing:0.1em;">
                    💵 Estimated Annual Compensation
                </div>
                <div class="salary-range-inr">{salary_data.get('inr_range','N/A')}</div>
                <div class="salary-range-usd">{salary_data.get('usd_range','N/A')}</div>
                <div style="color:#A7F3D0;font-size:0.85rem;margin-top:0.75rem;">
                    {salary_data.get('tier_label','N/A')} · Domain: {salary_data.get('domain','N/A')}
                </div>
                <div style="color:#6EE7B7;font-size:0.82rem;margin-top:0.4rem;">
                    Experience detected: {salary_data.get('experience_years',0)} years
                </div>
            </div>
            """, unsafe_allow_html=True)

            # Gemini salary note (if available)
            gemini_sal = a.get('salary_estimation', {})
            if gemini_sal and gemini_sal.get('note'):
                st.markdown(f"""
                <div class="info-card domain" style="margin-top:1rem;">
                    <div style="color:#38BDF8;font-size:0.8rem;font-weight:600;text-transform:uppercase;margin-bottom:0.4rem;">
                        🤖 Gemini AI Assessment
                    </div>
                    <p style="color:#CBD5E1;margin:0;line-height:1.7;font-size:0.92rem;">
                        {gemini_sal.get('note','')}
                    </p>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            c1, c2, c3 = st.columns(3)
            inr_min = salary_data.get('inr_min', 0)
            inr_max = salary_data.get('inr_max', 0)
            inr_mid = round((inr_min + inr_max) / 2, 1)
            for col, (label, val) in zip([c1,c2,c3],[
                ("Min Estimate", f"₹{inr_min}L"),
                ("Mid Estimate", f"₹{inr_mid}L"),
                ("Max Estimate", f"₹{inr_max}L"),
            ]):
                with col:
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-value" style="font-size:1.7rem;">{val}</div>
                        <div class="metric-label">{label}</div>
                    </div>
                    """, unsafe_allow_html=True)

        st.markdown("""
        <div class="info-card" style="margin-top:1.5rem;">
            <p style="color:#64748B;font-size:0.82rem;margin:0;">
                ⚠️ Salary estimates are computed using detected skills, experience level, domain demand,
                premium skill count, and certification signals. Actual compensation varies by location,
                company size, and negotiation. Verify on Glassdoor, LinkedIn Salary, AmbitionBox (India), and Levels.fyi.
            </p>
        </div>
        """, unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════
    # TAB 6 — DOWNLOAD
    # ══════════════════════════════════════════════════════════════
    with tabs[5]:
        st.markdown('<div class="section-header"><span>📥</span><h2>Download Report</h2></div>', unsafe_allow_html=True)
        st.markdown("""
        <div class="info-card" style="margin-bottom:1.5rem;">
            <p style="color:#94A3B8;line-height:1.7;margin:0;">
                Generate a professional PDF report containing ATS analysis, role matches,
                AI feedback, career roadmap, and salary insights. Suitable for sharing
                with mentors, career coaches, or keeping as a personal reference.
            </p>
        </div>
        """, unsafe_allow_html=True)

        col1, col2 = st.columns([1, 2])
        with col1:
            cname = st.text_input("Your Name (for report)", placeholder="e.g., Alex Johnson")
        with col2:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("📄 Generate PDF Report", use_container_width=True):
                with st.spinner("Generating PDF report..."):
                    name = cname.strip() or "Candidate"
                    pdf_bytes = generate_pdf_report(a, candidate_name=name)
                    if pdf_bytes:
                        st.download_button(
                            "⬇️ Download PDF Report",
                            data=pdf_bytes,
                            file_name=f"resume_analysis_{name.replace(' ','_')}.pdf",
                            mime="application/pdf",
                            use_container_width=True,
                        )
                        st.success("✅ PDF report generated successfully.")
                    else:
                        st.error("❌ PDF generation failed. Please try again.")

        st.markdown('<div class="section-header" style="margin-top:2rem;"><span>📊</span><h2>Export Raw JSON</h2></div>', unsafe_allow_html=True)
        export = {k: v for k, v in a.items() if k not in ('ats_data',)}
        export['ats_score']     = a.get('ats_score', 0)
        export['ats_breakdown'] = a.get('ats_data', {}).get('breakdown', {})
        export['salary_inr']    = a.get('salary_data', {}).get('inr_range', '')
        export['salary_usd']    = a.get('salary_data', {}).get('usd_range', '')
        st.download_button(
            "⬇️ Download JSON Data",
            data=json.dumps(export, indent=2),
            file_name="resume_analysis.json",
            mime="application/json",
        )


# ─── Landing ──────────────────────────────────────────────────────────────────
else:
    st.markdown("""
    <div style="text-align:center;padding:3.5rem 2rem;">
        <div style="font-size:4.5rem;margin-bottom:1.5rem;">📋</div>
        <h2 style="color:#38BDF8;font-size:1.8rem;font-weight:600;">Ready to Analyze Your Resume?</h2>
        <p style="color:#64748B;font-size:1.05rem;max-width:640px;margin:1rem auto 2rem;line-height:1.85;">
            Upload your resume (PDF, DOCX, or TXT) and enter your Gemini API key in the sidebar.
            The system validates the file first, then delivers brutally honest, domain-specific
            AI career intelligence.
        </p>
    </div>
    """, unsafe_allow_html=True)

    features = [
        ("🛡️", "Resume Validation", "Rejects invalid files — images, invoices, screenshots, random docs — before analysis"),
        ("📊", "ATS Scoring", "8-factor dynamic scoring using NLP · Unique per resume · No hardcoded values"),
        ("🎯", "38 Role Matches", "Hybrid TF-IDF + cosine similarity across 38 career roles"),
        ("🌐", "23 Domain Detection", "From BPO to AI/ML, Law to Civil Engineering, Teaching to Cybersecurity"),
        ("💰", "INR + USD Salary", "Domain-aware, experience-weighted, skill-multiplied salary estimation"),
        ("🤖", "Gemini AI Coach", "Honest, personalised, domain-specific feedback — no generic advice"),
        ("🗺️", "Career Roadmap", "30-day, 90-day, 6-month personalised domain-specific action plans"),
        ("⚠️", "Weak Profile Handling", "Honest assessment for weak profiles — no fake positivity"),
        ("📄", "PDF Export", "Downloadable professional analysis report with all insights"),
    ]

    cols = st.columns(3)
    for i, (icon, title, desc) in enumerate(features):
        with cols[i % 3]:
            st.markdown(f"""
            <div class="metric-card" style="text-align:left;padding:1.4rem;margin-bottom:0.75rem;">
                <div style="font-size:1.8rem;margin-bottom:0.6rem;">{icon}</div>
                <div style="color:#E2E8F0;font-weight:600;font-size:0.95rem;margin-bottom:0.35rem;">{title}</div>
                <div style="color:#64748B;font-size:0.82rem;line-height:1.6;">{desc}</div>
            </div>
            """, unsafe_allow_html=True)

    st.info("💡 **Get started:** Enter your [Gemini API key](https://aistudio.google.com/apikey) in the sidebar, upload your resume, and click **Analyze Resume**.")
