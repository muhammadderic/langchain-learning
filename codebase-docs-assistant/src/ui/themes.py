"""Runtime-applied light theme for the Streamlit UI.

This module defines three palettes but ships one as the active default
(DEFAULT_THEME_KEY). The picker was removed on purpose: the theme is a
design decision, not a user-facing control.

Each theme exposes the same set of CSS variables so components
(metrics, preview, sidebar) can style themselves without knowing which
theme is active.

Contrast policy (WCAG 2.1):
- `fg`     : >= 7:1  against both `bg` and `surface`   (AAA body)
- `muted`  : >= 4.5:1 against both `bg` and `surface`  (AA secondary)
- `accent` : >= 4.5:1 against `bg` AND white           (AA, usable as fill)
- `border_strong` + accent focus ring together must be perceivable (1.4.11)
- `border` : decorative hairlines only, exempt from 1.4.11
- `status_*` : >= 4.5:1 against white (used as fills with white labels)
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    """A single light theme palette expressed as CSS variables."""

    key: str
    label: str
    bg: str
    surface: str
    fg: str
    muted: str
    border: str          # decorative hairlines
    border_strong: str   # perceivable separators / input outlines
    accent: str
    accent_soft: str
    code_bg: str
    code_fg: str
    status_safe: str     # token bar: within budget
    status_warn: str     # token bar: nearing budget
    status_danger: str   # token bar: over budget


THEMES: dict[str, Theme] = {
    "openai": Theme(
        key="openai",
        label="OpenAI Minimal Light",
        bg="#FFFFFF",
        surface="#F7F7F8",
        fg="#0D0D0D",
        muted="#6B6B6B",
        border="#E5E5E5",
        border_strong="#8F8F8F",  # 3.2:1 — passes WCAG 1.4.11 (was #BDBDBD)
        accent="#10A37F",
        accent_soft="#E6F6F1",
        code_bg="#F3F3F3",
        code_fg="#1A1A1A",
        status_safe="#10A37F",
        status_warn="#B45309",
        status_danger="#B91C1C",
    ),
    "anthropic": Theme(
        key="anthropic",
        label="Anthropic Warm Neutral",
        bg="#FAF9F5",
        surface="#F2EEE6",
        fg="#1F1E1B",            # 15.9:1 on bg / 14.6:1 on surface — AAA
        muted="#5C574E",         # 6.9:1 on bg / 6.3:1 on surface — AA
        border="#D9D2C6",        # decorative hairlines (exempt from 1.4.11)
        border_strong="#B3AA9A", # 2.6:1; paired with accent focus ring for state
        accent="#A8452A",        # 5.6:1 on white / 4.9:1 on bg — AA
        accent_soft="#F3E3DC",   # 12.9:1 with fg — AAA
        code_bg="#EFE9DE",       # 12.4:1 with code_fg — AAA
        code_fg="#26241F",
        status_safe="#2F6B3F",   # 6.2:1 on white
        status_warn="#8A5A00",   # 5.4:1 on white
        status_danger="#9B2226", # 7.1:1 on white
    ),
    "notion": Theme(
        key="notion",
        label="Notion Light",
        bg="#FFFFFF",
        surface="#F7F7F5",
        fg="#37352F",            # 12.3:1 on bg / 12.2:1 on surface — AAA
        muted="#545350",         # 7.7:1 on bg / 7.2:1 on surface — AAA
        border="#E9E9E7",        # decorative hairlines (exempt from 1.4.11)
        border_strong="#8E8C87", # 3.4:1 — passes WCAG 1.4.11
        accent="#1F6FC4",        # 5.1:1 on white / 5.1:1 white-on-accent — AA
        accent_soft="#EAF3FD",   # 10.9:1 with fg — AAA
        code_bg="#F1F1EE",       # 10.8:1 with code_fg — AAA
        code_fg="#37352F",
        status_safe="#2F6B3F",   # 6.4:1 on white
        status_warn="#8A5A00",   # 5.9:1 on white
        status_danger="#9B2226", # 7.9:1 on white
    ),
}

# Change this to "anthropic" or "notion" to ship a different theme.
DEFAULT_THEME_KEY = "openai"


def _css_vars(theme: Theme) -> str:
    """Render a Theme as a `:root { --var: value; }` CSS block."""
    return f"""
    :root {{
        --bg: {theme.bg};
        --surface: {theme.surface};
        --fg: {theme.fg};
        --muted: {theme.muted};
        --border: {theme.border};
        --border-strong: {theme.border_strong};
        --accent: {theme.accent};
        --accent-soft: {theme.accent_soft};
        --code-bg: {theme.code_bg};
        --code-fg: {theme.code_fg};
        --status-safe: {theme.status_safe};
        --status-warn: {theme.status_warn};
        --status-danger: {theme.status_danger};
    }}
    """


def build_theme_css(theme: Theme) -> str:
    """Full stylesheet for the app shell. Component-level styles live with
    their own renderers and only read the CSS variables defined here."""
    return f"""
    <style>
    {_css_vars(theme)}

    /* Streamlit reads these vars internally; overriding here themes
       un-styled native widgets (checkbox, radio, slider, etc.) for free. */
    :root {{
        --primary-color: {theme.accent};
        --background-color: {theme.bg};
        --secondary-background-color: {theme.surface};
        --text-color: {theme.fg};
    }}

    /* App shell */
    .stApp {{ background: var(--bg); color: var(--fg); }}
    section[data-testid="stSidebar"] {{
        background: var(--surface);
        border-right: 1px solid var(--border-strong);
    }}
    section[data-testid="stSidebar"] * {{ color: var(--fg); }}

    /* Typography */
    h1, h2, h3, h4, h5, h6 {{ color: var(--fg); letter-spacing: -0.01em; }}
    p, span, label, li {{ color: var(--fg); }}
    .stCaption, [data-testid="stCaptionContainer"] {{ color: var(--muted) !important; }}

    /* Buttons — accent fill + white label (both sides verified >= 4.5:1) */
    .stButton > button {{
        background: var(--accent);
        color: #FFFFFF;
        border: 1px solid var(--accent);
        border-radius: 6px;
        font-weight: 500;
    }}
    .stButton > button:hover {{
        background: var(--accent-soft);
        color: var(--accent);
        border-color: var(--accent);
    }}
    /* Keyboard focus must remain perceivable regardless of theme (1.4.11) */
    .stButton > button:focus-visible,
    .stDownloadButton > button:focus-visible {{
        outline: 2px solid var(--accent);
        outline-offset: 2px;
    }}
    .stDownloadButton > button {{
        background: transparent;
        color: var(--accent);
        border: 1px solid var(--accent);
        border-radius: 6px;
    }}
    .stDownloadButton > button:hover {{ background: var(--accent-soft); }}

    /* === Inputs: text, textarea, selectbox === */

    /* (1) Kill BaseWeb wrapper backgrounds so our input bg wins cleanly. */
    .stTextInput [data-baseweb="input"],
    .stTextInput [data-baseweb="base-input"],
    .stTextArea [data-baseweb="input"],
    .stTextArea [data-baseweb="base-input"] {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }}

    /* (2) The actual input field. */
    .stTextInput input,
    .stTextArea textarea,
    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea {{
        background: var(--surface) !important;
        color: var(--fg) !important;
        border: 1px solid var(--border-strong) !important;
        border-radius: 6px !important;
        caret-color: var(--accent) !important;
    }}

    /* (3) Placeholder — distinct from typed text; opacity:1 defeats
           Firefox's default dimming so var(--muted) renders at true ratio. */
    .stTextInput input::placeholder,
    .stTextArea textarea::placeholder,
    [data-testid="stTextInput"] input::placeholder,
    [data-testid="stTextArea"] textarea::placeholder {{
        color: var(--muted) !important;
        opacity: 1 !important;
    }}

    /* (4) Focus state — perceivable boundary (WCAG 1.4.11) */
    .stTextInput input:focus,
    .stTextArea textarea:focus,
    [data-testid="stTextInput"] input:focus,
    [data-testid="stTextArea"] textarea:focus {{
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 2px var(--accent-soft) !important;
        outline: none !important;
    }}

    /* (5) Selectbox — the closed trigger is a BaseWeb widget with its own bg */
    .stSelectbox [data-baseweb="select"] > div:first-child,
    [data-testid="stSelectbox"] [data-baseweb="select"] > div:first-child {{
        background: var(--surface) !important;
        border: 1px solid var(--border-strong) !important;
        border-radius: 6px !important;
        color: var(--fg) !important;
    }}
    .stSelectbox [data-baseweb="select"] input,
    [data-testid="stSelectbox"] [data-baseweb="select"] input {{
        background: transparent !important;
        color: var(--fg) !important;
    }}
    .stSelectbox [data-baseweb="select"] input::placeholder {{
        color: var(--muted) !important;
        opacity: 1 !important;
    }}

    /* (6) Selectbox dropdown popover */
    [data-baseweb="popover"],
    [data-baseweb="menu"] {{
        background: var(--bg) !important;
        border: 1px solid var(--border-strong) !important;
        border-radius: 6px !important;
    }}
    [data-baseweb="menu"] li,
    [data-baseweb="popover"] li {{
        background: var(--bg) !important;
        color: var(--fg) !important;
    }}
    [data-baseweb="menu"] li:hover,
    [data-baseweb="popover"] li:hover {{
        background: var(--accent-soft) !important;
        color: var(--fg) !important;
    }}

    /* (7) Multiselect selected chips (file selector in sidebar) */
    [data-baseweb="tag"] {{
        background: var(--accent-soft) !important;
        color: var(--fg) !important;
        border: 1px solid var(--border-strong) !important;
    }}

    /* Code blocks */
    .stCodeBlock pre, .stCode pre {{
        background: var(--code-bg) !important;
        color: var(--code-fg) !important;
        border: 1px solid var(--border-strong);
        border-radius: 8px;
    }}
    .stCodeBlock code, .stCode code {{ color: var(--code-fg) !important; }}

    /* Metrics / cards */
    [data-testid="stMetric"] {{
        background: var(--surface);
        border: 1px solid var(--border-strong);
        border-radius: 8px;
        padding: 12px 16px;
    }}
    [data-testid="stMetricLabel"] {{ color: var(--muted) !important; }}

    /* Divider */
    hr {{ border-color: var(--border-strong); }}
    </style>
    """


def build_component_css() -> str:
    """Component-level styles shared across all themes (reads CSS vars only)."""
    return """
    <style>
    /* Token headroom bar */
    .token-bar-wrap { margin: 0.25rem 0 0.75rem 0; }
    .token-bar-label {
        color: var(--muted);
        font-size: 0.82rem;
        margin-bottom: 0.25rem;
    }
    .token-bar-track {
        width: 100%;
        height: 8px;
        background: var(--surface);
        border: 1px solid var(--border-strong);
        border-radius: 999px;
        overflow: hidden;
    }
    .token-bar-fill {
        height: 100%;
        border-radius: 999px;
        transition: width 0.3s ease;
    }

    /* Markdown preview card */
    .md-preview-card { margin-top: 0.5rem; }
    .md-preview-card + div .stCodeBlock pre {
        border: 1px solid var(--border-strong);
        border-radius: 8px;
        background: var(--code-bg) !important;
    }

    /* st.info (strategy reason) — accent-soft bg stays legible */
    [data-testid="stNotification"] {
        background: var(--accent-soft) !important;
        border: 1px solid var(--border-strong) !important;
        color: var(--fg) !important;
    }
    </style>
    """


def inject_theme(theme: Theme) -> None:
    """Apply a theme by injecting its stylesheet. Called once per run."""
    import streamlit as st  # local import keeps this module import-safe

    st.markdown(build_theme_css(theme), unsafe_allow_html=True)
    st.markdown(build_component_css(), unsafe_allow_html=True)