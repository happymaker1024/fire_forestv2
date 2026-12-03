"""[Tab 4] 기상 시나리오 기반 위험도 시뮬레이터·경보 화면 (ui2.html 연계 · P1)."""

from __future__ import annotations

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.theme import COLORS, render_badge, render_kpi_card, style_plotly_fig


def _compute_simulated_risk(
    df: pd.DataFrame,
    target_month: int,
    humidity_pct: int,
    wind_ms: float,
    sido_scope: str,
) -> pd.DataFrame:
    """과거 동일 월 이력 가중치와 가상 기상 조건을 결합해 시군구별 모의 위험지수를 계산한다."""
    base = df if sido_scope == "ALL" else df[df["발생장소_시도"] == sido_scope]
    month_df = base[base["발생월"] == target_month]

    # 동일 월 이력이 적으면 해당 권역 전체 상위 시군구를 기반으로 보정
    target_source = month_df if not month_df.empty else base
    grouped = (
        target_source.groupby(["발생장소_시도", "발생장소_시군구"], as_index=False)
        .agg(
            발생건수=("피해면적_합계", "count"),
            피해면적=("피해면적_합계", "sum"),
            주요원인=("표준원인", lambda s: s.value_counts().index[0]),
        )
    )
    if grouped.empty:
        return grouped

    grouped["시군구명"] = grouped["발생장소_시도"] + " " + grouped["발생장소_시군구"]
    max_cnt = max(float(grouped["발생건수"].max()), 1.0)
    max_area = max(float(grouped["피해면적"].max()), 1.0)

    # 기상 건조도·풍속 점수 (습도 낮고 풍속 높을수록 상승)
    dryness_pts = max(0.0, (65.0 - humidity_pct) * 0.75)
    wind_pts = min(30.0, wind_ms * 1.45)
    weather_score = min(62.0, dryness_pts + wind_pts)

    hist_score = (
        (grouped["발생건수"] / max_cnt) * 24.0
        + ((grouped["피해면적"] / max_area) ** 0.35) * 14.0
    )
    grouped["과거이력점수"] = hist_score
    grouped["건조도점수"] = dryness_pts
    grouped["풍속점수"] = wind_pts
    grouped["기상점수"] = weather_score
    raw_score = (weather_score + hist_score).clip(15.0, 99.0).round(0).astype(int)
    grouped["위험지수"] = raw_score

    def _level(score: int) -> str:
        if score >= 86:
            return "심각"
        if score >= 70:
            return "경계"
        if score >= 55:
            return "주의"
        return "관심"

    grouped["경보단계"] = grouped["위험지수"].apply(_level)
    return grouped.sort_values(by=["위험지수", "피해면적"], ascending=[False, False]).reset_index(
        drop=True
    )


def _action_guidance(cause: str, level: str) -> str:
    if "화목" in cause or "주택" in cause:
        return "산림 인접 화목보일러·아궁이 재처리 용기 점검 및 주택화재 비화 취약가구 방문 계도"
    if "소각" in cause:
        return "농산부산물·쓰레기 불법 소각 전면 단속 및 파쇄 지원반 전진 배치"
    if "작업" in cause:
        return "산림 인접 예초기·용접 불티 작업 일시 중지 권고 및 방화선 점검"
    if level == "심각":
        return "입산 통제 및 등산로 화기 소지 단속, 진화 헬기·감시 인력 최우선 전진 배치"
    return "12–15시 취약 시간대 등산로 입구 계도 순찰 및 마을 방송 실시"


def render_risk_simulator_tab(df: pd.DataFrame) -> None:
    """실시간 API 미연동 환경을 고려한 과거 이력+가상 기상 조건 시뮬레이터를 렌더링한다."""
    st.markdown(
        f"{render_badge('시뮬레이션 모드 · 가상 기상 조건 입력 (실시간 기상 API 미연동)', 'warning')} "
        f"{render_badge('Phase 2에서 기상청·산림청 실시간 API 연결 예정', 'default')}",
        unsafe_allow_html=True,
    )
    st.markdown("## 위험도 시뮬레이터 및 선제 경보 모형")
    st.caption(
        "과거 동일 월 산불 발생 이력(2022–2025)에 가상 기상 조건(실효습도·순간풍속)을 결합해 시군구별 모의 위험지수와 경보 단계를 시뮬레이션합니다."
    )

    c1, c2, c3, c4, c5 = st.columns([1.0, 1.0, 1.2, 1.2, 1.3])
    with c1:
        target_month = st.selectbox(
            "목표 월",
            options=list(range(1, 13)),
            index=2,
            format_func=lambda m: f"{m}월",
            key="rs_month_box",
        )
    with c2:
        sido_opts = ["ALL", "강원"] + sorted(
            [s for s in df["발생장소_시도"].unique().tolist() if s != "강원"]
        )
        sido_scope = st.selectbox(
            "관측 권역",
            options=sido_opts,
            index=1,
            format_func=lambda x: "전국 전체" if x == "ALL" else x,
            key="rs_sido_box",
        )
    with c3:
        humidity = st.slider("가상 실효습도 (%)", min_value=15, max_value=70, value=26, key="rs_hum")
    with c4:
        wind = st.slider("가상 순간풍속 (m/s)", min_value=1.0, max_value=25.0, value=14.2, step=0.5, key="rs_wind")
    with c5:
        alert_filter = st.selectbox(
            "경보 단계 필터",
            options=["전체 관측 지역", "심각 (86점+)", "경계 (70–85점)", "주의 (55–69점)"],
            key="rs_alert_box",
        )

    sim_df = _compute_simulated_risk(df, target_month, humidity, wind, sido_scope)
    if sim_df.empty:
        st.info("시뮬레이션할 과거 이력 데이터가 없습니다.")
        return

    if alert_filter.startswith("심각"):
        filtered_sim = sim_df[sim_df["경보단계"] == "심각"]
    elif alert_filter.startswith("경계"):
        filtered_sim = sim_df[sim_df["경보단계"] == "경계"]
    elif alert_filter.startswith("주의"):
        filtered_sim = sim_df[sim_df["경보단계"] == "주의"]
    else:
        filtered_sim = sim_df

    scenario_signature = (target_month, humidity, wind, sido_scope, alert_filter)
    if st.session_state.get("rs_scenario_signature") != scenario_signature:
        st.session_state.pop("rs_risk_table", None)
        st.session_state["rs_scenario_signature"] = scenario_signature

    avg_score = float(sim_df["위험지수"].mean())
    sev_cnt = int((sim_df["경보단계"] == "심각").sum())
    warn_cnt = int((sim_df["경보단계"] == "경계").sum())
    top_row = sim_df.iloc[0]

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("권역 평균 모의 위험지수", f"{avg_score:.1f} / 100", f"실효습도 {humidity}% · 풍속 {wind:.1f} m/s", tone="warning")
    with k2:
        render_kpi_card("심각·경계 발령 지역", f"{sev_cnt + warn_cnt}개 시군구", f"심각 {sev_cnt}곳 · 경계 {warn_cnt}곳", tone="error")
    with k3:
        render_kpi_card("고위험 예측 시간대", "12:00–15:00", "과거 산불 52.9% 집중 · 14시 피크")
    with k4:
        render_kpi_card("최우선 경보 지역", str(top_row["시군구명"]), f"모의 {int(top_row['위험지수'])}점 ({top_row['경보단계']})", tone="error")

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    col_tbl, col_ins = st.columns([1.25, 1.0], gap="large")
    with col_tbl:
        st.markdown(f"### 시군구별 모의 위험도 현황 ({len(filtered_sim)}개)")
        if filtered_sim.empty:
            st.info("선택한 경보 단계에 해당하는 시군구가 없습니다.")
            return
        st.caption("표에서 행을 선택하면 우측 인스펙터의 위험 요인과 대응 지침이 갱신됩니다.")
        table_df = filtered_sim[
            ["시군구명", "위험지수", "경보단계", "발생건수", "피해면적", "주요원인"]
        ].reset_index(drop=True).rename(
                columns={"발생건수": f"{target_month}월이력(건)", "피해면적": "피해면적(ha)"}
            )
        selection = st.dataframe(
            table_df,
            use_container_width=True,
            hide_index=True,
            height=380,
            on_select="rerun",
            selection_mode="single-row",
            selection_default={"selection": {"rows": [0]}},
            key="rs_risk_table",
            alt="시군구별 모의 위험도 전체 목록",
            column_config={
                "피해면적(ha)": st.column_config.NumberColumn("피해면적 (ha)", format="%.2f"),
            },
        )
        selected_rows = selection.selection.rows
        selected_position = int(selected_rows[0]) if selected_rows else 0
        sel = filtered_sim.iloc[selected_position]
        selected_name = str(sel["시군구명"])

    with col_ins:
        tone = "error" if sel["경보단계"] == "심각" else ("warning" if sel["경보단계"] == "경계" else "default")

        st.markdown(
            f"""
            <div class="sb-section-panel">
              <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
                <span class="sb-headline" style="font-size:18px;font-weight:700;">{html.escape(str(sel['시군구명']))}</span>
                {render_badge(f"{sel['경보단계']} · {int(sel['위험지수'])}점", tone)}
              </div>
              <div style="font-size:13px;color:{COLORS['on_surface_variant']};margin-bottom:8px;">
                <b>과거 {target_month}월 주요 발화 원인:</b> {html.escape(str(sel['주요원인']))} ({int(sel['발생건수'])}건 / {float(sel['피해면적']):,.2f} ha)
              </div>
              <div style="font-size:13px;background:{COLORS['surface_low']};padding:10px 12px;border-radius:8px;">
                <b>권고 예방 조치:</b> {html.escape(_action_guidance(str(sel['주요원인']), str(sel['경보단계'])))}
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("#### 위험 산출 요인 분해")
        factor_history, factor_humidity, factor_wind = st.columns(3)
        with factor_history:
            st.metric("과거 동일 월 이력", f"{float(sel['과거이력점수']):.1f} / 38점")
        with factor_humidity:
            st.metric(
                "습도 건조도 가중치",
                f"{float(sel['건조도점수']):.1f}점",
                f"실효습도 {humidity}%",
            )
        with factor_wind:
            st.metric(
                "풍속 가중치",
                f"{float(sel['풍속점수']):.1f}점",
                f"순간풍속 {wind:.1f} m/s",
            )
        st.caption(
            f"기상 가중치 합계 {float(sel['기상점수']):.1f}점 / 62점 · "
            f"모의 위험지수 {int(sel['위험지수'])}점"
        )

        # 향후 12시간(09시~20시) 오후 14시 피크 모의 곡선
        hours_lbl = [f"{h:02d}시" for h in range(9, 21)]
        base_s = int(sel["위험지수"])
        offsets = [-14, -10, -5, 0, +3, +5, +3, -2, -7, -12, -16, -19]
        curve_vals = [max(10, min(99, base_s + off)) for off in offsets]
        c_colors = [
            COLORS["error"] if v >= 86 else (COLORS["primary"] if v >= 70 else COLORS["outline_variant"])
            for v in curve_vals
        ]
        fig_c = go.Figure(go.Bar(x=hours_lbl, y=curve_vals, marker_color=c_colors))
        fig_c.update_layout(title="시간대별 모의 위험지수 추이 (14시 피크 반영)", yaxis_range=[0, 105], xaxis_title="", yaxis_title="지수")
        st.plotly_chart(style_plotly_fig(fig_c, height=230), use_container_width=True)

        b1, b2 = st.columns(2)
        with b1:
            if st.button("모의 경보 발령 테스트", type="primary", use_container_width=True, key="btn_sim_alert"):
                st.success(f"[시뮬레이션] {selected_name} 방재 상황실 긴급 경보 발령 모의 전송 완료")
        with b2:
            if st.button("모의 순찰 배치 요청", use_container_width=True, key="btn_sim_patrol"):
                st.info(f"[시뮬레이션] {selected_name} 취약 시간대(12–15시) 감시 순찰 배치 모의 등록 완료")
