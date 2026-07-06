"""

ChartAgent · Frontend v2

Run with: streamlit run app.py

"""

import streamlit as st
import streamlit.components.v1 as components
import tempfile, os, sys, traceback, shutil
from pathlib import Path

st.set_page_config(
    page_title="ChartAgent",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500;600&display=swap');

html, body, [data-testid="stAppViewContainer"] {
    background: #FAFAF8 !important;
    font-family: 'IBM Plex Sans', sans-serif !important;
    color: #18181B !important;
}
[data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stSidebar"], footer { display: none !important; }
[data-testid="stMainBlockContainer"] {
    padding: 0 3rem 5rem !important;
    max-width: 1360px !important;
    margin: 0 auto !important;
}

/* ── Section labels ── */
.section-label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: #A1A1AA;
    margin-bottom: 10px;
    padding-bottom: 8px;
    border-bottom: 1px solid #F4F4F5;
}

/* ── Section wrapper ── */
[data-testid="stVerticalBlockBorderWrapper"] {
    border: 1.5px solid #E4E4E0 !important;
    border-radius: 10px !important;
    background: #FFFFFF !important;
    padding: 18px 20px !important;
    margin-bottom: 14px !important;
}

/* ── Tabs ── */
[data-testid="stTabs"] { background: transparent !important; }
[data-testid="stTabs"] > div:first-child {
    border-bottom: 1.5px solid #E4E4E0 !important;
}
[data-testid="stTabs"] button {
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 11px !important;
    font-weight: 500 !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
    color: #A1A1AA !important;
    padding: 12px 24px !important;
    border: none !important;
    border-bottom: 2px solid transparent !important;
    background: transparent !important;
    border-radius: 0 !important;
    margin-bottom: -1.5px !important;
}
[data-testid="stTabs"] button[aria-selected="true"] {
    color: #F97316 !important;
    border-bottom: 2px solid #F97316 !important;
}
[data-testid="stTabs"] button:hover:not([aria-selected="true"]) {
    color: #52525B !important;
}

/* ── Primary button ── */
[data-testid="stButton"] button[kind="primary"] {
    background: #F97316 !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 6px !important;
    font-family: 'IBM Plex Sans', sans-serif !important;
    font-weight: 600 !important;
    font-size: 14px !important;
    padding: 12px 28px !important;
    box-shadow: 0 1px 3px rgba(249,115,22,0.3) !important;
    transition: background 0.15s ease !important;
}
[data-testid="stButton"] button[kind="primary"]:hover {
    background: #EA6C0A !important;
}
[data-testid="stButton"] button[kind="primary"]:disabled {
    background: #E4E4E0 !important;
    color: #A1A1AA !important;
    box-shadow: none !important;
}

/* ── Secondary buttons ── */
[data-testid="stButton"] button:not([kind="primary"]) {
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 11px !important;
    border-radius: 5px !important;
    border: 1.5px solid #E4E4E0 !important;
    background: #FFFFFF !important;
    color: #52525B !important;
    padding: 7px 14px !important;
}
[data-testid="stButton"] button:not([kind="primary"]):hover {
    border-color: #F97316 !important;
    color: #F97316 !important;
    background: #FFF7F0 !important;
}

/* ── Text input ── */
[data-testid="stTextInput"] input {
    border-radius: 6px !important;
    border: 1.5px solid #E4E4E0 !important;
    background: #FFFFFF !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 12px !important;
    color: #18181B !important;
    padding: 9px 13px !important;
    caret-color: #F97316 !important;
}
[data-testid="stTextInput"] input::placeholder { color: #A1A1AA !important; }
[data-testid="stTextInput"] input:focus {
    border-color: #F97316 !important;
    box-shadow: 0 0 0 3px rgba(249,115,22,0.1) !important;
    outline: none !important;
}
[data-testid="stTextInput"] label { display: none !important; }

/* ── File uploader ── */
[data-testid="stFileUploader"] section {
    border: 1.5px dashed #D4D4D0 !important;
    border-radius: 8px !important;
    background: #FAFAF8 !important;
}
[data-testid="stFileUploader"] section:hover {
    border-color: #F97316 !important;
}
[data-testid="stFileUploader"] label,
[data-testid="stFileUploader"] span,
[data-testid="stFileUploader"] p {
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 11px !important;
    color: #A1A1AA !important;
}

/* ── Slider ── */
[data-testid="stSlider"] label { display: none !important; }

/* ── Expander ── */
[data-testid="stExpander"] {
    border: 1.5px solid #E4E4E0 !important;
    border-radius: 8px !important;
    background: #FFFFFF !important;
    margin-bottom: 10px !important;
}
[data-testid="stExpander"] summary {
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 12px !important;
    padding: 14px 18px !important;
    color: #52525B !important;
    background: #FAFAF8 !important;
}
[data-testid="stExpander"] summary:hover {
    background: #FFF7F0 !important;
    color: #F97316 !important;
}

/* ── Caption ── */
[data-testid="stCaptionContainer"] p {
    color: #A1A1AA !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 10px !important;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 4px; height: 4px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: #D4D4D0; border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: #F97316; }
</style>
""", unsafe_allow_html=True)

# ── Session state ──────────────────────────────────────────────────────────────
defaults = {
    "results": [],
    "running": False,
    "log_lines": [],
    "requests_input": [""],
    "last_file_name": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Helpers ───────────────────────────────────────────────────────────────────
def resolve_bool(v):
    if v is True  or v == "true"  or v == 1: return True
    if v is False or v == "false" or v == 0: return False
    return None

def qc_badge(label, val):
    r = resolve_bool(val)
    if r is True:    bg, fg, dot = "#F0FDF4", "#16A34A", "#16A34A"
    elif r is False: bg, fg, dot = "#FEF2F2", "#DC2626", "#DC2626"
    else:            bg, fg, dot = "#F4F4F5", "#71717A", "#71717A"
    s  = "display:inline-flex;align-items:center;gap:5px;border-radius:4px;"
    s += f"padding:3px 9px;background:{bg};color:{fg};border:1px solid {dot}33;"
    s += "font-size:10px;font-weight:600;font-family:monospace;letter-spacing:0.05em;margin:2px;"
    ds = f"width:5px;height:5px;border-radius:50%;background:{dot};flex-shrink:0;"
    return f'<span style="{s}"><span style="{ds}"></span>{label}</span>'

def status_badge(s):
    cfg = {
        "success": ("#F0FDF4", "#16A34A", "#BBF7D0"),
        "partial":  ("#FFFBEB", "#D97706", "#FDE68A"),
        "failed":   ("#FEF2F2", "#DC2626", "#FECACA"),
        "skipped":  ("#F4F4F5", "#71717A", "#E4E4E7"),
    }
    bg, col, bdr = cfg.get(s, cfg["skipped"])
    style = (
        f"background:{bg};color:{col};border:1px solid {bdr};"
        f"border-radius:4px;padding:3px 10px;font-size:10px;"
        f"font-weight:600;font-family:monospace;letter-spacing:0.08em;"
    )
    return f'<span style="{style}">{s.upper()}</span>'

def metric_card_html(val, lbl, accent, bg):
    return (
        f'<div style="background:{bg};border:1.5px solid {accent}22;border-radius:8px;'
        f'padding:18px 16px;text-align:center;border-top:2px solid {accent}55;">'
        f'<div style="font-family:Georgia,serif;font-size:32px;color:{accent};line-height:1;">{val}</div>'
        f'<div style="font-family:monospace;font-size:9px;color:#A1A1AA;'
        f'margin-top:6px;letter-spacing:0.14em;text-transform:uppercase;">{lbl}</div>'
        f'</div>'
    )

def section_label(text):
    st.markdown(
        f'<div class="section-label">{text}</div>',
        unsafe_allow_html=True
    )

def pipeline_strip(active_step=None, done_steps=None):
    steps = [
        ("01", "Profile",  "Reads & profiles the CSV dataset"),
        ("02", "Validate", "Checks if the request matches available data"),
        ("03", "Plan",     "Selects chart type & columns"),
        ("04", "Finalize", "Calculates the final answer spec"),
        ("05", "Code",     "Writes Python visualization code"),
        ("06", "Execute",  "Runs code & saves the PNG"),
        ("07", "Review",   "GPT-4o Vision checks quality"),
    ]
    done_steps = done_steps or []
    html = (
        '<div style="display:flex;border:1.5px solid #E4E4E0;'
        'border-radius:8px;overflow:hidden;background:#fff;margin:12px 0;">'
    )
    for i, (num, name, tip) in enumerate(steps):
        is_done   = (i in done_steps)
        is_active = (active_step == i)
        is_last   = (i == len(steps) - 1)
        if is_done:
            bg, nc, tc, br = "#F0FDF4", "#16A34A", "#16A34A", "#D1FAE5"
            icon = "✓"
        elif is_active:
            bg, nc, tc, br = "#FFF7F0", "#F97316", "#F97316", "#FDBA74"
            icon = "◉"
        else:
            bg, nc, tc, br = "#FAFAF8", "#D4D4D0", "#A1A1AA", "#E4E4E0"
            icon = num
        rb = "" if is_last else f"border-right:1.5px solid {br};"
        html += (
            f'<div style="flex:1;padding:10px 12px;background:{bg};{rb}" title="{tip}">'
            f'<div style="font-family:monospace;font-size:12px;font-weight:600;color:{nc};">{icon}</div>'
            f'<div style="font-family:sans-serif;font-size:11px;font-weight:600;color:{tc};margin-top:3px;">{name}</div>'
            f'</div>'
        )
    html += "</div>"
    return html

# ── HEADER ────────────────────────────────────────────────────────────────────
header_html = """
<link href=https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500;600&display=swap rel="stylesheet">
<div style="padding:44px 0 32px;border-bottom:1.5px solid #E4E4E0;background:#FAFAF8;">
  <div style="display:flex;align-items:flex-start;gap:20px;flex-wrap:wrap;">
    <div style="flex:1;min-width:300px;">
      <div style="display:flex;align-items:center;gap:10px;margin-bottom:10px;">
        <div style="width:32px;height:32px;background:#F97316;border-radius:6px;
                    display:flex;align-items:center;justify-content:center;">
          <svg viewBox="0 0 20 20" width="16" height="16" fill="none">
            <rect x="2" y="12" width="3" height="6" rx="1" fill="white" opacity="0.6"/>
            <rect x="7" y="8" width="3" height="10" rx="1" fill="white" opacity="0.8"/>
            <rect x="12" y="4" width="3" height="14" rx="1" fill="white"/>
            <path d="M2 10 L7 6 L12 8 L17 3" stroke="white" stroke-width="1.5"
                  stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </div>
        <span style="font-family:'IBM Plex Mono',monospace;font-size:11px;font-weight:500;
                     color:#A1A1AA;letter-spacing:0.12em;text-transform:uppercase;">ChartAgent</span>
      </div>
      <h1 style="font-family:'DM Serif Display',serif;font-size:42px;font-weight:400;
                 color:#18181B;line-height:1.15;margin:0 0 10px;letter-spacing:-0.02em;">
        Describe a chart.<br>
        <span style="font-style:italic;color:#F97316;">Get it instantly.</span>
      </h1>
      <p style="font-family:'IBM Plex Sans',sans-serif;font-size:14px;color:#71717A;
                line-height:1.7;margin:0;max-width:480px;">
        Seven specialized AI agents handle analysis, validation, chart selection, answer finalization, code generation,
        execution, and visual QA — automatically. If your request doesn't match the data, you'll get a clear explanation
        instead of a misleading chart.
      </p>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;padding-top:4px;">
      <span style="font-family:'IBM Plex Mono',monospace;font-size:10px;color:#71717A;
                   background:#F4F4F5;border:1px solid #E4E4E7;border-radius:4px;padding:4px 10px;">CrewAI</span>
      <span style="font-family:'IBM Plex Mono',monospace;font-size:10px;color:#71717A;
                   background:#F4F4F5;border:1px solid #E4E4E7;border-radius:4px;padding:4px 10px;">GPT-4o</span>
      <span style="font-family:'IBM Plex Mono',monospace;font-size:10px;color:#71717A;
                   background:#F4F4F5;border:1px solid #E4E4E7;border-radius:4px;padding:4px 10px;">GPT-4o Vision</span>
      <span style="font-family:'IBM Plex Mono',monospace;font-size:10px;color:#F97316;
                   background:#FFF7F0;border:1px solid #FDBA74;border-radius:4px;padding:4px 10px;">Auto-Retry</span>
      <span style="font-family:'IBM Plex Mono',monospace;font-size:10px;color:#7C3AED;
                   background:#F5F3FF;border:1px solid #DDD6FE;border-radius:4px;padding:4px 10px;">Data Validation</span>
      <span style="font-family:'IBM Plex Mono',monospace;font-size:10px;color:#DC2626;
                   background:#FEF2F2;border:1px solid #FECACA;border-radius:4px;padding:4px 10px;">Strict Skip</span>
    </div>
  </div>
</div>
"""
components.html(header_html, height=240, scrolling=False)

tab_setup, tab_results, tab_log = st.tabs(["Setup", "Results", "Log"])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — SETUP
# ══════════════════════════════════════════════════════════════════════════════
with tab_setup:
    st.markdown('<div style="height:20px;"></div>', unsafe_allow_html=True)
    col_left, col_right = st.columns([1, 1.65], gap="large")

    with col_left:

        # ── Dataset ───────────────────────────────────────────────────────────
        with st.container(border=True):
            section_label("Dataset")
            uploaded_file = st.file_uploader(
                "Upload CSV", type=["csv"], label_visibility="collapsed"
            )
            if uploaded_file:
                if uploaded_file.name != st.session_state.get("last_file_name"):
                    st.session_state.results        = []
                    st.session_state.log_lines      = []
                    st.session_state.last_file_name = uploaded_file.name
            if uploaded_file:
                import pandas as pd
                try:
                    pv = pd.read_csv(uploaded_file)
                    uploaded_file.seek(0)
                    cols_preview = list(pv.columns)[:6]
                    cols_str = ", ".join(str(c) for c in cols_preview)
                    if len(pv.columns) > 6:
                        cols_str += f" +{len(pv.columns)-6} more"
                    st.markdown(
                        f'<div style="padding:10px 13px;background:#F0FDF4;border:1px solid #BBF7D0;'
                        f'border-left:3px solid #16A34A;border-radius:6px;margin-top:8px;">'
                        f'<div style="font-family:monospace;font-size:11px;font-weight:600;color:#16A34A;">'
                        f'✓ &nbsp;{uploaded_file.name}</div>'
                        f'<div style="font-family:monospace;font-size:10px;color:#71717A;margin-top:4px;line-height:1.6;">'
                        f'{pv.shape[0]:,} rows · {pv.shape[1]} cols<br>'
                        f'<span style="color:#A1A1AA;">{cols_str}</span></div>'
                        f'</div>',
                        unsafe_allow_html=True
                    )
                except Exception:
                    st.error("Could not parse this CSV file.")

        # ── Config ────────────────────────────────────────────────────────────
        with st.container(border=True):
            section_label("Config · Max Retries per Chart")
            st.markdown(
                '<div style="font-family:monospace;font-size:10px;color:#A1A1AA;margin-bottom:6px;">'
                'Auto-retry rounds if review fails</div>',
                unsafe_allow_html=True
            )
            max_retries = st.slider("retries", 1, 5, 3, label_visibility="collapsed")
            st.markdown(
                f'<div style="font-family:monospace;font-size:11px;color:#F97316;font-weight:600;">'
                f'{max_retries} round{"s" if max_retries != 1 else ""}</div>',
                unsafe_allow_html=True
            )

        # ── Quick Prompts ─────────────────────────────────────────────────────
        with st.container(border=True):
            section_label("Quick Prompts")
            for s in [
                "Top 10 categories by revenue",
                "Distribution of a numeric column",
                "Scatter: two numeric columns",
                "Monthly trend over time",
                "Correlation heatmap of all features",
                "Box plot by category",
                "Breakdown by group as pie chart",
            ]:
                if st.button(s, key=f"qp_{s}", use_container_width=True):
                    r = st.session_state.requests_input
                    idx = next((i for i, v in enumerate(r) if not v.strip()), None)
                    if idx is not None:
                        r[idx] = s
                    else:
                        r.append(s)
                    st.session_state.requests_input = r
                    st.rerun()

    with col_right:

        # ── Chart Requests ────────────────────────────────────────────────────
        with st.container(border=True):
            section_label("Chart Requests")
            st.markdown(
                '<div style="font-family:sans-serif;font-size:13px;color:#71717A;'
                'margin-bottom:16px;line-height:1.65;">'
                'Describe each chart in plain English. The agents figure out columns, '
                'aggregation, and chart type automatically. If your request doesn\'t '
                'match the available data, you\'ll see a clear explanation of what\'s missing '
                'instead of a misleading chart.</div>',
                unsafe_allow_html=True
            )
            reqs = st.session_state.requests_input
            updated = []
            for i, req in enumerate(reqs):
                c_num, c_inp, c_del = st.columns([0.04, 0.87, 0.09])
                with c_num:
                    st.markdown(
                        f'<div style="font-family:monospace;font-size:10px;color:#D4D4D0;'
                        f'text-align:right;padding-top:11px;">{i+1:02d}</div>',
                        unsafe_allow_html=True
                    )
                with c_inp:
                    v = st.text_input(
                        f"req_{i}", value=req,
                        placeholder="e.g. Top 10 artists by follower count",
                        label_visibility="collapsed", key=f"ri_{i}",
                    )
                    updated.append(v)
                with c_del:
                    if len(reqs) > 1 and st.button("×", key=f"del_{i}"):
                        st.session_state.requests_input = [
                            r for j, r in enumerate(reqs) if j != i
                        ]
                        st.rerun()
            st.session_state.requests_input = updated

            ca, cb, _ = st.columns([0.2, 0.2, 0.6])
            with ca:
                if st.button("+ row", use_container_width=True):
                    st.session_state.requests_input.append("")
                    st.rerun()
            with cb:
                if st.button("clear", use_container_width=True):
                    st.session_state.requests_input = [""]
                    st.rerun()

        # ── Pipeline strip ────────────────────────────────────────────────────
        st.markdown(pipeline_strip(), unsafe_allow_html=True)

        # ── Hints ─────────────────────────────────────────────────────────────
        valid_reqs = [r.strip() for r in st.session_state.requests_input if r.strip()]
        can_run    = (uploaded_file is not None) and len(valid_reqs) > 0

        if not uploaded_file:
            st.markdown(
                '<div style="padding:11px 15px;background:#FFF7F0;border:1px solid #FDBA74;'
                'border-left:3px solid #F97316;border-radius:6px;font-family:monospace;'
                'font-size:11px;color:#92400E;">← Upload a .csv file to continue</div>',
                unsafe_allow_html=True
            )
        elif not valid_reqs:
            st.markdown(
                '<div style="padding:11px 15px;background:#FFFBEB;border:1px solid #FDE68A;'
                'border-left:3px solid #D97706;border-radius:6px;font-family:monospace;'
                'font-size:11px;color:#92400E;">Add at least one chart request above</div>',
                unsafe_allow_html=True
            )

        st.markdown('<div style="height:8px;"></div>', unsafe_allow_html=True)

        btn_label = (
            f"Generate {len(valid_reqs)} chart{'s' if len(valid_reqs) != 1 else ''}"
            if valid_reqs else "Generate Charts"
        )
        completion_ph = st.empty()
        run_btn = st.button(
            btn_label,
            disabled=not can_run or st.session_state.running,
            use_container_width=True,
            type="primary",
        )

    # ── Run pipeline ──────────────────────────────────────────────────────────
    if run_btn and can_run:
        st.session_state.running   = True
        st.session_state.results   = []
        st.session_state.log_lines = []
        st.session_state.last_file_name = uploaded_file.name

        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
            tmp.write(uploaded_file.getvalue())
            csv_path = tmp.name

        try:
            sd = os.path.dirname(os.path.abspath(__file__))
            if sd not in sys.path:
                sys.path.insert(0, sd)

            import importlib
            try:
                am = importlib.import_module("agent")
                importlib.reload(am)
            except ModuleNotFoundError:
                st.error("agent.py not found — place it in the same folder as app.py.")
                st.stop()

            # Wipe output dir
            out_dir = am.OUTPUT_DIR
            if out_dir.exists():
                shutil.rmtree(out_dir)
            out_dir.mkdir(parents=True, exist_ok=True)

            # Fresh AgentState
            am.MAX_RETRY_ROUNDS = max_retries
            fresh_state = am.AgentState()
            fresh_state.csv_path = csv_path
            am.state = fresh_state

            # Build agents
            profiler, validator, planner, finalizer, coder, executor, reviewer = am.build_agents()

            pt = am.DataProfilingTool()
            pt._run(csv_path=csv_path)
            prof      = am.state.profile
            cols_info = prof.get("columns", [])
            shape     = prof.get("shape", [])
            st.session_state.log_lines += [
                f"dataset: {uploaded_file.name}  ({shape[0]:,} rows × {shape[1]} cols)",
                f"columns: {', '.join(str(c) for c in cols_info[:8])}{'...' if len(cols_info) > 8 else ''}",
                f"numeric: {prof.get('numeric_columns', [])}",
            ]

            all_res     = []
            status_ph   = st.empty()
            queue_ph    = st.empty()
            pipeline_ph = st.empty()

            for i, req in enumerate(valid_reqs):
                pipeline_ph.markdown(
                    pipeline_strip(active_step=0), unsafe_allow_html=True
                )
                status_ph.markdown(
                    f'<div style="background:#FFFFFF;border:1.5px solid #E4E4E0;border-radius:10px;'
                    f'padding:18px 22px;margin:10px 0;border-left:3px solid #F97316;">'
                    f'<div style="font-family:monospace;font-size:9px;color:#F97316;'
                    f'letter-spacing:0.18em;text-transform:uppercase;margin-bottom:6px;">'
                    f'Generating · chart {i+1} of {len(valid_reqs)}</div>'
                    f'<div style="font-family:sans-serif;font-size:15px;font-weight:600;color:#18181B;">'
                    f'{req[:90]}{"..." if len(req)>90 else ""}</div></div>',
                    unsafe_allow_html=True
                )

                st.session_state.log_lines.append(f"\n[chart {i+1}] {req}")

                def _on_progress(step):
                    pipeline_ph.markdown(pipeline_strip(active_step=step), unsafe_allow_html=True)

                res = am.process_chart_request(
                    profiler, validator, planner, finalizer, coder, executor, reviewer, req, i+1,
                    progress_callback=_on_progress
                )
                all_res.append(res)

                if res["status"] == "skipped":
                    sc_txt = " · skipped (data not available)"
                    st.session_state.log_lines.append(
                        f"  → SKIPPED  — {res.get('skip_reason', '')[:80]}"
                    )
                else:
                    sc_txt = (
                        f" · {res['review']['score']}/10"
                        if res.get("review") and res["review"].get("score") is not None
                        else ""
                    )
                    st.session_state.log_lines.append(f"  → {res['status'].upper()}{sc_txt}")

                pipeline_ph.markdown(
                    pipeline_strip(done_steps=[0,1,2,3,4,5,6]), unsafe_allow_html=True
                )

                rows_html = ""
                for r in all_res:
                    if r["status"] == "skipped":
                        sc   = "#71717A"
                        icon = "⛔"
                        scr  = " · data not available"
                    else:
                        sc   = {"success":"#16A34A","failed":"#DC2626","partial":"#D97706"}.get(r["status"],"#71717A")
                        scr  = (
                            f" · {r['review']['score']}/10"
                            if r.get("review") and r["review"].get("score") is not None
                            else ""
                        )
                        icon = {"success":"✓","partial":"~","failed":"✕"}.get(r["status"],"·")
                    rows_html += (
                        f'<div style="display:flex;align-items:center;gap:10px;padding:9px 13px;'
                        f'border-radius:6px;margin-bottom:4px;background:#FAFAF8;border:1.5px solid #E4E4E0;">'
                        f'<span style="color:{sc};font-family:monospace;font-size:13px;width:14px;">{icon}</span>'
                        f'<span style="flex:1;font-family:sans-serif;font-size:13px;color:#52525B;">'
                        f'{r["request"][:70]}{"..." if len(r["request"])>70 else ""}</span>'
                        f'<span style="font-family:monospace;font-size:10px;color:{sc};font-weight:600;">'
                        f'{r["status"].upper()}{scr}</span></div>'
                    )
                for j in range(i+1, len(valid_reqs)):
                    rows_html += (
                        f'<div style="display:flex;align-items:center;gap:10px;padding:9px 13px;'
                        f'border-radius:6px;margin-bottom:4px;background:#FAFAF8;'
                        f'border:1.5px solid #F4F4F5;opacity:0.45;">'
                        f'<span style="color:#D4D4D0;font-family:monospace;font-size:12px;width:14px;">○</span>'
                        f'<span style="flex:1;font-family:sans-serif;font-size:13px;color:#A1A1AA;">'
                        f'{valid_reqs[j][:70]}</span>'
                        f'<span style="font-family:monospace;font-size:10px;color:#D4D4D0;">QUEUED</span></div>'
                    )
                queue_ph.markdown(rows_html, unsafe_allow_html=True)

            status_ph.empty()
            st.session_state.results = all_res
            sn = sum(1 for r in all_res if r["status"] == "success")
            pn = sum(1 for r in all_res if r["status"] == "partial")
            fn = sum(1 for r in all_res if r["status"] == "failed")
            sk = sum(1 for r in all_res if r["status"] == "skipped")
            st.session_state.log_lines.append(
                f"\n✓ complete · {sn} ok · {pn} partial · {fn} failed · {sk} skipped"
            )

        except Exception as e:
            st.error(f"Pipeline error: {e}")
            st.code(traceback.format_exc(), language="python")
        finally:
            try:
                os.unlink(csv_path)
            except Exception:
                pass
            st.session_state.running = False

        if st.session_state.results:
            sn  = sum(1 for r in st.session_state.results if r["status"] == "success")
            sk  = sum(1 for r in st.session_state.results if r["status"] == "skipped")
            tn  = len(st.session_state.results)
            chartable_total = tn - sk
            ok  = sn == chartable_total and chartable_total > 0
            col = "#16A34A" if ok else "#D97706"
            if sk > 0 and sn == 0:
                msg = f"All {tn} request(s) could not be charted — see skip reasons in Results."
            elif sk > 0:
                msg = f"{sn} of {chartable_total} charts succeeded · {sk} skipped (data not available)."
            elif ok:
                msg = f"All {tn} chart{'s' if tn != 1 else ''} generated successfully!"
            else:
                msg = f"{sn} of {tn} charts succeeded."
            completion_ph.markdown(
                f'<div style="padding:13px 17px;background:#FAFAF8;border:1.5px solid #E4E4E0;'
                f'border-left:3px solid {col};border-radius:8px;margin-top:8px;">'
                f'<div style="font-family:sans-serif;font-size:14px;font-weight:600;color:{col};">{msg}</div>'
                f'<div style="font-family:monospace;font-size:10px;color:#A1A1AA;margin-top:3px;">'
                f'Switch to the Results tab →</div></div>',
                unsafe_allow_html=True
            )

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — RESULTS
# ══════════════════════════════════════════════════════════════════════════════
with tab_results:
    st.markdown('<div style="height:20px;"></div>', unsafe_allow_html=True)
    results = st.session_state.results

    if not results:
        st.markdown(
            '<div style="text-align:center;padding:80px 20px;">'
            '<div style="font-family:Georgia,serif;font-size:52px;color:#E4E4E0;margin-bottom:12px;">∅</div>'
            '<div style="font-family:sans-serif;font-size:16px;font-weight:600;color:#A1A1AA;">No results yet</div>'
            '<div style="font-family:monospace;font-size:11px;color:#D4D4D0;margin-top:6px;">'
            'Setup → upload CSV → generate</div></div>',
            unsafe_allow_html=True
        )
    else:
        sn  = sum(1 for r in results if r["status"] == "success")
        pn  = sum(1 for r in results if r["status"] == "partial")
        fn  = sum(1 for r in results if r["status"] == "failed")
        sk  = sum(1 for r in results if r["status"] == "skipped")
        sc  = [
            r["review"]["score"] for r in results
            if r.get("review") and r["review"].get("score") is not None
        ]
        avg = sum(sc) / len(sc) if sc else 0.0

        if st.session_state.last_file_name:
            st.markdown(
                f'<div style="font-family:monospace;font-size:11px;color:#A1A1AA;margin-bottom:14px;">'
                f'Dataset: <span style="color:#52525B;">{st.session_state.last_file_name}</span></div>',
                unsafe_allow_html=True
            )

        # Metric cards — 5 columns (reframed removed)
        m1, m2, m3, m4, m5 = st.columns(5)
        with m1:
            st.markdown(metric_card_html(sn, "Succeeded", "#16A34A", "#F0FDF4"), unsafe_allow_html=True)
        with m2:
            st.markdown(metric_card_html(pn, "Partial", "#D97706", "#FFFBEB"), unsafe_allow_html=True)
        with m3:
            st.markdown(metric_card_html(fn, "Failed", "#DC2626", "#FEF2F2"), unsafe_allow_html=True)
        with m4:
            st.markdown(metric_card_html(sk, "Skipped", "#7C3AED", "#F5F3FF"), unsafe_allow_html=True)
        with m5:
            st.markdown(metric_card_html(f"{avg:.1f}", "Avg Score", "#F97316", "#FFF7F0"), unsafe_allow_html=True)

        st.markdown('<div style="height:20px;"></div>', unsafe_allow_html=True)

        for i, result in enumerate(results):
            status     = result.get("status", "failed")
            review     = result.get("review") or {}
            chart_path = result.get("path", "")
            score_str  = f" · {review['score']}/10" if review.get("score") is not None else ""
            icon       = {"success":"✓","partial":"~","failed":"✕","skipped":"⛔"}.get(status, "?")
            label_txt  = (
                f"{icon}  [{i+1:02d}]  {result['request'][:60]}"
                f"{'...' if len(result['request'])>60 else ''}"
            )

            with st.expander(label_txt, expanded=(status in ("success", "partial", "skipped"))):
                meta_l, meta_r = st.columns([3, 1])
                with meta_l:
                    badge = status_badge(status)
                    if score_str:
                        badge += (
                            f'<span style="font-family:monospace;font-size:10px;'
                            f'color:#A1A1AA;margin-left:10px;">{score_str.strip()}</span>'
                        )
                    st.markdown(badge, unsafe_allow_html=True)
                with meta_r:
                    if result.get("attempts"):
                        st.caption(f"{result['attempts']} attempt(s)")

                # ── SKIPPED: show clear "no data" explanation ──────────────────
                if status == "skipped":
                    skip_reason = result.get("skip_reason", "Unknown reason.")
                    import html as _html
                    skip_reason_escaped = _html.escape(skip_reason)
                    # Split on " | " to show each issue on its own line
                    reasons = [r.strip() for r in skip_reason.split(" | ") if r.strip()]
                    reasons_html = "".join(
                        f'<div style="margin-bottom:5px;">• {_html.escape(r)}</div>'
                        for r in reasons
                    )
                    st.markdown(
                        f'<div style="margin-top:12px;padding:16px 20px;background:#F5F3FF;'
                        f'border:1.5px solid #DDD6FE;border-left:3px solid #7C3AED;'
                        f'border-radius:8px;">'
                        f'<div style="font-family:monospace;font-size:11px;font-weight:700;'
                        f'color:#7C3AED;margin-bottom:10px;letter-spacing:0.06em;">'
                        f'⛔ &nbsp;CHART NOT GENERATED — DATA NOT AVAILABLE</div>'
                        f'<div style="font-family:monospace;font-size:11px;color:#52525B;'
                        f'line-height:1.8;">{reasons_html}</div>'
                        f'<div style="margin-top:12px;padding-top:10px;border-top:1px solid #DDD6FE;'
                        f'font-family:monospace;font-size:10px;color:#A1A1AA;">'
                        f'Tip: Check the available columns shown in the Setup tab and adjust your request.</div>'
                        f'</div>',
                        unsafe_allow_html=True
                    )

                # ── Normal chart result ────────────────────────────────────────
                elif chart_path and os.path.exists(chart_path):
                    st.image(chart_path, use_container_width=True)
                    with open(chart_path, "rb") as f:
                        st.download_button(
                            "↓ Download PNG", f.read(),
                            Path(chart_path).name, "image/png",
                            key=f"dl_{i}"
                        )
                elif status != "skipped":
                    st.markdown(
                        '<div style="padding:12px;background:#FEF2F2;border:1px solid #FECACA;'
                        'border-radius:6px;font-family:monospace;font-size:11px;color:#DC2626;">'
                        'Chart file not found on disk.</div>',
                        unsafe_allow_html=True
                    )

                # ── QC badges (only for non-skipped) ──────────────────────────
                if review and status != "skipped":
                    checks = [
                        ("Answers request", review.get("answers_request")),
                        ("Colors distinct", review.get("colors_distinct")),
                        ("Data accurate",   review.get("data_accurate")),
                        ("Has title",       review.get("has_title")),
                        ("Readable",        review.get("readable")),
                    ]
                    valid_checks = [(l, v) for l, v in checks if v is not None]
                    if valid_checks:
                        chips = "".join(qc_badge(l, v) for l, v in valid_checks)
                        st.markdown(
                            f'<div style="display:flex;flex-wrap:wrap;gap:2px;margin-top:8px;">'
                            f'{chips}</div>',
                            unsafe_allow_html=True
                        )

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — LOG
# ══════════════════════════════════════════════════════════════════════════════
with tab_log:
    st.markdown('<div style="height:20px;"></div>', unsafe_allow_html=True)
    lines = st.session_state.log_lines

    if not lines:
        st.markdown(
            '<div style="padding:24px;background:#FFFFFF;border:1.5px solid #E4E4E0;'
            'border-radius:8px;font-family:monospace;font-size:11px;color:#D4D4D0;">'
            '// No log entries yet. Run a job to see output here.</div>',
            unsafe_allow_html=True
        )
    else:
        def line_color(l):
            ll = l.lower()
            if any(x in ll for x in ["ok","success","loaded","complete","✓"]): return "#16A34A"
            if any(x in ll for x in ["fail","error","✕"]):                     return "#DC2626"
            if any(x in ll for x in ["partial","warn","~"]):                   return "#D97706"
            if any(x in ll for x in ["skipped","unchartable","⛔"]):            return "#7C3AED"
            if l.startswith("\n") or "[chart" in ll:                           return "#F97316"
            return "#71717A"

        html_lines = "<br>".join(
            f'<span style="color:{line_color(l)};">'
            f'{l.replace("<","&lt;").replace(">","&gt;")}</span>'
            for l in lines
        )
        st.markdown(
            f'<div style="background:#18181B;border:1.5px solid #27272A;border-radius:8px;'
            f'padding:20px 22px;font-family:monospace;font-size:11px;line-height:2;color:#71717A;'
            f'max-height:540px;overflow-y:auto;border-top:2px solid #F9731622;">'
            f'<div style="color:#3F3F46;margin-bottom:10px;font-size:10px;letter-spacing:0.1em;">'
            f'// AGENT LOG</div>{html_lines}</div>',
            unsafe_allow_html=True
        )
        st.markdown('<div style="height:8px;"></div>', unsafe_allow_html=True)
        if st.button("Clear log"):
            st.session_state.log_lines = []
            st.rerun()
