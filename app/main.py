"""산불예방통계 (Sanbul Analytics) Streamlit 메인 엔트리포인트."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# 프로젝트 루트 기준 import 경로 보정 (`uv run streamlit run app/main.py`)
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from app.data_loader import load_wildfire_data
from app.theme import inject_theme, render_shell_header
from app.views.history_explorer import render_history_explorer_tab
from app.views.monthly_trends import render_monthly_trends_tab
from app.views.regional_cause import render_regional_cause_tab
from app.views.risk_simulator import render_risk_simulator_tab


def main() -> None:
    st.set_page_config(
        page_title="강원 산불 예방 브리핑 · 산불예방통계",
        page_icon="🌲",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_theme()

    df = load_wildfire_data()
    render_shell_header(total_count=len(df))

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "지역별·원인별 심층 분석",
            "월별·연도별 추이 통계",
            "발생 이력 탐색 & 리포트",
            "위험도 시뮬레이터·경보",
        ]
    )

    with tab1:
        render_regional_cause_tab(df)
    with tab2:
        render_monthly_trends_tab(df)
    with tab3:
        render_history_explorer_tab(df)
    with tab4:
        render_risk_simulator_tab(df)


if __name__ == "__main__":
    main()
