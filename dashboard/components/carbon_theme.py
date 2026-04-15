"""IBM Carbon Design-inspired CSS styles for the admin dashboard.

Adapted from the carbon-streamlit skill template with additions
for data tables, metric cards, forms, and admin UI elements.
"""

import streamlit as st

THEME: dict[str, str] = {
    "primary": "#0f62fe",
    "primary_hover": "#0353e9",
    "primary_active": "#002d9c",
    "bg_primary": "#ffffff",
    "bg_secondary": "#f4f4f4",
    "text_primary": "#161616",
    "text_secondary": "#525252",
    "text_helper": "#6f6f6f",
    "text_placeholder": "#a8a8a8",
    "border": "#e0e0e0",
    "success": "#24a148",
    "warning": "#f1c21b",
    "error": "#da1e28",
    "info": "#0043ce",
    "hot": "#da1e28",
    "warm": "#f1c21b",
    "cold": "#0043ce",
    "disqualified": "#a8a8a8",
    "font_sans": "'IBM Plex Sans', sans-serif",
    "font_mono": "'IBM Plex Mono', monospace",
}


def inject_carbon_css() -> None:
    """Inject the full Carbon-inspired CSS into the Streamlit page."""
    t = THEME
    st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap');

    html, body, [class*="css"] {{
        font-family: {t["font_sans"]};
    }}

    #MainMenu {{visibility: hidden;}}
    header {{visibility: hidden;}}
    footer {{visibility: hidden;}}

    .stMainBlockContainer {{
        padding-top: 1rem !important;
    }}

    h1 {{
        font-family: {t["font_sans"]} !important;
        font-weight: 600 !important;
        color: {t["primary"]} !important;
        letter-spacing: -0.02em;
        font-size: 1.75rem !important;
    }}

    h2 {{
        font-family: {t["font_sans"]} !important;
        font-weight: 600 !important;
        color: {t["primary_active"]} !important;
        font-size: 1.25rem !important;
    }}

    h3 {{
        font-family: {t["font_sans"]} !important;
        font-weight: 500 !important;
        color: {t["primary"]} !important;
        font-size: 1rem !important;
    }}

    /* Links */
    a {{
        color: {t["primary"]} !important;
        text-decoration: none;
    }}

    a:hover {{
        color: {t["primary_hover"]} !important;
        text-decoration: underline;
    }}

    /* Sidebar */
    section[data-testid="stSidebar"] {{
        background-color: #161616 !important;
        border-right: none;
    }}

    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] .stMarkdown {{
        color: #f4f4f4 !important;
    }}

    section[data-testid="stSidebar"] label {{
        text-transform: capitalize !important;
    }}

    section[data-testid="stSidebar"] h2 {{
        color: {t["primary"]} !important;
        font-weight: 700 !important;
    }}

    section[data-testid="stSidebar"] a,
    section[data-testid="stSidebar"] a:visited,
    section[data-testid="stSidebar"] a:hover,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] div {{
        color: #f4f4f4 !important;
    }}

    section[data-testid="stSidebar"] .stTextInput > div > div > input {{
        background-color: #262626 !important;
        color: #f4f4f4 !important;
        border: none !important;
        border-bottom: 1px solid #525252 !important;
    }}

    section[data-testid="stSidebar"] hr {{
        border-color: #393939 !important;
    }}

    /* Metric cards */
    .metric-card {{
        background: {t["bg_primary"]};
        border: 1px solid {t["border"]};
        border-left: 4px solid {t["primary"]};
        padding: 1.25rem;
        margin-bottom: 0.75rem;
    }}

    .metric-card .metric-label {{
        font-family: {t["font_sans"]};
        font-size: 0.75rem;
        font-weight: 500;
        color: {t["text_helper"]};
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.25rem;
    }}

    .metric-card .metric-value {{
        font-family: {t["font_sans"]};
        font-size: 2rem;
        font-weight: 600;
        color: {t["primary"]};
        line-height: 1.2;
    }}

    /* Qualification badges */
    .badge {{
        display: inline-block;
        padding: 0.2rem 0.6rem;
        font-family: {t["font_sans"]};
        font-size: 0.75rem;
        font-weight: 500;
        border-radius: 2px;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }}

    .badge-hot {{
        background-color: #fff1f1;
        color: {t["hot"]};
        border: 1px solid {t["hot"]};
    }}

    .badge-warm {{
        background-color: #fff8e1;
        color: #8a6d00;
        border: 1px solid {t["warning"]};
    }}

    .badge-cold {{
        background-color: #edf5ff;
        color: {t["cold"]};
        border: 1px solid {t["cold"]};
    }}

    .badge-disqualified {{
        background-color: {t["bg_secondary"]};
        color: {t["text_helper"]};
        border: 1px solid {t["border"]};
    }}

    /* Buttons */
    .stButton > button {{
        font-family: {t["font_sans"]} !important;
        background-color: {t["primary"]} !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 0 !important;
        font-weight: 500 !important;
        font-size: 0.875rem !important;
        letter-spacing: 0.02em !important;
        padding: 0.5rem 1.25rem !important;
    }}

    .stButton > button:hover {{
        background-color: {t["primary_hover"]} !important;
        color: #ffffff !important;
    }}

    .stButton > button:active {{
        background-color: {t["primary_active"]} !important;
    }}

    .stFormSubmitButton > button {{
        font-family: {t["font_sans"]} !important;
        background-color: {t["primary"]} !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 0 !important;
        padding: 0.75rem 2rem !important;
        font-size: 0.875rem !important;
        font-weight: 500 !important;
    }}

    .stFormSubmitButton > button:hover {{
        background-color: {t["primary_hover"]} !important;
    }}

    /* Text inputs */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {{
        font-family: {t["font_sans"]} !important;
        border: none !important;
        border-bottom: 1px solid {t["border"]} !important;
        border-radius: 0 !important;
        background-color: {t["bg_secondary"]} !important;
        padding: 0.75rem !important;
        font-size: 0.875rem !important;
        color: {t["text_primary"]} !important;
    }}

    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {{
        border-bottom: 2px solid {t["primary"]} !important;
        box-shadow: none !important;
    }}

    /* Select boxes */
    .stSelectbox > div > div {{
        border-radius: 0 !important;
        border: none !important;
        border-bottom: 1px solid {t["border"]} !important;
        background-color: {t["bg_secondary"]} !important;
    }}

    /* Labels */
    .stTextInput label,
    .stTextArea label,
    .stSelectbox label,
    .stSlider label,
    .stNumberInput label,
    .stRadio label,
    .stCheckbox label {{
        font-family: {t["font_sans"]} !important;
        font-weight: 500 !important;
        color: {t["text_primary"]} !important;
    }}

    /* Captions */
    .stCaption, [data-testid="stCaptionContainer"] {{
        color: {t["primary"]} !important;
        opacity: 0.8;
    }}

    /* Sliders */
    .stSlider > div > div > div > div {{
        background-color: {t["primary"]} !important;
    }}

    .stSlider [data-baseweb="slider"] [role="slider"] {{
        background-color: {t["primary"]} !important;
        border-color: {t["primary"]} !important;
    }}

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 0;
        border-bottom: 2px solid {t["border"]};
    }}

    .stTabs [data-baseweb="tab"] {{
        font-family: {t["font_sans"]} !important;
        font-size: 0.875rem !important;
        font-weight: 500 !important;
        color: {t["text_secondary"]} !important;
        border-radius: 0 !important;
        padding: 0.75rem 1rem !important;
        border-bottom: 2px solid transparent;
    }}

    .stTabs [aria-selected="true"] {{
        color: {t["text_primary"]} !important;
        border-bottom: 2px solid {t["primary"]} !important;
        background-color: transparent !important;
    }}

    /* Data tables */
    .stDataFrame {{
        font-family: {t["font_sans"]} !important;
    }}

    .stDataFrame [data-testid="stDataFrameResizable"] {{
        border: 1px solid {t["border"]} !important;
        border-top: 3px solid {t["primary"]} !important;
    }}

    /* Divider — blue-tinted */
    hr {{
        border: none;
        border-top: 1px solid {t["border"]};
        margin: 1rem 0;
    }}

    /* Expander */
    .streamlit-expanderHeader {{
        font-family: {t["font_sans"]} !important;
        font-size: 0.875rem !important;
        font-weight: 500 !important;
        color: {t["primary"]} !important;
    }}

    /* Warning/info boxes with blue accent */
    .stInfo {{
        border-left: 4px solid {t["primary"]} !important;
    }}

    /* Multiselect and selectbox focus */
    .stSelectbox [data-baseweb="select"] > div:focus-within {{
        border-color: {t["primary"]} !important;
    }}

    /* Top accent bar */
    .stMainBlockContainer::before {{
        content: '';
        display: block;
        height: 3px;
        background: linear-gradient(90deg, {t["primary"]} 0%, {t["primary_hover"]} 50%, {t["primary_active"]} 100%);
        margin-bottom: 1rem;
        margin-top: -0.5rem;
    }}

    /* Toast / success messages */
    .stAlert {{
        border-radius: 0 !important;
        font-family: {t["font_sans"]} !important;
    }}

    .stAlert a {{
        color: {t["primary"]} !important;
    }}
    </style>
    """, unsafe_allow_html=True)


def metric_card(label: str, value: str, color: str | None = None) -> str:
    """Return HTML for a Carbon-style metric card."""
    border_color = color or THEME["primary"]
    return f"""
    <div class="metric-card" style="border-left-color: {border_color};">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
    </div>
    """


def qualification_badge(tier: str) -> str:
    """Return HTML for a qualification tier badge."""
    tier_lower = (tier or "").lower()
    css_class = f"badge-{tier_lower}" if tier_lower in ("hot", "warm", "cold", "disqualified") else "badge-disqualified"
    return f'<span class="badge {css_class}">{tier.upper() if tier else "N/A"}</span>'
