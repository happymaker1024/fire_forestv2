"""[Tab 3] 발생 이력 탐색, 시군 다중 비교 및 AI 예방계획 브리핑·내보내기 화면."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from app.ai_briefing import generate_ai_briefing, render_template_briefing
from app.analytics import (
    build_briefing_context,
    compute_kpis,
    filter_wildfire_data,
    get_sigungu_comparison_matrix,
)
from app.data_loader import STANDARD_CAUSES
from app.theme import render_badge, render_kpi_card


def _clear_selected_sigungus() -> None:
    st.session_state["he_sigungu_multi"] = []


def _reset_history_filters() -> None:
    st.session_state["he_sido_box"] = "강원"
    st.session_state["he_sigungu_multi"] = []
    st.session_state["he_years_multi"] = []
    st.session_state["he_months_multi"] = []
    st.session_state["he_causes_multi"] = []
    st.session_state["he_area_box"] = "전체"
    st.session_state["he_keyword_input"] = ""
    st.session_state.pop("he_ai_result", None)


def render_history_explorer_tab(df: pd.DataFrame) -> None:
    """다중 조건 이력 필터링, 시군 비교 매트릭스, CSV 다운로드 및 AI 브리핑 생성을 제공한다."""
    st.markdown("## 발생 이력 탐색 & 예방계획 리포트")
    st.caption(
        "시군 간 월별·원인별 발생 현황을 나란히 비교하고, 정제된 이력 CSV 및 외부 LLM 기반 지자체 예방계획 브리핑 초안을 추출합니다."
    )

    # 1. 다중 조건 필터 패널
    c1, c2, c3, c4 = st.columns([1.0, 1.5, 1.1, 1.4])
    sido_opts = ["ALL"] + sorted(df["발생장소_시도"].unique().tolist())
    default_sido_idx = sido_opts.index("강원") if "강원" in sido_opts else 0
    with c1:
        picked_sido = st.selectbox(
            "시도 선택",
            options=sido_opts,
            index=default_sido_idx,
            format_func=lambda x: "전국 전체" if x == "ALL" else x,
            key="he_sido_box",
            on_change=_clear_selected_sigungus,
        )

    sg_pool = (
        sorted(df[df["발생장소_시도"] == picked_sido]["발생장소_시군구"].unique().tolist())
        if picked_sido != "ALL"
        else sorted(df["발생장소_시군구"].unique().tolist())
    )
    with c2:
        picked_sigungus = st.multiselect(
            "시군구 다중 비교 선택",
            options=sg_pool,
            default=[],
            placeholder="비교할 시군구를 선택하세요 (예: 고성, 강릉, 양양)",
            key="he_sigungu_multi",
        )

    with c3:
        picked_years = st.multiselect(
            "발생 연도",
            options=[2025, 2024, 2023, 2022],
            default=[],
            placeholder="전체 연도",
            key="he_years_multi",
        )

    with c4:
        picked_months = st.multiselect(
            "발생 월",
            options=list(range(1, 13)),
            default=[],
            format_func=lambda m: f"{m}월",
            placeholder="전체 월 (예: 2~4월)",
            key="he_months_multi",
        )

    c5, c6, c7 = st.columns([1.8, 1.1, 1.5])
    with c5:
        picked_causes = st.multiselect(
            "표준 발화 원인",
            options=list(STANDARD_CAUSES),
            default=[],
            placeholder="전체 표준 원인 (예: 화목보일러·난방재 취급)",
            key="he_causes_multi",
        )
    with c6:
        area_opt = st.selectbox(
            "피해면적 구간",
            options=["전체", "1ha 이상", "100ha 이상 (대형)"],
            key="he_area_box",
        )
    with c7:
        keyword = st.text_input(
            "원인·지역 키워드 검색",
            placeholder="예: 보일러, 쓰레기, 입산, 고성...",
            key="he_keyword_input",
        )

    df_filtered = filter_wildfire_data(
        df,
        years=picked_years or None,
        sido=picked_sido,
        sigungus=picked_sigungus or None,
        months=picked_months or None,
        causes=picked_causes or None,
        area_filter=area_opt,
        keyword=keyword,
    )
    df_peers = None
    if picked_sido != "ALL":
        df_peers = filter_wildfire_data(
            df,
            years=picked_years or None,
            sido=picked_sido,
            months=picked_months or None,
            causes=picked_causes or None,
            area_filter=area_opt,
            keyword=keyword,
        )
        if picked_sigungus:
            df_peers = df_peers[
                ~df_peers["발생장소_시군구"].isin(picked_sigungus)
            ]

    kpis = compute_kpis(df_filtered, scope_sido=picked_sido)
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("검색 결과 건수", f"{kpis['count']:,}건", f"봄철 비중 {kpis['spring_pct']:.1f}%")
    with k2:
        render_kpi_card("선택 합계 피해면적", f"{kpis['area']:,.2f} ha", f"대형 산불 {kpis['large_fire_count']:,}건")
    with k3:
        avg_dur_txt = f"{kpis['avg_duration_min']:,.1f}분" if kpis["avg_duration_min"] > 0 else "-"
        render_kpi_card(
            "평균 진화소요시간",
            avg_dur_txt,
            f"이상치 제외 {kpis['anomaly_duration_count']:,}건 플래깅",
        )
    with k4:
        render_kpi_card(
            "최다 발화 원인",
            f"{kpis['top_cause']}",
            f"{kpis['top_cause_count']:,}건",
            tone="sage",
        )

    if df_filtered.empty:
        st.info("선택한 조건에 해당하는 산불 발생 이력이 없습니다. 필터 조건을 완화해 주세요.")
        st.button(
            "필터 초기화",
            key="btn_reset_he_filters",
            on_click=_reset_history_filters,
        )
        return

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # 2. 시군 간 월별·원인별 비교 매트릭스
    compare_targets = picked_sigungus
    if not compare_targets:
        compare_targets = (
            df_filtered["발생장소_시군구"].value_counts().head(5).index.tolist()
        )
    st.markdown(f"### 시군 월별 × 표준원인 비교 매트릭스 ({', '.join(compare_targets)})")
    st.caption("행은 발생 월과 표준 발화 원인, 열은 비교 시군별 발생건수입니다.")
    comparison_matrix = get_sigungu_comparison_matrix(df_filtered, compare_targets)
    st.dataframe(
        comparison_matrix,
        use_container_width=True,
        hide_index=True,
        height=380,
    )

    # 3. 상세 이력 테이블 & 내보내기
    st.markdown("### 상세 산불 발생 이력 (정제 데이터)")
    table_df = df_filtered[
        [
            "발생일자_표시",
            "발생장소_시도",
            "발생장소_시군구",
            "발생장소_읍면",
            "표준원인",
            "발생원인_세부원인",
            "발생원인_기타",
            "피해면적_합계",
            "진화소요시간_분",
            "진화소요시간_이상치",
        ]
    ].copy()
    table_df["진화소요시간(분)"] = table_df.apply(
        lambda r: "확인필요" if r["진화소요시간_이상치"] else f"{int(round(r['진화소요시간_분']))}분",
        axis=1,
    )
    view_cols = [
        "발생일자_표시",
        "발생장소_시도",
        "발생장소_시군구",
        "발생장소_읍면",
        "표준원인",
        "발생원인_세부원인",
        "발생원인_기타",
        "피해면적_합계",
        "진화소요시간(분)",
    ]
    st.dataframe(
        table_df[view_cols].rename(
            columns={
                "발생일자_표시": "발생일시",
                "발생장소_시도": "시도",
                "발생장소_시군구": "시군구",
                "발생장소_읍면": "읍면",
                "발생원인_세부원인": "원시세부원인",
                "발생원인_기타": "원인상세(기타)",
                "피해면적_합계": "피해면적(ha)",
            }
        ),
        use_container_width=True,
        hide_index=True,
        height=300,
    )

    scope_label = (
        f"{picked_sido if picked_sido != 'ALL' else '전국'}"
        + (f" ({', '.join(picked_sigungus)})" if picked_sigungus else "")
    )
    target_period = (
        ", ".join(f"{m}월" for m in picked_months)
        if picked_months
        else "봄철 집중 (2~4월) 및 연간"
    )
    briefing_ctx = build_briefing_context(df_filtered, scope_label, target_period, df_peers)
    template_md = render_template_briefing(briefing_ctx)

    dl1, dl2 = st.columns(2)
    with dl1:
        csv_bytes = df_filtered[
            [
                "발생일자_표시",
                "발생일시_요일",
                "발생장소_시도",
                "발생장소_시군구",
                "발생장소_읍면",
                "발생장소_동리",
                "표준원인",
                "발생원인_세부원인",
                "발생원인_기타",
                "피해면적_합계",
                "진화소요시간_분",
                "진화소요시간_이상치",
            ]
        ].to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "정제 CSV 다운로드 (UTF-8-SIG)",
            data=csv_bytes,
            file_name="산불발생통계_정제추출.csv",
            mime="text/csv",
            use_container_width=True,
            key="btn_dl_csv",
        )
    with dl2:
        st.download_button(
            "실측 요약 리포트(.md) 다운로드",
            data=template_md.encode("utf-8"),
            file_name="산불예방_요약리포트.md",
            mime="text/markdown",
            use_container_width=True,
            key="btn_dl_summary_md",
        )

    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

    # 4. 외부 LLM API 연동 AI 예방계획 브리핑 생성기 (T-09)
    st.markdown("### AI 지자체 예방계획 브리핑 초안 생성기")
    st.caption(
        "선택 지역과 목표 시기의 확정 실측 집계만 외부 LLM API(OpenAI)에 전달합니다. AI 브리핑은 목표 시기(봄철 2~4월, 가을·겨울 11~2월 또는 연간)를 우선 적용하고, 지역 비교는 동일 시도 내 통계이며 지리적 인접성을 뜻하지 않습니다. API 미연동·오류 시 표준 템플릿으로 폴백합니다."
    )

    b_col1, b_col2 = st.columns([1.5, 1.0], vertical_alignment="bottom")
    with b_col1:
        target_period_opt = st.selectbox(
            "예방계획 목표 시기",
            options=["봄철 산불조심기간 (2~4월)", "가을·겨울 난방기 (11~2월)", "연간 종합 예방계획"],
            key="he_ai_period",
        )
    with b_col2:
        gen_clicked = st.button("AI 예방계획 브리핑 생성", type="primary", use_container_width=True, key="btn_gen_ai")

    target_months = {
        "봄철 산불조심기간 (2~4월)": [2, 3, 4],
        "가을·겨울 난방기 (11~2월)": [11, 12, 1, 2],
        "연간 종합 예방계획": None,
    }[target_period_opt]
    ai_scope = filter_wildfire_data(
        df,
        years=picked_years or None,
        sido=picked_sido,
        sigungus=picked_sigungus or None,
        months=target_months,
        causes=picked_causes or None,
        area_filter=area_opt,
        keyword=keyword,
    )
    ai_peers = None
    if picked_sido != "ALL":
        ai_peers = filter_wildfire_data(
            df,
            years=picked_years or None,
            sido=picked_sido,
            months=target_months,
            causes=picked_causes or None,
            area_filter=area_opt,
            keyword=keyword,
        )
        if picked_sigungus:
            ai_peers = ai_peers[
                ~ai_peers["발생장소_시군구"].isin(picked_sigungus)
            ]
    ctx_ai = build_briefing_context(ai_scope, scope_label, target_period_opt, ai_peers)

    if gen_clicked:
        with st.spinner("실측 통계 기반 AI 예방계획 브리핑을 생성하고 있습니다..."):
            md_text, mode, notice = generate_ai_briefing(ctx_ai)
        st.session_state["he_ai_result"] = {
            "md": md_text,
            "mode": mode,
            "notice": notice,
            "context": ctx_ai,
        }

    ai_res = st.session_state.get("he_ai_result")
    if ai_res and ai_res.get("context") != ctx_ai:
        st.session_state.pop("he_ai_result", None)
        ai_res = None
    if ai_res:
        badge_tone = "sage" if ai_res["mode"] == "llm" else "warning"
        badge_txt = "OpenAI API 연동" if ai_res["mode"] == "llm" else "표준 템플릿 폴백"
        st.markdown(render_badge(badge_txt, badge_tone), unsafe_allow_html=True)
        if ai_res["mode"] == "llm":
            st.success(ai_res["notice"])
        else:
            st.warning(ai_res["notice"])
        st.markdown(ai_res["md"])
        st.download_button(
            "AI 브리핑 초안(.md) 다운로드",
            data=ai_res["md"].encode("utf-8"),
            file_name="AI_산불예방계획_브리핑.md",
            mime="text/markdown",
            key="btn_dl_ai_md",
        )
