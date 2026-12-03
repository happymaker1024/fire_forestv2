"""산불예방통계 (Sanbul Analytics) Streamlit 메인 엔트리포인트."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# 프로젝트 루트 기준 import 경로 보정 (`uv run streamlit run app/main.py`)
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from app.data_loader import load_wildfire_data, load_wildfire_source_data
from app.data_update import ACTIVE_CLEAN_DATA_KEY, ACTIVE_SOURCE_DATA_KEY
from app.theme import inject_theme, render_shell_header
from app.views.data_update import render_data_update_tab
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

    source_df = load_wildfire_data()
    active_df = st.session_state.get(ACTIVE_CLEAN_DATA_KEY)
    df = active_df if isinstance(active_df, pd.DataFrame) else source_df
    active_source_df = st.session_state.get(ACTIVE_SOURCE_DATA_KEY)
    current_source_df = (
        active_source_df
        if isinstance(active_source_df, pd.DataFrame)
        else load_wildfire_source_data()
    )
    event_dates = df["발생일시"].dropna()
    if event_dates.empty:
        raise ValueError("현재 분석 데이터에 유효한 발생일시가 없습니다.")
    first_event = event_dates.min()
    last_event = event_dates.max()
    period_label = (
        f"{first_event.year}–{last_event.year} ({last_event.month}월)"
    )
    render_shell_header(total_count=len(df), period_label=period_label)

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "지역별·원인별 심층 분석",
            "월별·연도별 추이 통계",
            "발생 이력 탐색 & 리포트",
            "위험도 시뮬레이터·경보",
            "데이터 업데이트·통합 내보내기",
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
    with tab5:
        render_data_update_tab(current_source_df)


if __name__ == "__main__":
    main()
