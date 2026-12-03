"""design_system.md 기반 Warm Editorial-Technical Streamlit 테마 및 공통 UI 컴포넌트."""

from __future__ import annotations

import html
import plotly.graph_objects as go
import streamlit as st

COLORS = {
    "primary": "#6E2517",
    "primary_container": "#8C3B2B",
    "secondary": "#2C694E",
    "secondary_container": "#D8F3E5",
    "on_secondary_container": "#133A29",
    "tertiary": "#004541",
    "error": "#BA1A1A",
    "error_container": "#FFDAD6",
    "on_error_container": "#93000A",
    "warning": "#B45309",
    "warning_container": "#FEF3C7",
    "on_warning_container": "#78350F",
    "surface": "#FAF8F5",
    "surface_low": "#F5F1EC",
    "surface_container": "#EFE9E2",
    "card": "#FFFFFF",
    "on_surface": "#221A18",
    "on_surface_variant": "#55423F",
    "outline": "#88726E",
    "outline_variant": "#DBC1BC",
}


def inject_theme() -> None:
    """Warm Editorial-Technical CSS 토큰과 타이포그래피를 Streamlit 앱에 주입한다."""
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Noto+Sans+KR:wght@400;500;600;700&display=swap');

        :root {{
            --sb-primary: {COLORS['primary']};
            --sb-primary-container: {COLORS['primary_container']};
            --sb-secondary: {COLORS['secondary']};
            --sb-surface: {COLORS['surface']};
            --sb-surface-low: {COLORS['surface_low']};
            --sb-card: {COLORS['card']};
            --sb-on-surface: {COLORS['on_surface']};
            --sb-on-surface-variant: {COLORS['on_surface_variant']};
            --sb-outline-variant: {COLORS['outline_variant']};
        }}

        .stApp, [data-testid="stAppViewContainer"] {{
            background-color: {COLORS['surface']};
            color: {COLORS['on_surface']};
            font-family: 'Noto Sans KR', sans-serif;
        }}

        [data-testid="stHeader"] {{
            background-color: rgba(250, 248, 245, 0.92);
            border-bottom: 1px solid {COLORS['outline_variant']};
        }}

        .block-container {{
            max-width: 1360px;
            padding-top: 4rem;
            padding-bottom: 3rem;
        }}

        h1, h2, h3, .sb-headline {{
            font-family: 'IBM Plex Sans KR', sans-serif;
            color: {COLORS['on_surface']};
            letter-spacing: -0.02em;
        }}

        .tabular-nums, [data-testid="stMetricValue"] {{
            font-family: 'JetBrains Mono', 'Noto Sans KR', monospace;
            font-variant-numeric: tabular-nums;
        }}

        /* Streamlit Tabs styling */
        .stTabs [data-baseweb="tab-list"] {{
            gap: 6px;
            background-color: {COLORS['card']};
            padding: 6px 8px;
            border-radius: 10px;
            border: 1px solid {COLORS['outline_variant']};
        }}

        .stTabs [data-baseweb="tab"] {{
            border-radius: 8px;
            padding: 8px 16px;
            font-family: 'Noto Sans KR', sans-serif;
            font-weight: 600;
            font-size: 14px;
            color: {COLORS['on_surface_variant']};
        }}

        .stTabs [aria-selected="true"] {{
            background-color: {COLORS['surface_container']} !important;
            color: {COLORS['primary']} !important;
        }}

        .stTabs [data-baseweb="tab-highlight"] {{
            background-color: {COLORS['primary']} !important;
        }}

        /* Primary buttons */
        .stButton > button[kind="primary"] {{
            background-color: {COLORS['primary']};
            border-color: {COLORS['primary']};
            color: #FFFFFF;
            border-radius: 8px;
            font-weight: 600;
        }}
        .stButton > button[kind="primary"]:hover {{
            background-color: {COLORS['primary_container']};
            border-color: {COLORS['primary_container']};
        }}

        .stButton > button[kind="secondary"] {{
            background-color: {COLORS['card']};
            border-color: {COLORS['outline_variant']};
            color: {COLORS['on_surface']};
            border-radius: 8px;
            font-weight: 600;
        }}

        /* Shell Banner & KPI Cards */
        .sb-shell-header {{
            background: {COLORS['card']};
            border: 1px solid {COLORS['outline_variant']};
            border-radius: 12px;
            padding: 16px 20px;
            box-shadow: 0 2px 10px rgba(34, 26, 24, 0.04);
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            margin-bottom: 16px;
        }}

        .sb-brand {{
            display: flex;
            align-items: center;
            gap: 12px;
        }}

        .sb-brand-badge {{
            width: 38px;
            height: 38px;
            border-radius: 8px;
            background: {COLORS['primary']};
            color: #FFFFFF;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 18px;
        }}

        .sb-pill {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 5px 12px;
            border-radius: 9999px;
            font-size: 12px;
            font-weight: 500;
            border: 1px solid {COLORS['outline_variant']};
            background: {COLORS['surface_low']};
            color: {COLORS['on_surface_variant']};
        }}

        .sb-pill-warning {{
            background: {COLORS['warning_container']};
            color: {COLORS['on_warning_container']};
            border-color: transparent;
        }}

        .sb-pill-sage {{
            background: {COLORS['secondary_container']};
            color: {COLORS['on_secondary_container']};
            border-color: transparent;
        }}

        .sb-pill-error {{
            background: {COLORS['error_container']};
            color: {COLORS['on_error_container']};
            border-color: transparent;
        }}

        .sb-kpi-card {{
            background: {COLORS['card']};
            border: 1px solid {COLORS['outline_variant']};
            border-radius: 12px;
            padding: 18px 20px;
            box-shadow: 0 2px 10px rgba(34, 26, 24, 0.04);
            min-height: 128px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }}

        .sb-kpi-label {{
            font-size: 13px;
            font-weight: 600;
            color: {COLORS['on_surface_variant']};
        }}

        .sb-kpi-value {{
            font-family: 'JetBrains Mono', 'IBM Plex Sans KR', sans-serif;
            font-variant-numeric: tabular-nums;
            font-size: 26px;
            font-weight: 700;
            color: {COLORS['on_surface']};
            line-height: 1.25;
            margin: 4px 0;
        }}

        .sb-kpi-sub {{
            font-size: 12px;
            color: {COLORS['on_surface_variant']};
        }}

        .sb-action-card {{
            background: {COLORS['card']};
            border: 1px solid {COLORS['outline_variant']};
            border-radius: 12px;
            padding: 18px 20px;
            box-shadow: 0 2px 10px rgba(34, 26, 24, 0.04);
            min-height: 165px;
        }}

        .sb-section-panel {{
            background: {COLORS['card']};
            border: 1px solid {COLORS['outline_variant']};
            border-radius: 12px;
            padding: 18px 20px;
            box-shadow: 0 2px 10px rgba(34, 26, 24, 0.04);
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_shell_header(
    total_count: int,
    period_label: str = "2022–2025 (9월)",
) -> None:
    """상단 산불예방통계 브랜드 헤더 및 데이터 요약 배지를 렌더링한다."""
    st.markdown(
        f"""
        <div class="sb-shell-header">
          <div class="sb-brand">
            <span class="sb-brand-badge">山</span>
            <div>
              <div class="sb-headline" style="font-size:18px;font-weight:700;line-height:1.2;">
                산불예방통계 · 강원 산불 예방 브리핑
              </div>
              <div style="font-size:12px;color:{COLORS['on_surface_variant']};">
                산림청·지자체 방재 분석 시스템 (Sanbul Analytics)
              </div>
            </div>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
            <span class="sb-pill tabular-nums">데이터 기준: {html.escape(period_label)} · {total_count:,}건</span>
            <span class="sb-pill sb-pill-warning">봄철(2~4월) 집중 경보 분석</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    sub: str,
    tone: str = "default",
) -> None:
    """design_system.md의 Elevated KPI 카드를 렌더링한다."""
    sub_color = {
        "error": COLORS["error"],
        "warning": COLORS["warning"],
        "sage": COLORS["secondary"],
    }.get(tone, COLORS["on_surface_variant"])
    st.markdown(
        f"""
        <div class="sb-kpi-card">
          <div class="sb-kpi-label">{html.escape(label)}</div>
          <div class="sb-kpi-value">{html.escape(value)}</div>
          <div class="sb-kpi-sub" style="color:{sub_color};font-weight:500;">{html.escape(sub)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_badge(text: str, tone: str = "default") -> str:
    """상태 배지 HTML 스니펫을 반환한다."""
    cls = {
        "error": "sb-pill sb-pill-error",
        "warning": "sb-pill sb-pill-warning",
        "sage": "sb-pill sb-pill-sage",
    }.get(tone, "sb-pill")
    return f'<span class="{cls}">{html.escape(text)}</span>'


def style_plotly_fig(fig: go.Figure, height: int = 340, margin_l: int = 16) -> go.Figure:
    """Plotly 차트에 Warm Editorial-Technical 테마를 적용한다."""
    fig.update_layout(
        height=height,
        paper_bgcolor=COLORS["card"],
        plot_bgcolor=COLORS["card"],
        font=dict(family="Noto Sans KR, JetBrains Mono, sans-serif", color=COLORS["on_surface"], size=12),
        margin=dict(l=margin_l, r=16, t=24, b=24),
        xaxis=dict(gridcolor=COLORS["surface_container"], linecolor=COLORS["outline_variant"]),
        yaxis=dict(gridcolor=COLORS["surface_container"], linecolor=COLORS["outline_variant"]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig
