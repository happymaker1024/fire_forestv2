"""[Tab 2] 월별·연도별 산불 발생 추이 통계 화면 (ui3.html 연계)."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.analytics import (
    compute_kpis,
    filter_wildfire_data,
    get_annual_comparison,
    get_monthly_distribution,
    get_weekday_summary,
    get_year_month_matrix,
)
from app.theme import COLORS, render_kpi_card, style_plotly_fig


def _reset_monthly_trends_filters() -> None:
    st.session_state["mt_metric_radio"] = "발생건수 추이 (건)"
    st.session_state["mt_year_box"] = "4개년 통합 (2022–2025)"
    st.session_state["mt_sido_box"] = "ALL"
    st.session_state["mt_sg_box"] = "ALL"


def _format_cross_cell(val: object, metric: str) -> str:
    if val is None or pd.isna(val):
        return "-"
    if metric == "area":
        return f"{float(val):,.2f}"
    return f"{int(val):,}"


def render_monthly_trends_tab(df: pd.DataFrame) -> None:
    """월별·연도별 산불 발생 추이 및 교차 히트맵 뷰를 렌더링한다."""
    col_title, col_metric = st.columns([3, 1.3], vertical_alignment="bottom")
    with col_title:
        st.markdown("## 월별·연도별 산불 발생 추이 통계")
        st.caption(
            "2022년부터 2025년(9월)까지 산불 발생건수와 피해면적의 계절적 파동 및 시군별 발생 월 집중도를 비교합니다."
        )
    with col_metric:
        metric_choice = st.radio(
            "추이 지표 전환",
            options=["발생건수 추이 (건)", "피해면적 추이 (ha)"],
            horizontal=True,
            key="mt_metric_radio",
        )
        metric = "count" if "건수" in metric_choice else "area"

    c_year, c_sido, c_sg = st.columns([1.5, 1.2, 1.2])
    with c_year:
        year_opt = st.selectbox(
            "비교 연도",
            options=["4개년 통합 (2022–2025)", "2025년 (1–9월)", "2024년", "2023년", "2022년"],
            key="mt_year_box",
        )
        selected_years = None if year_opt.startswith("4개년") else [int(year_opt[:4])]

    sido_opts = ["ALL"] + sorted(df["발생장소_시도"].unique().tolist())
    with c_sido:
        picked_sido = st.selectbox(
            "시도 선택",
            options=sido_opts,
            format_func=lambda x: "전국 전체" if x == "ALL" else x,
            key="mt_sido_box",
        )

    with c_sg:
        if picked_sido != "ALL":
            sg_opts = ["ALL"] + sorted(
                df[df["발생장소_시도"] == picked_sido]["발생장소_시군구"].unique().tolist()
            )
            picked_sg = st.selectbox(
                "시군구 선택",
                options=sg_opts,
                format_func=lambda x: f"{picked_sido} 전체" if x == "ALL" else x,
                key="mt_sg_box",
            )
        else:
            picked_sg = "ALL"
            st.selectbox(
                "시군구 선택",
                options=["시도를 먼저 선택하세요"],
                disabled=True,
                key="mt_sg_disabled",
            )

    df_region = filter_wildfire_data(
        df,
        sido=picked_sido,
        sigungus=None if picked_sg == "ALL" else [picked_sg],
    )
    df_scope = filter_wildfire_data(df_region, years=selected_years)

    if df_scope.empty:
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("선택 기간 총 발생", "0건", "데이터 없음")
        with k2:
            render_kpi_card("선택 기간 피해면적", "0.00 ha", "데이터 없음")
        with k3:
            render_kpi_card("월별 최고 피크", "-", "데이터 없음")
        with k4:
            render_kpi_card("요일별 집중 패턴", "-", "데이터 없음")
        st.info("선택한 조건에 해당하는 산불 발생 이력이 없습니다. 필터 조건을 조정하거나 초기화해 주세요.")
        st.button(
            "필터 초기화",
            key="btn_reset_mt_filters",
            on_click=_reset_monthly_trends_filters,
        )
        return

    kpis = compute_kpis(df_scope, scope_sido=picked_sido)
    m_df = get_monthly_distribution(df_scope)
    peak_m_row = m_df.sort_values(by=["발생건수", "피해면적(ha)"], ascending=False).iloc[0]
    wk = get_weekday_summary(df_scope)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card(
            "선택 기간 총 발생",
            f"{kpis['count']:,}건",
            f"건당 평균 피해 {kpis['avg_area']:,.2f} ha",
        )
    with k2:
        render_kpi_card(
            "선택 기간 피해면적",
            f"{kpis['area']:,.2f} ha",
            f"100ha 이상 대형 산불 {kpis['large_fire_count']:,}건",
            tone="error" if kpis["large_fire_count"] > 0 else "default",
        )
    with k3:
        render_kpi_card(
            "월별 최고 피크",
            f"{peak_m_row['라벨']} · {int(peak_m_row['발생건수']):,}건",
            f"봄철(2~4월) 비중 {kpis['spring_pct']:.1f}% ({kpis['spring_count']:,}건)",
            tone="warning",
        )
    with k4:
        render_kpi_card(
            "요일별 집중 패턴",
            f"주말 {wk['weekend_pct']:.1f}%",
            f"일요일 {wk['sun_count']:,}건 · 토요일 {wk['sat_count']:,}건",
            tone="sage",
        )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    col_chart, col_annual = st.columns([1.4, 1.0], gap="large")
    with col_chart:
        scope_lbl = (
            f"{picked_sido} {picked_sg}"
            if (picked_sido != "ALL" and picked_sg != "ALL")
            else ("전국" if picked_sido == "ALL" else picked_sido)
        )
        st.markdown(f"### 1–12월 월별 발생 추이 ({scope_lbl} · {year_opt})")
        y_col = "피해면적(ha)" if metric == "area" else "발생건수"
        colors = [
            (COLORS["error"] if metric == "area" else COLORS["primary"]) if is_sp else COLORS["secondary"]
            for is_sp in m_df["봄철여부"]
        ]
        fig_m = go.Figure(
            go.Bar(
                x=m_df["라벨"],
                y=m_df[y_col],
                marker_color=colors,
                text=m_df[y_col].map(lambda v: f"{v:,.1f}" if metric == "area" else f"{int(v)}"),
                textposition="outside",
                cliponaxis=False,
            )
        )
        fig_m.update_layout(
            xaxis_title="",
            yaxis_title="피해면적 (ha)" if metric == "area" else "발생건수 (건)",
        )
        st.plotly_chart(style_plotly_fig(fig_m, height=340), use_container_width=True)

    with col_annual:
        st.markdown(f"### 연도별 발생건수 vs 피해면적 ({scope_lbl})")
        ann_df = get_annual_comparison(df_region)
        max_cnt = max(int(ann_df["발생건수"].max()), 1)
        for _, row in ann_df.iterrows():
            cnt_val = int(row["발생건수"])
            area_val = float(row["피해면적(ha)"])
            avg_val = float(row["건당평균(ha)"])
            width_pct = int(round(cnt_val / max_cnt * 100)) if cnt_val > 0 else 0
            bar_color = COLORS["error"] if area_val >= 10000 else (COLORS["secondary"] if row["연도"] == 2024 else COLORS["primary"])
            st.markdown(
                f"""
                <div style="background:{COLORS['card']};border:1px solid {COLORS['outline_variant']};border-radius:10px;padding:12px 14px;margin-bottom:10px;">
                  <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span style="font-weight:700;font-size:14px;">{row['연도라벨']}</span>
                    <span class="tabular-nums" style="font-weight:600;font-size:13px;color:{bar_color};">{cnt_val:,}건 · {area_val:,.2f} ha</span>
                  </div>
                  <div style="width:100%;height:7px;background:{COLORS['surface_container']};border-radius:999px;margin:7px 0;overflow:hidden;">
                    <div style="width:{width_pct}%;height:100%;background:{bar_color};border-radius:999px;"></div>
                  </div>
                  <div class="tabular-nums" style="font-size:12px;color:{COLORS['on_surface_variant']};">건당 평균 피해면적 {avg_val:,.2f} ha</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)

    # 연도 × 월별 교차 매트릭스 테이블
    st.markdown("### 연도 × 월별 산불 발생 교차표")
    st.caption("2025년은 9월 11일까지의 데이터만 수록되어 10~12월은 미수집('-')으로 표기합니다.")
    cross_raw = get_year_month_matrix(df_region, metric=metric)
    display_cross = cross_raw.copy()
    month_cols = [f"{m}월" for m in range(1, 13)]
    for col in month_cols + ["합계"]:
        display_cross[col] = display_cross[col].apply(lambda v: _format_cross_cell(v, metric))

    # 고위험 셀 하이라이트 (Styler)
    numeric_vals = cross_raw[month_cols].values.flatten()
    valid_nums = [float(x) for x in numeric_vals if x is not None and not pd.isna(x)]
    p90 = pd.Series(valid_nums).quantile(0.85) if valid_nums else 0.0

    def _highlight_cross(row: pd.Series) -> list[str]:
        styles = [""]
        raw_row = cross_raw.loc[row.name]
        for col in month_cols:
            v = raw_row[col]
            if v is None or pd.isna(v):
                styles.append(f"color:{COLORS['outline']};")
            elif float(v) > 0 and float(v) >= p90:
                styles.append(f"background-color:{COLORS['error_container']};color:{COLORS['on_error_container']};font-weight:700;")
            else:
                styles.append("")
        styles.append(f"font-weight:700;color:{COLORS['primary']};")
        return styles

    styled_cross = display_cross.style.apply(_highlight_cross, axis=1)
    st.dataframe(styled_cross, use_container_width=True, hide_index=True)
