"""사용자 CSV의 스키마 검증, 세션 데이터 병합 및 결과물 생성."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Literal

import pandas as pd

from app.data_loader import SOURCE_COLUMNS, clean_wildfire_dataframe

UpdateMode = Literal["append", "replace"]

ACTIVE_CLEAN_DATA_KEY = "wildfire_active_clean_dataframe"
ACTIVE_SOURCE_DATA_KEY = "wildfire_active_source_dataframe"
LAST_UPDATE_KEY = "wildfire_last_data_update"
LAST_UPLOAD_NAME_KEY = "wildfire_last_upload_name"

_MODE_LABELS: dict[UpdateMode, str] = {
    "append": "신규 데이터 추가",
    "replace": "전체 갱신본 교체",
}


@dataclass(frozen=True)
class DataUpdateResult:
    source_dataframe: pd.DataFrame
    cleaned_dataframe: pd.DataFrame
    mode: UpdateMode
    uploaded_rows: int
    duplicate_rows_removed: int
    previous_rows: int


def read_uploaded_wildfire_csv(csv_bytes: bytes) -> pd.DataFrame:
    """UTF-8-SIG 또는 CP949 CSV를 읽고 원천 스키마를 확인한다."""
    if not csv_bytes:
        raise ValueError("업로드한 CSV 파일이 비어 있습니다.")

    raw_df: pd.DataFrame | None = None
    for encoding in ("utf-8-sig", "cp949"):
        try:
            raw_df = pd.read_csv(
                BytesIO(csv_bytes),
                encoding=encoding,
                dtype=str,
                keep_default_na=False,
            )
            break
        except UnicodeDecodeError:
            continue
        except (pd.errors.EmptyDataError, pd.errors.ParserError) as error:
            raise ValueError(f"CSV 파일을 읽을 수 없습니다: {error}") from error

    if raw_df is None:
        raise ValueError("CSV 인코딩은 UTF-8-SIG 또는 CP949여야 합니다.")

    duplicated_columns = raw_df.columns[raw_df.columns.duplicated()].tolist()
    missing_columns = [column for column in SOURCE_COLUMNS if column not in raw_df.columns]
    extra_columns = [column for column in raw_df.columns if column not in SOURCE_COLUMNS]
    if missing_columns or extra_columns or duplicated_columns:
        details: list[str] = []
        if missing_columns:
            details.append(f"누락 컬럼: {', '.join(missing_columns)}")
        if extra_columns:
            details.append(f"추가 컬럼: {', '.join(extra_columns)}")
        if duplicated_columns:
            details.append(f"중복 컬럼: {', '.join(duplicated_columns)}")
        raise ValueError(
            "원천과 동일한 18개 컬럼이 필요합니다. " + "; ".join(details)
        )
    if raw_df.empty:
        raise ValueError("CSV에 데이터 행이 없습니다.")

    raw_df = raw_df.loc[:, list(SOURCE_COLUMNS)].copy()
    _validate_uploaded_values(raw_df)
    return raw_df


def _validate_uploaded_values(raw_df: pd.DataFrame) -> None:
    event_datetime = pd.to_datetime(
        raw_df["발생일시_년"].str.strip().str.zfill(4)
        + "-"
        + raw_df["발생일시_월"].str.strip().str.zfill(2)
        + "-"
        + raw_df["발생일시_일"].str.strip().str.zfill(2)
        + " "
        + raw_df["발생일시_시간"].str.strip(),
        format="%Y-%m-%d %H:%M",
        errors="coerce",
    )
    invalid_dates = event_datetime.isna()
    if invalid_dates.any():
        rows = (raw_df.index[invalid_dates] + 2).tolist()[:5]
        raise ValueError(
            "발생일시의 년·월·일·시간을 확인해 주세요. "
            f"오류 행(헤더 포함): {', '.join(map(str, rows))}"
        )

    damage_area = pd.to_numeric(raw_df["피해면적_합계"].str.strip(), errors="coerce")
    invalid_areas = damage_area.isna() | (damage_area < 0)
    if invalid_areas.any():
        rows = (raw_df.index[invalid_areas] + 2).tolist()[:5]
        raise ValueError(
            "피해면적_합계는 0 이상의 숫자여야 합니다. "
            f"오류 행(헤더 포함): {', '.join(map(str, rows))}"
        )


def process_wildfire_data_update(
    current_source_dataframe: pd.DataFrame,
    uploaded_csv: bytes,
    mode: UpdateMode,
) -> DataUpdateResult:
    """유효한 업로드를 추가 또는 전체 교체하고 분석용 데이터를 만든다."""
    if mode not in ("append", "replace"):
        raise ValueError(f"지원하지 않는 데이터 업데이트 방식입니다: {mode}")

    missing_columns = [
        column for column in SOURCE_COLUMNS if column not in current_source_dataframe.columns
    ]
    if missing_columns:
        raise ValueError(
            "현재 데이터에 원천 컬럼이 없습니다: " + ", ".join(missing_columns)
        )

    current_raw = current_source_dataframe.loc[:, list(SOURCE_COLUMNS)].copy()
    uploaded_raw = read_uploaded_wildfire_csv(uploaded_csv)
    uploaded_rows = len(uploaded_raw)

    unique_upload = uploaded_raw.drop_duplicates(
        subset=list(SOURCE_COLUMNS), keep="first"
    )
    duplicate_rows_removed = uploaded_rows - len(unique_upload)

    if mode == "append":
        current_keys = set(current_raw.itertuples(index=False, name=None))
        new_rows = [
            row
            for row in unique_upload.itertuples(index=False, name=None)
            if row not in current_keys
        ]
        duplicate_rows_removed += len(unique_upload) - len(new_rows)
        incoming = pd.DataFrame(new_rows, columns=SOURCE_COLUMNS)
        result_raw = pd.concat([current_raw, incoming], ignore_index=True)
    else:
        result_raw = unique_upload.reset_index(drop=True)

    result_raw = result_raw.loc[:, list(SOURCE_COLUMNS)].reset_index(drop=True)
    return DataUpdateResult(
        source_dataframe=result_raw,
        cleaned_dataframe=clean_wildfire_dataframe(result_raw),
        mode=mode,
        uploaded_rows=uploaded_rows,
        duplicate_rows_removed=duplicate_rows_removed,
        previous_rows=len(current_raw),
    )


def build_data_update_report(
    result: DataUpdateResult,
    upload_name: str,
) -> str:
    """Markdown 품질 요약을 만든다."""
    years = pd.to_numeric(
        result.source_dataframe["발생일시_년"], errors="coerce"
    ).dropna()
    damage_area = pd.to_numeric(
        result.source_dataframe["피해면적_합계"], errors="coerce"
    ).sum()
    year_range = (
        f"{int(years.min())}–{int(years.max())}년"
        if not years.empty
        else "확인 불가"
    )
    safe_upload_name = Path(upload_name).name.replace("`", "'")

    return "\n".join(
        [
            "# 산불 통계 데이터 품질 리포트",
            "",
            f"- 업로드 파일: `{safe_upload_name}`",
            f"- 적용 방식: {_MODE_LABELS[result.mode]}",
            f"- 업로드 행 수: {result.uploaded_rows:,}건",
            f"- 적용 전 행 수: {result.previous_rows:,}건",
            f"- 완전 일치 중복 제외: {result.duplicate_rows_removed:,}건",
            f"- 최종 통합 행 수: {len(result.source_dataframe):,}건",
            f"- 발생 연도 범위: {year_range}",
            f"- 총 피해면적: {damage_area:,.2f} ha",
            "",
            "## 품질 및 저장 정책",
            "",
            "- 원천 18개 컬럼, 발생일시 및 0 이상 피해면적 검증을 통과했습니다.",
            "- 모든 원본 컬럼 값이 완전히 같은 업로드 행만 중복으로 제외했습니다.",
            "- 이 데이터는 현재 Streamlit 세션에서만 사용되며 서버 파일로 저장되지 않습니다.",
            "- `data/산불발생통계(20251110).csv` 원천 파일은 수정하지 않았습니다.",
        ]
    )


def build_wildfire_csv_download(result: DataUpdateResult) -> bytes:
    """최종 통합 원천 컬럼을 Excel 호환 UTF-8-SIG CSV 바이트로 반환한다."""
    csv_text = result.source_dataframe.loc[:, list(SOURCE_COLUMNS)].to_csv(index=False)
    return csv_text.encode("utf-8-sig")
