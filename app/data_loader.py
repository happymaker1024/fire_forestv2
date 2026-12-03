"""원천 산불통계 CSV 로드, 품질 정제 및 표준 발화 원인 분류 모듈."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_PATH = PROJECT_ROOT / "data" / "산불발생통계(20251110).csv"

SOURCE_COLUMNS: tuple[str, ...] = (
    "발생일시_년",
    "발생일시_월",
    "발생일시_일",
    "발생일시_시간",
    "발생일시_요일",
    "진화종료시간_년",
    "진화종료시간_월",
    "진화종료시간_일",
    "진화종료시간_시간",
    "발생장소_관서",
    "발생장소_시도",
    "발생장소_시군구",
    "발생장소_읍면",
    "발생장소_동리",
    "발생원인_구분",
    "발생원인_세부원인",
    "발생원인_기타",
    "피해면적_합계",
)

STANDARD_CAUSES: tuple[str, ...] = (
    "입산자 실화",
    "담뱃불 실화",
    "쓰레기 소각",
    "농산부산물·논밭두렁 소각",
    "화목보일러·난방재 취급",
    "작업장 실화",
    "주택·건축물 화재 비화",
    "성묘객 실화·방화",
    "자연적·기타 요인",
    "원인미상·조사중",
    "미분류",
)

_DETAIL_EXACT_MAP: dict[str, str] = {
    "담뱃불실화": "담뱃불 실화",
    "쓰레기소각": "쓰레기 소각",
    "농산폐기물소각": "농산부산물·논밭두렁 소각",
    "논밭두렁소각": "농산부산물·논밭두렁 소각",
    "작업장실화": "작업장 실화",
    "주택화재비화": "주택·건축물 화재 비화",
    "성묘객실화": "성묘객 실화·방화",
    "방화": "성묘객 실화·방화",
    "낙뢰": "자연적·기타 요인",
    "어린이불장난": "자연적·기타 요인",
}

_KEYWORD_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("화목보일러·난방재 취급", ("화목", "회목", "보일러", "난로", "아궁이", "재투기", "재처리")),
    ("입산자 실화", ("입산", "등산")),
    ("담뱃불 실화", ("담뱃불", "담배")),
    ("쓰레기 소각", ("쓰레기",)),
    ("농산부산물·논밭두렁 소각", ("농산", "논밭", "밭두렁", "논두렁", "영농", "비닐", "과수원")),
    ("작업장 실화", ("작업장", "용접", "예초", "그라인더", "절단", "기계", "산업현장")),
    ("주택·건축물 화재 비화", ("주택", "가옥", "건축물", "창고", "비닐하우스", "축사")),
    ("성묘객 실화·방화", ("성묘", "방화")),
    ("원인미상·조사중", ("미상", "조사중", "불명")),
    ("자연적·기타 요인", ("낙뢰", "어린이", "차량", "전기", "말벌", "불씨", "실화", "소각", "화재")),
)

_HEATING_KEYWORDS = _KEYWORD_RULES[0][1]


def classify_standard_cause(detail: str, etc: str) -> str:
    """세부원인 및 기타 자유텍스트를 10개 표준 발화 원인(또는 미분류)으로 정규화한다."""
    detail_clean = detail.strip()
    etc_clean = etc.strip()
    combined = f"{detail_clean} {etc_clean}"

    # 화목보일러·난방재 관련 키워드는 강원 예방계획 핵심 관리 대상으로 최우선 분류
    if any(kw in combined for kw in _HEATING_KEYWORDS):
        return "화목보일러·난방재 취급"

    if detail_clean and detail_clean != "기타(직접입력)":
        mapped = _DETAIL_EXACT_MAP.get(detail_clean)
        if mapped:
            return mapped

    for category, keywords in _KEYWORD_RULES[1:]:
        if any(kw in combined for kw in keywords):
            return category
    return "미분류"


def _parse_wildfire_datetimes(df: pd.DataFrame) -> pd.DataFrame:
    """발생일시·진화종료시간 파싱 및 진화소요시간(분)·이상치 플래그를 계산한다."""
    start_str = (
        df["발생일시_년"].astype(str).str.zfill(4)
        + "-"
        + df["발생일시_월"].astype(str).str.zfill(2)
        + "-"
        + df["발생일시_일"].astype(str).str.zfill(2)
        + " "
        + df["발생일시_시간"]
    )
    end_str = (
        df["진화종료시간_년"].astype(str).str.zfill(4)
        + "-"
        + df["진화종료시간_월"].astype(str).str.zfill(2)
        + "-"
        + df["진화종료시간_일"].astype(str).str.zfill(2)
        + " "
        + df["진화종료시간_시간"]
    )

    df["발생일시"] = pd.to_datetime(start_str, format="%Y-%m-%d %H:%M", errors="coerce")
    df["진화종료일시"] = pd.to_datetime(end_str, format="%Y-%m-%d %H:%M", errors="coerce")

    duration_min = (df["진화종료일시"] - df["발생일시"]).dt.total_seconds() / 60.0
    # 720시간(30일) 초과는 연도 오기재(예: 2055, 2223), 음수는 자정 롤오버 오류로 격리
    is_anomaly = duration_min.isna() | (duration_min < 0) | (duration_min > 720 * 60)
    df["진화소요시간_이상치"] = is_anomaly
    df["진화소요시간_분"] = duration_min.where(~is_anomaly)
    return df


def clean_wildfire_dataframe(raw_df: pd.DataFrame) -> pd.DataFrame:
    """원본 DataFrame을 정제하고 분석용 파생 컬럼을 추가한다."""
    df = raw_df.copy()

    # 1. 모든 문자열 컬럼 공백 제거 ('강릉 ' -> '강릉', '충남 ' -> '충남')
    for col in df.columns:
        df[col] = df[col].fillna("").astype(str).str.strip()

    # 2. 위치·원인 결측 대체
    for loc_col in ("발생장소_시군구", "발생장소_읍면", "발생장소_동리"):
        df[loc_col] = df[loc_col].replace("", "미상/관서직할")

    # 3. 수치·시간 파생 컬럼 생성
    df["피해면적_합계"] = pd.to_numeric(df["피해면적_합계"], errors="coerce").fillna(0.0)
    df["발생연도"] = pd.to_numeric(df["발생일시_년"], errors="coerce").fillna(0).astype(int)
    df["발생월"] = pd.to_numeric(df["발생일시_월"], errors="coerce").fillna(0).astype(int)
    df["발생시간대"] = (
        pd.to_numeric(df["발생일시_시간"].str.slice(0, 2), errors="coerce")
        .fillna(-1)
        .astype(int)
    )
    df["발생일자_표시"] = (
        df["발생일시_년"].str.zfill(4)
        + "-"
        + df["발생일시_월"].str.zfill(2)
        + "-"
        + df["발생일시_일"].str.zfill(2)
        + " "
        + df["발생일시_시간"]
    )

    # 4. 진화소요시간 및 이상치 플래깅
    df = _parse_wildfire_datetimes(df)

    # 5. 표준 발화 원인 정규화
    df["표준원인"] = [
        classify_standard_cause(d, e)
        for d, e in zip(df["발생원인_세부원인"], df["발생원인_기타"])
    ]
    df["대형산불여부"] = df["피해면적_합계"] >= 100.0
    return df


@st.cache_data(show_spinner=False)
def load_wildfire_source_data(csv_path: Path | str = DEFAULT_DATA_PATH) -> pd.DataFrame:
    """읽기 전용 원천 CSV를 CP949로 로드해 원본 필드값을 반환한다."""
    path = Path(csv_path)
    raw_df = pd.read_csv(path, encoding="cp949", dtype=str, keep_default_na=False)
    missing_columns = [column for column in SOURCE_COLUMNS if column not in raw_df.columns]
    extra_columns = [column for column in raw_df.columns if column not in SOURCE_COLUMNS]
    if missing_columns or extra_columns:
        raise ValueError(
            "원천 CSV 스키마가 올바르지 않습니다. "
            f"누락 컬럼: {', '.join(missing_columns) or '없음'}; "
            f"추가 컬럼: {', '.join(extra_columns) or '없음'}"
        )
    return raw_df.loc[:, list(SOURCE_COLUMNS)].copy()


@st.cache_data(show_spinner=False)
def load_wildfire_data(csv_path: Path | str = DEFAULT_DATA_PATH) -> pd.DataFrame:
    """읽기 전용 원천 CSV를 CP949로 로드해 정제된 DataFrame을 반환한다."""
    return clean_wildfire_dataframe(load_wildfire_source_data(csv_path))
