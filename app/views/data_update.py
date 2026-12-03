"""사용자 산불 통계 CSV 업데이트 및 결과물 다운로드 화면."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from app.data_update import (
    ACTIVE_CLEAN_DATA_KEY,
    ACTIVE_SOURCE_DATA_KEY,
    LAST_UPDATE_KEY,
    LAST_UPLOAD_NAME_KEY,
    DataUpdateResult,
    UpdateMode,
    build_data_update_report,
    build_wildfire_csv_download,
    process_wildfire_data_update,
)


def render_data_update_tab(current_source_dataframe: pd.DataFrame) -> None:
    st.header("데이터 업데이트·통합 내보내기")
    st.caption(
        "동일한 18개 원천 컬럼의 CSV를 검증해 현재 세션의 분석 데이터에 반영합니다. "
        "읽기 전용 원천 파일은 변경하지 않습니다."
    )

    mode_label = st.radio(
        "업로드 방식",
        ("신규 연도 데이터 추가", "전체 갱신본 교체"),
        horizontal=True,
        key="du_mode",
    )
    uploaded_file = st.file_uploader(
        "산불 발생 통계 CSV",
        type=["csv"],
        help="UTF-8-SIG 또는 CP949 인코딩, 원천과 동일한 18개 컬럼이 필요합니다.",
        key="du_file",
    )

    if st.button(
        "업로드 검증 및 적용",
        type="primary",
        disabled=uploaded_file is None,
        key="du_apply",
    ):
        if uploaded_file is None:
            st.error("먼저 CSV 파일을 선택해 주세요.")
        else:
            mode: UpdateMode = (
                "append" if mode_label == "신규 연도 데이터 추가" else "replace"
            )
            try:
                result = process_wildfire_data_update(
                    current_source_dataframe,
                    uploaded_file.getvalue(),
                    mode,
                )
            except ValueError as error:
                st.error(str(error))
            else:
                st.session_state[ACTIVE_SOURCE_DATA_KEY] = result.source_dataframe
                st.session_state[ACTIVE_CLEAN_DATA_KEY] = result.cleaned_dataframe
                st.session_state[LAST_UPDATE_KEY] = result
                st.session_state[LAST_UPLOAD_NAME_KEY] = uploaded_file.name
                st.rerun()

    last_result = st.session_state.get(LAST_UPDATE_KEY)
    if isinstance(last_result, DataUpdateResult):
        upload_name = str(st.session_state.get(LAST_UPLOAD_NAME_KEY, "업로드 파일"))
        report = build_data_update_report(last_result, upload_name)
        csv_payload = build_wildfire_csv_download(last_result)
        final_rows = len(last_result.source_dataframe)
        year_values = pd.to_numeric(
            last_result.source_dataframe["발생일시_년"], errors="coerce"
        ).dropna()
        year_range = (
            f"{int(year_values.min())}–{int(year_values.max())}"
            if not year_values.empty
            else "확인 불가"
        )
        total_area = pd.to_numeric(
            last_result.source_dataframe["피해면적_합계"], errors="coerce"
        ).sum()

        st.success("업로드 데이터가 현재 세션의 모든 분석 탭에 반영되었습니다.")
        metrics = st.columns(4)
        metrics[0].metric("최종 행 수", f"{final_rows:,}건")
        metrics[1].metric("중복 제외", f"{last_result.duplicate_rows_removed:,}건")
        metrics[2].metric("발생 연도", year_range)
        metrics[3].metric("총 피해면적", f"{total_area:,.2f} ha")
        st.caption(
            f"적용 방식: {'신규 데이터 추가' if last_result.mode == 'append' else '전체 갱신본 교체'} · "
            f"업로드 {last_result.uploaded_rows:,}건 · 적용 전 {last_result.previous_rows:,}건"
        )

        downloads = st.columns(2)
        downloads[0].download_button(
            "최종 통합 CSV 다운로드",
            data=csv_payload,
            file_name="산불통계_최종통합.csv",
            mime="text/csv",
            key="du_download_csv",
        )
        downloads[1].download_button(
            "품질 리포트 다운로드",
            data=report.encode("utf-8"),
            file_name="산불통계_품질리포트.md",
            mime="text/markdown",
            key="du_download_report",
        )
        with st.expander("품질 리포트 미리보기"):
            st.markdown(report)

    st.divider()
    st.caption(f"현재 분석 데이터: {len(current_source_dataframe):,}건")
    if st.button("원천 데이터로 되돌리기", key="du_reset"):
        st.session_state.pop(ACTIVE_SOURCE_DATA_KEY, None)
        st.session_state.pop(ACTIVE_CLEAN_DATA_KEY, None)
        st.session_state.pop(LAST_UPDATE_KEY, None)
        st.session_state.pop(LAST_UPLOAD_NAME_KEY, None)
        st.rerun()

    st.caption(
        "완전히 같은 원본 18개 필드의 행만 중복으로 제외합니다. "
        "추가 모드의 변경 사항은 앱을 재시작하면 초기화됩니다."
    )
