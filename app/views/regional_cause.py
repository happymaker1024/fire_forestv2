"""[Tab 1] 지역별·원인별 심층 분석 화면 (ui1.html 연계)."""

from __future__ import annotations

import html

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.analytics import (
    compute_kpis,
    filter_wildfire_data,
    get_cause_distribution,
    get_hourly_distribution,
    get_monthly_distribution,
    get_priority_recommendations,
    get_region_matrix,
    get_top_sigungus,
)
from app.theme import COLORS, render_badge, render_kpi_card, style_plotly_fig


def _init_state() -> None:
    defaults = {
        "rc_metric": "count",
        "rc_year": "전체",
        "rc_sido": "ALL",
        "rc_sigungu": "ALL",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _set_region_scope(sido: str) -> None:
    st.session_state["rc_sido"] = sido
    st.session_state["rc_sigungu"] = "ALL"
    st.session_state["rc_sido_box"] = sido
    st.session_state["rc_sg_box"] = "ALL"


def _sync_sido_filter() -> None:
    st.session_state["rc_sido"] = st.session_state["rc_sido_box"]
    st.session_state["rc_sigungu"] = "ALL"
    st.session_state["rc_sg_box"] = "ALL"


def _sync_sigungu_filter() -> None:
    st.session_state["rc_sigungu"] = st.session_state["rc_sg_box"]


def _reset_regional_filters() -> None:
    st.session_state["rc_metric"] = "count"
    st.session_state["rc_metric_radio"] = "발생건수 기준 (건)"
    st.session_state["rc_year"] = "전체"
    st.session_state["rc_year_select"] = "전체 (2022–2025)"
    st.session_state["rc_sido"] = "ALL"
    st.session_state["rc_sigungu"] = "ALL"
    st.session_state["rc_sido_box"] = "ALL"
    st.session_state["rc_sg_box"] = "ALL"


def render_regional_cause_tab(df: pd.DataFrame) -> None:
    """전국 기본 진입 + 강원 시군 집중 퀵필터 및 드릴다운 심층 분석 뷰를 렌더링한다."""
    _init_state()

    # 1. 상단 타이틀 & 지표 전환 토글
    col_title, col_metric = st.columns([3, 1.3], vertical_alignment="bottom")
    with col_title:
        st.markdown("## 지역별·원인별 심층 분석")
        st.caption(
            "전국 17개 시도의 발생 빈도와 피해면적 편차를 교차 비교하고, 강원 시군 집중 모드 및 시도별 시군구 드릴다운으로 발화 원인·시간대 집중 구간을 식별합니다."
        )
    with col_metric:
        metric_label = st.radio(
            "분석 지표 전환",
            options=["발생건수 기준 (건)", "피해면적 기준 (ha)"],
            index=0 if st.session_state["rc_metric"] == "count" else 1,
            horizontal=True,
            key="rc_metric_radio",
        )
        st.session_state["rc_metric"] = "count" if "건수" in metric_label else "area"

    metric = st.session_state["rc_metric"]

    # 2. 기간 칩 + 강원 시군 집중 퀵필터 + 시도/시군구 선택 바
    c_year, c_quick, c_sido, c_sigungu = st.columns([1.4, 1.3, 1.1, 1.1], vertical_alignment="bottom")
    with c_year:
        year_choice = st.selectbox(
            "기간 필터",
            options=["전체 (2022–2025)", "2025년 (1–9월)", "2024년", "2023년", "2022년"],
            key="rc_year_select",
        )
        selected_years = None if year_choice.startswith("전체") else [int(year_choice[:4])]

    with c_quick:
        if st.session_state["rc_sido"] == "강원":
            st.button(
                "강원 선택됨 × (전국 보기)",
                use_container_width=True,
                type="secondary",
                key="btn_reset_gw",
                on_click=_set_region_scope,
                args=("ALL",),
            )
        else:
            st.button(
                "강원 시군 집중 (218건)",
                use_container_width=True,
                type="primary",
                key="btn_focus_gw",
                on_click=_set_region_scope,
                args=("강원",),
            )

    sido_options = ["ALL"] + sorted(df["발생장소_시도"].unique().tolist())
    with c_sido:
        cur_sido = st.session_state["rc_sido"]
        if cur_sido not in sido_options:
            cur_sido = "ALL"
        st.selectbox(
            "시도 드릴다운",
            options=sido_options,
            index=sido_options.index(cur_sido),
            format_func=lambda x: "전국 전체" if x == "ALL" else x,
            key="rc_sido_box",
            on_change=_sync_sido_filter,
        )

    with c_sigungu:
        if st.session_state["rc_sido"] != "ALL":
            sg_list = sorted(
                df[df["발생장소_시도"] == st.session_state["rc_sido"]]["발생장소_시군구"]
                .unique()
                .tolist()
            )
            sg_options = ["ALL"] + sg_list
            cur_sg = st.session_state["rc_sigungu"] if st.session_state["rc_sigungu"] in sg_options else "ALL"
            st.selectbox(
                "시군구 세부 필터",
                options=sg_options,
                index=sg_options.index(cur_sg),
                format_func=lambda x: f"{st.session_state['rc_sido']} 전체" if x == "ALL" else x,
                key="rc_sg_box",
                on_change=_sync_sigungu_filter,
            )
        else:
            st.selectbox(
                "시군구 세부 필터",
                options=["시도를 먼저 선택하세요"],
                disabled=True,
                key="rc_sg_box_disabled",
            )

    active_sido = st.session_state["rc_sido"]
    active_sg = st.session_state["rc_sigungu"]

    # 강원 17개 시군 안내 배지
    if active_sido == "강원":
        st.markdown(
            f"{render_badge('강원 집중 모드 · 실데이터 이력 보유 17개 시군 (속초시 2022–2025년 0건)', 'sage')} "
            f"{render_badge('화목보일러·난방재 12건(전국의 26.1%) 포함', 'warning')}",
            unsafe_allow_html=True,
        )

    # 3. 필터링 적용
    df_scope = filter_wildfire_data(
        df,
        years=selected_years,
        sido=active_sido,
        sigungus=None if active_sg == "ALL" else [active_sg],
    )
    df_table_base = filter_wildfire_data(df, years=selected_years, sido=active_sido)

    if df_scope.empty:
        k_empty = compute_kpis(df_scope)
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("누적 산불 발생건수", f"{k_empty['count']:,}건", "데이터 없음")
        with k2:
            render_kpi_card("총 피해면적", f"{k_empty['area']:,.2f} ha", "데이터 없음")
        with k3:
            render_kpi_card("최다 발생 지역", "-", "데이터 없음")
        with k4:
            render_kpi_card("최다 원인 및 피크 시간", "-", "데이터 없음")
        st.info("선택한 조건에 해당하는 산불 발생 이력이 없습니다. 연도 또는 지역 필터를 조정하거나 초기화해 주세요.")
        st.button(
            "필터 초기화",
            key="btn_reset_rc_filters",
            on_click=_reset_regional_filters,
        )
        return

    # 4. 상단 KPI 4종
    kpis = compute_kpis(df_scope, scope_sido=active_sido)
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card(
            "누적 산불 발생건수",
            f"{kpis['count']:,}건",
            f"봄철(2~4월) {kpis['spring_count']:,}건 · 전체의 {kpis['spring_pct']:.1f}%",
            tone="warning",
        )
    with k2:
        render_kpi_card(
            "총 피해면적",
            f"{kpis['area']:,.2f} ha",
            f"{kpis['top_area_region']} {kpis['top_area_val']:,.2f} ha ({kpis['top_area_pct']:.1f}%)",
            tone="error" if kpis["area"] >= 1000 else "default",
        )
    with k3:
        region_label = "최다 발생 시군구" if active_sido != "ALL" else "최다 발생 시도·시군구"
        render_kpi_card(
            region_label,
            f"{kpis['top_region']} {kpis['top_region_count']:,}건",
            kpis["top_region_sub"],
            tone="sage",
        )
    with k4:
        pk_hr = f"{kpis['peak_hour']:02d}시 피크" if kpis["peak_hour"] is not None else "-"
        render_kpi_card(
            "최다 원인 및 피크 시간",
            f"{kpis['top_cause']}",
            f"{kpis['top_cause_count']:,}건 · {pk_hr} (12–15시 {kpis['peak_window_pct']:.1f}%)",
        )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # 5. 2열 교차 분석 그리드
    col_left, col_right = st.columns([1.0, 1.0], gap="large")

    with col_left:
        level = "sigungu" if active_sido != "ALL" else "sido"
        matrix_title = f"{active_sido} 시군구별 발생·피해면적 매트릭스" if level == "sigungu" else "시도별 발생·피해면적 매트릭스"
        st.markdown(f"### {matrix_title}")
        matrix_df = get_region_matrix(df_table_base, level=level, metric=metric)
        st.dataframe(
            matrix_df,
            use_container_width=True,
            hide_index=True,
            height=340,
            column_config={
                "발생건수": st.column_config.NumberColumn("발생건수", format="%d건"),
                "피해면적(ha)": st.column_config.NumberColumn("피해면적 (ha)", format="%.2f"),
                "건당평균(ha)": st.column_config.NumberColumn("건당평균 (ha)", format="%.2f"),
                "비중(%)": st.column_config.ProgressColumn(
                    "집중도 (%)", min_value=0, max_value=100, format="%.1f%%"
                ),
            },
        )

        st.markdown("#### 다발 시군구 TOP 5")
        top5 = get_top_sigungus(df_scope, n=5, metric=metric)
        if not top5.empty:
            t_cols = st.columns(len(top5))
            for idx, row in top5.iterrows():
                with t_cols[idx]:
                    val_txt = f"{row['피해면적(ha)']:,.1f}ha" if metric == "area" else f"{int(row['발생건수'])}건"
                    sub_txt = f"{int(row['발생건수'])}건" if metric == "area" else f"{row['피해면적(ha)']:,.1f}ha"
                    st.markdown(
                        f"""
                        <div style="background:{COLORS['surface_low']};border:1px solid {COLORS['outline_variant']};border-radius:8px;padding:10px;">
                          <div style="font-size:12px;color:{COLORS['on_surface_variant']};">{html.escape(str(row['라벨']))}</div>
                          <div class="tabular-nums" style="font-size:16px;font-weight:700;color:{COLORS['primary']};">{val_txt}</div>
                          <div class="tabular-nums" style="font-size:11px;color:{COLORS['on_surface_variant']};">{sub_txt}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    with col_right:
        scope_title = (
            f"{active_sido} {active_sg}"
            if (active_sido != "ALL" and active_sg != "ALL")
            else ("전국" if active_sido == "ALL" else active_sido)
        )
        st.markdown(f"### 표준 발화 원인별 분포 ({scope_title})")
        cause_df = get_cause_distribution(df_scope).head(8)
        fig_cause = px.bar(
            cause_df.iloc[::-1],
            x="피해면적(ha)" if metric == "area" else "발생건수",
            y="표준원인",
            orientation="h",
            text="비율(%)",
            color_discrete_sequence=[COLORS["primary"]],
        )
        fig_cause.update_traces(
            texttemplate="%{x:,} (%{text:.1f}%)" if metric == "count" else "%{x:,.1f} ha (%{text:.1f}%)",
            textposition="outside",
            cliponaxis=False,
        )
        fig_cause.update_layout(yaxis_title="", xaxis_title="피해면적 (ha)" if metric == "area" else "발생건수 (건)")
        st.plotly_chart(style_plotly_fig(fig_cause, height=290, margin_l=8), use_container_width=True)

        st.markdown(f"### 시간대·봄철 집중 구간 ({scope_title})")
        hour_df = get_hourly_distribution(df_scope)
        bar_colors = [
            COLORS["primary"] if h in (12, 13, 14, 15) else COLORS["outline_variant"]
            for h in hour_df["시간대"]
        ]
        fig_hour = go.Figure(
            go.Bar(
                x=hour_df["라벨"],
                y=hour_df["발생건수"],
                marker_color=bar_colors,
                hovertemplate="%{x}: %{y}건<extra></extra>",
            )
        )
        fig_hour.update_layout(xaxis_title="", yaxis_title="발생건수 (건)", xaxis_tickangle=-45)
        st.plotly_chart(style_plotly_fig(fig_hour, height=230), use_container_width=True)

        m_df = get_monthly_distribution(df_scope).set_index("월")
        m_cols = st.columns(3)
        for idx, m_num in enumerate((2, 3, 4)):
            cnt_m = int(m_df.loc[m_num, "발생건수"])
            area_m = float(m_df.loc[m_num, "피해면적(ha)"])
            tone_bg = COLORS["error_container"] if m_num == 3 else COLORS["surface_low"]
            with m_cols[idx]:
                st.markdown(
                    f"""
                    <div style="background:{tone_bg};border-radius:8px;padding:10px 12px;">
                      <div style="font-size:12px;color:{COLORS['on_surface_variant']};">{m_num}월 발생</div>
                      <div class="tabular-nums" style="font-size:16px;font-weight:700;">{cnt_m:,}건 · {area_m:,.1f} ha</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

    # 6. 하단: 데이터 기반 예방 우선순위 권고 (3대 Action Card)
    st.markdown("### 데이터 기반 지자체 예방 우선순위 권고")
    recs = get_priority_recommendations(df_table_base, scope_sido=active_sido)
    if recs:
        r_cols = st.columns(len(recs))
        for idx, rec in enumerate(recs):
            with r_cols[idx]:
                st.markdown(
                    f"""
                    <div class="sb-action-card">
                      {render_badge(rec['badge'], rec['tone'])}
                      <div class="sb-headline" style="font-size:15px;font-weight:700;margin:10px 0 6px;">
                        {html.escape(rec['title'])}
                      </div>
                      <div style="font-size:13px;color:{COLORS['on_surface_variant']};line-height:1.5;">
                        {html.escape(rec['desc'])}
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button(rec["action_label"], key=f"btn_rec_{idx}", use_container_width=True):
                    if active_sido == "ALL":
                        st.session_state["rc_sido"] = rec["target_region"]
                        st.session_state["rc_sigungu"] = "ALL"
                    else:
                        st.session_state["rc_sigungu"] = rec["target_region"]
                    st.rerun()
