"""산불발생통계 다축 집계, 교차표 및 예방 우선순위 산출 모듈."""

from __future__ import annotations

from typing import Any

import pandas as pd

MONTH_LABELS: list[str] = [f"{m}월" for m in range(1, 13)]
WEEKDAY_ORDER: tuple[str, ...] = ("월", "화", "수", "목", "금", "토", "일")
SPRING_MONTHS: tuple[int, ...] = (2, 3, 4)
PEAK_HOURS: tuple[int, ...] = (12, 13, 14, 15)


def filter_wildfire_data(
    df: pd.DataFrame,
    years: list[int] | None = None,
    sido: str | None = None,
    sigungus: list[str] | None = None,
    months: list[int] | None = None,
    causes: list[str] | None = None,
    area_filter: str = "전체",
    keyword: str = "",
) -> pd.DataFrame:
    """다양한 대시보드 필터 조건을 적용한 부분 DataFrame을 반환한다."""
    filtered = df
    if years:
        filtered = filtered[filtered["발생연도"].isin(years)]
    if sido and sido != "ALL":
        filtered = filtered[filtered["발생장소_시도"] == sido]
    if sigungus:
        filtered = filtered[filtered["발생장소_시군구"].isin(sigungus)]
    if months:
        filtered = filtered[filtered["발생월"].isin(months)]
    if causes:
        filtered = filtered[filtered["표준원인"].isin(causes)]
    if area_filter == "1ha 이상":
        filtered = filtered[filtered["피해면적_합계"] >= 1.0]
    elif area_filter == "100ha 이상 (대형)":
        filtered = filtered[filtered["피해면적_합계"] >= 100.0]

    kw = keyword.strip()
    if kw:
        mask = (
            filtered["발생원인_기타"].str.contains(kw, case=False, na=False)
            | filtered["발생원인_세부원인"].str.contains(kw, case=False, na=False)
            | filtered["발생장소_읍면"].str.contains(kw, case=False, na=False)
            | filtered["발생장소_동리"].str.contains(kw, case=False, na=False)
        )
        filtered = filtered[mask]
    return filtered


def compute_kpis(df: pd.DataFrame, scope_sido: str | None = None) -> dict[str, Any]:
    """선택된 범위의 핵심 KPI 지표를 계산한다. 빈 DataFrame 입력도 안전하게 처리한다."""
    total_count = int(len(df))
    if total_count == 0:
        return {
            "count": 0,
            "area": 0.0,
            "avg_area": 0.0,
            "spring_count": 0,
            "spring_pct": 0.0,
            "peak_hour": None,
            "peak_hour_count": 0,
            "peak_window_count": 0,
            "peak_window_pct": 0.0,
            "top_region": "-",
            "top_region_count": 0,
            "top_region_sub": "데이터 없음",
            "top_area_region": "-",
            "top_area_val": 0.0,
            "top_area_pct": 0.0,
            "top_cause": "-",
            "top_cause_count": 0,
            "large_fire_count": 0,
            "avg_duration_min": 0.0,
            "anomaly_duration_count": 0,
        }

    total_area = float(df["피해면적_합계"].sum())
    spring_count = int(df["발생월"].isin(SPRING_MONTHS).sum())
    peak_window_count = int(df["발생시간대"].isin(PEAK_HOURS).sum())

    valid_hours = df[df["발생시간대"] >= 0]["발생시간대"].value_counts()
    peak_hour = int(valid_hours.index[0]) if not valid_hours.empty else None
    peak_hour_count = int(valid_hours.iloc[0]) if not valid_hours.empty else 0

    group_col = "발생장소_시군구" if (scope_sido and scope_sido != "ALL") else "발생장소_시도"
    region_counts = df[group_col].value_counts()
    top_region = str(region_counts.index[0])
    top_region_count = int(region_counts.iloc[0])

    if group_col == "발생장소_시도":
        sub_counts = (
            df[df["발생장소_시도"] == top_region]["발생장소_시군구"]
            .value_counts()
            .head(3)
        )
        top_region_sub = " · ".join(f"{k}({int(v)})" for k, v in sub_counts.items())
    else:
        top3 = region_counts.head(3)
        top_region_sub = " · ".join(f"{k}({int(v)})" for k, v in top3.items())

    region_areas = df.groupby(group_col)["피해면적_합계"].sum().sort_values(ascending=False)
    top_area_region = str(region_areas.index[0])
    top_area_val = float(region_areas.iloc[0])
    top_area_pct = (top_area_val / total_area * 100.0) if total_area > 0 else 0.0

    cause_counts = df["표준원인"].value_counts()
    top_cause = str(cause_counts.index[0])
    top_cause_count = int(cause_counts.iloc[0])

    valid_dur = df.loc[~df["진화소요시간_이상치"], "진화소요시간_분"]
    avg_dur = float(valid_dur.mean()) if not valid_dur.empty else 0.0

    return {
        "count": total_count,
        "area": round(total_area, 2),
        "avg_area": round(total_area / total_count, 2),
        "spring_count": spring_count,
        "spring_pct": round(spring_count / total_count * 100.0, 1),
        "peak_hour": peak_hour,
        "peak_hour_count": peak_hour_count,
        "peak_window_count": peak_window_count,
        "peak_window_pct": round(peak_window_count / total_count * 100.0, 1),
        "top_region": top_region,
        "top_region_count": top_region_count,
        "top_region_sub": top_region_sub,
        "top_area_region": top_area_region,
        "top_area_val": round(top_area_val, 2),
        "top_area_pct": round(top_area_pct, 1),
        "top_cause": top_cause,
        "top_cause_count": top_cause_count,
        "large_fire_count": int(df["대형산불여부"].sum()),
        "avg_duration_min": round(avg_dur, 1),
        "anomaly_duration_count": int(df["진화소요시간_이상치"].sum()),
    }


def get_region_matrix(
    df: pd.DataFrame,
    level: str = "sido",
    metric: str = "count",
) -> pd.DataFrame:
    """시도 또는 시군구별 발생건수·피해면적·주요 원인 매트릭스를 반환한다."""
    cols = ["지역", "발생건수", "피해면적(ha)", "건당평균(ha)", "주요발화원인", "비중(%)"]
    if df.empty:
        return pd.DataFrame(columns=cols)

    group_col = "발생장소_시군구" if level == "sigungu" else "발생장소_시도"
    grouped = (
        df.groupby(group_col, as_index=False)
        .agg(
            발생건수=("피해면적_합계", "count"),
            피해면적=("피해면적_합계", "sum"),
            주요발화원인=("표준원인", lambda s: s.value_counts().index[0]),
        )
        .rename(columns={group_col: "지역", "피해면적": "피해면적(ha)"})
    )
    grouped["피해면적(ha)"] = grouped["피해면적(ha)"].round(2)
    grouped["건당평균(ha)"] = (grouped["피해면적(ha)"] / grouped["발생건수"]).round(2)

    sort_col = "피해면적(ha)" if metric == "area" else "발생건수"
    total_val = float(grouped[sort_col].sum())
    grouped["비중(%)"] = (
        (grouped[sort_col] / total_val * 100.0).round(1) if total_val > 0 else 0.0
    )
    return grouped.sort_values(by=[sort_col, "발생건수"], ascending=[False, False]).reset_index(
        drop=True
    )


def get_top_sigungus(df: pd.DataFrame, n: int = 5, metric: str = "count") -> pd.DataFrame:
    """시군구 단위 상위 N개 지역을 반환한다."""
    if df.empty:
        return pd.DataFrame(columns=["시도", "시군구", "라벨", "발생건수", "피해면적(ha)"])

    grouped = (
        df.groupby(["발생장소_시도", "발생장소_시군구"], as_index=False)
        .agg(발생건수=("피해면적_합계", "count"), 피해면적=("피해면적_합계", "sum"))
        .rename(columns={"발생장소_시도": "시도", "발생장소_시군구": "시군구", "피해면적": "피해면적(ha)"})
    )
    grouped["피해면적(ha)"] = grouped["피해면적(ha)"].round(2)
    grouped["라벨"] = grouped["시도"] + " " + grouped["시군구"]
    sort_col = "피해면적(ha)" if metric == "area" else "발생건수"
    return grouped.sort_values(by=[sort_col, "발생건수"], ascending=[False, False]).head(n).reset_index(
        drop=True
    )


def get_cause_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """표준 발화 원인별 발생건수·피해면적·비율을 반환한다."""
    if df.empty:
        return pd.DataFrame(columns=["표준원인", "발생건수", "피해면적(ha)", "비율(%)"])

    total = len(df)
    grouped = (
        df.groupby("표준원인", as_index=False)
        .agg(발생건수=("피해면적_합계", "count"), 피해면적=("피해면적_합계", "sum"))
        .rename(columns={"피해면적": "피해면적(ha)"})
    )
    grouped["피해면적(ha)"] = grouped["피해면적(ha)"].round(2)
    grouped["비율(%)"] = (grouped["발생건수"] / total * 100.0).round(1)
    return grouped.sort_values(by=["발생건수", "피해면적(ha)"], ascending=[False, False]).reset_index(
        drop=True
    )


def get_hourly_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """00~23시 전체 시간대별 발생건수·피해면적을 반환한다."""
    hours = list(range(24))
    if df.empty:
        return pd.DataFrame({"시간대": hours, "라벨": [f"{h:02d}시" for h in hours], "발생건수": [0] * 24, "피해면적(ha)": [0.0] * 24})

    valid = df[df["발생시간대"].between(0, 23)]
    grouped = valid.groupby("발생시간대").agg(
        발생건수=("피해면적_합계", "count"),
        피해면적=("피해면적_합계", "sum"),
    )
    rows = []
    for h in hours:
        cnt = int(grouped.loc[h, "발생건수"]) if h in grouped.index else 0
        area = round(float(grouped.loc[h, "피해면적"]), 2) if h in grouped.index else 0.0
        rows.append({"시간대": h, "라벨": f"{h:02d}시", "발생건수": cnt, "피해면적(ha)": area})
    return pd.DataFrame(rows)


def get_monthly_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """1~12월 전체 월별 발생건수·피해면적을 반환한다."""
    months = list(range(1, 13))
    if df.empty:
        return pd.DataFrame({"월": months, "라벨": MONTH_LABELS, "발생건수": [0] * 12, "피해면적(ha)": [0.0] * 12, "봄철여부": [m in SPRING_MONTHS for m in months]})

    valid = df[df["발생월"].between(1, 12)]
    grouped = valid.groupby("발생월").agg(
        발생건수=("피해면적_합계", "count"),
        피해면적=("피해면적_합계", "sum"),
    )
    rows = []
    for m in months:
        cnt = int(grouped.loc[m, "발생건수"]) if m in grouped.index else 0
        area = round(float(grouped.loc[m, "피해면적"]), 2) if m in grouped.index else 0.0
        rows.append({
            "월": m,
            "라벨": f"{m}월",
            "발생건수": cnt,
            "피해면적(ha)": area,
            "봄철여부": m in SPRING_MONTHS,
        })
    return pd.DataFrame(rows)


def get_annual_comparison(df: pd.DataFrame) -> pd.DataFrame:
    """연도별 발생건수, 피해면적(ha), 건당 평균 피해면적을 반환한다."""
    years = [2025, 2024, 2023, 2022]
    rows = []
    for y in years:
        sub = df[df["발생연도"] == y]
        cnt = int(len(sub))
        area = round(float(sub["피해면적_합계"].sum()), 2) if cnt > 0 else 0.0
        avg_area = round(area / cnt, 2) if cnt > 0 else 0.0
        label = "2025년 (1–9월)" if y == 2025 else f"{y}년"
        rows.append({
            "연도": y,
            "연도라벨": label,
            "발생건수": cnt,
            "피해면적(ha)": area,
            "건당평균(ha)": avg_area,
        })
    return pd.DataFrame(rows)


def get_year_month_matrix(df: pd.DataFrame, metric: str = "count") -> pd.DataFrame:
    """연도×월별 교차 매트릭스를 반환한다. 2025년 10~12월은 미수집('-') 처리용 None을 유지한다."""
    years = [2025, 2024, 2023, 2022]
    records: list[dict[str, Any]] = []
    for y in years:
        row: dict[str, Any] = {"연도": "2025 (1–9월)" if y == 2025 else str(y)}
        sub_y = df[df["발생연도"] == y]
        for m in range(1, 13):
            if y == 2025 and m >= 10:
                row[f"{m}월"] = None
                continue
            sub_m = sub_y[sub_y["발생월"] == m]
            if metric == "area":
                row[f"{m}월"] = round(float(sub_m["피해면적_합계"].sum()), 2)
            else:
                row[f"{m}월"] = int(len(sub_m))
        row["합계"] = (
            round(float(sub_y["피해면적_합계"].sum()), 2)
            if metric == "area"
            else int(len(sub_y))
        )
        records.append(row)
    return pd.DataFrame(records)


def get_weekday_summary(df: pd.DataFrame) -> dict[str, Any]:
    """요일별 분포 및 주말(토·일) 집중 비율을 반환한다."""
    if df.empty:
        return {"weekend_count": 0, "weekend_pct": 0.0, "sun_count": 0, "sat_count": 0, "counts": {d: 0 for d in WEEKDAY_ORDER}}
    vc = df["발생일시_요일"].value_counts().to_dict()
    sun = int(vc.get("일", 0))
    sat = int(vc.get("토", 0))
    wknd = sun + sat
    total = len(df)
    return {
        "weekend_count": wknd,
        "weekend_pct": round(wknd / total * 100.0, 1),
        "sun_count": sun,
        "sat_count": sat,
        "counts": {d: int(vc.get(d, 0)) for d in WEEKDAY_ORDER},
    }


def get_priority_recommendations(df: pd.DataFrame, scope_sido: str | None = None) -> list[dict[str, str]]:
    """선택 범위 실데이터를 기반으로 3대 예방 우선순위 권고 카드를 생성한다."""
    if df.empty:
        return []

    is_sido_scope = bool(scope_sido and scope_sido != "ALL")
    group_col = "발생장소_시군구" if is_sido_scope else "발생장소_시도"

    by_area = df.groupby(group_col)["피해면적_합계"].sum().sort_values(ascending=False)
    by_cnt = df[group_col].value_counts()

    top_area_name = str(by_area.index[0])
    top_area_val = float(by_area.iloc[0])
    top_area_cause = df[df[group_col] == top_area_name]["표준원인"].value_counts().index[0]

    # 빈발 지역은 면적 1위와 다르면 1위, 같으면 차순위 우선 선정
    top_freq_name = str(by_cnt.index[0])
    if top_freq_name == top_area_name and len(by_cnt) > 1:
        top_freq_name = str(by_cnt.index[1])
    top_freq_cnt = int(by_cnt[top_freq_name])
    top_freq_cause = df[df[group_col] == top_freq_name]["표준원인"].value_counts().index[0]

    # 특수 원인(화목보일러·소각·작업장) 집중 지역 탐색
    special_causes = ("화목보일러·난방재 취급", "쓰레기 소각", "농산부산물·논밭두렁 소각", "작업장 실화")
    sub_special = df[df["표준원인"].isin(special_causes)]
    if not sub_special.empty:
        sp_counts = sub_special[group_col].value_counts()
        sp_name = str(sp_counts.index[0])
        for cand in sp_counts.index:
            if str(cand) not in (top_area_name, top_freq_name):
                sp_name = str(cand)
                break
        sp_cnt = int(sp_counts[sp_name])
        sp_top_cause = sub_special[sub_special[group_col] == sp_name]["표준원인"].value_counts().index[0]
    else:
        sp_name = top_area_name
        sp_cnt = int(by_cnt[sp_name])
        sp_top_cause = top_area_cause

    unit_suffix = "시군" if is_sido_scope else "시도"
    return [
        {
            "badge": f"피해면적 최우선 · {top_area_val:,.2f} ha",
            "tone": "error",
            "title": f"{top_area_name} 대형화 방지 및 선제 방화선 점검",
            "desc": f"선택 범위 내 최대 피해면적({top_area_val:,.2f} ha)이 집중되었습니다. 주요 원인('{top_area_cause}') 중심의 봄철 사전 단속과 초기 진화 자원 전진 배치가 필요합니다.",
            "target_region": top_area_name,
            "action_label": f"{top_area_name} {unit_suffix} 필터링",
        },
        {
            "badge": f"발생빈도 집중 · {top_freq_cnt:,}건",
            "tone": "warning",
            "title": f"{top_freq_name} 취약 시간대 집중 순찰",
            "desc": f"발생빈도가 높은 {top_freq_name}({top_freq_cnt:,}건)은 '{top_freq_cause}' 비중이 높아 12–15시 생활권 및 등산로 입구 계도 순찰 강화가 시급합니다.",
            "target_region": top_freq_name,
            "action_label": f"{top_freq_name} {unit_suffix} 필터링",
        },
        {
            "badge": f"생활·작업·난방 요인 · {sp_cnt:,}건",
            "tone": "sage",
            "title": f"{sp_name} 화목·소각·작업장 관리",
            "desc": f"{sp_name}에서는 '{sp_top_cause}' 등 인위적 생활·작업 요인이 반복되고 있습니다. 화목보일러 재처리 및 영농부산물 파쇄 지원 점검이 권장됩니다.",
            "target_region": sp_name,
            "action_label": f"{sp_name} {unit_suffix} 필터링",
        },
    ]


def get_sigungu_comparison_matrix(
    df: pd.DataFrame,
    sigungus: list[str],
) -> pd.DataFrame:
    """선택된 시군을 월×표준원인별로 비교하는 매트릭스를 반환한다."""
    columns = ["월", "표준원인", *sigungus, "합계"]
    if df.empty or not sigungus:
        return pd.DataFrame(columns=columns)

    sub = df[df["발생장소_시군구"].isin(sigungus)]
    if sub.empty:
        return pd.DataFrame(columns=columns)

    matrix = (
        sub.groupby(["발생월", "표준원인", "발생장소_시군구"], observed=True)
        .size()
        .unstack("발생장소_시군구", fill_value=0)
        .reindex(columns=sigungus, fill_value=0)
        .sort_index()
        .reset_index()
        .rename(columns={"발생월": "월"})
    )
    matrix["월"] = matrix["월"].map(lambda month: f"{int(month)}월")
    matrix["합계"] = matrix[sigungus].sum(axis=1)
    return matrix[columns]


def build_briefing_context(
    df_scope: pd.DataFrame,
    scope_label: str,
    target_period_label: str,
    df_peers: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """AI 예방계획 브리핑 및 템플릿 폴백용 실측 통계 JSON 컨텍스트를 구성한다."""
    kpis = compute_kpis(df_scope)
    cause_df = get_cause_distribution(df_scope).head(5)
    month_df = get_monthly_distribution(df_scope).sort_values("발생건수", ascending=False).head(3)
    peer_df = (
        df_peers.groupby("발생장소_시군구", as_index=False)
        .agg(
            발생건수=("발생장소_시군구", "size"),
            피해면적_ha=("피해면적_합계", "sum"),
        )
        .sort_values(["발생건수", "피해면적_ha"], ascending=False)
        .head(3)
        if df_peers is not None and not df_peers.empty
        else pd.DataFrame(columns=["발생장소_시군구", "발생건수", "피해면적_ha"])
    )

    return {
        "대상지역": scope_label,
        "목표시기": target_period_label,
        "데이터기간": "2022-01-01 ~ 2025-09-11",
        "총발생건수": kpis["count"],
        "총피해면적_ha": kpis["area"],
        "건당평균피해면적_ha": kpis["avg_area"],
        "피크시간대": f"{kpis['peak_hour']:02d}시" if kpis["peak_hour"] is not None else "-",
        "오후12_15시_비중_pct": kpis["peak_window_pct"],
        "상위발화원인": [
            {"원인": r["표준원인"], "건수": int(r["발생건수"]), "비율_pct": float(r["비율(%)"])}
            for _, r in cause_df.iterrows()
        ],
        "상위발생월": [
            {"월": r["라벨"], "건수": int(r["발생건수"]), "피해면적_ha": float(r["피해면적(ha)"])}
            for _, r in month_df.iterrows()
        ],
        "동일시도_비교시군": [
            {
                "시군구": row["발생장소_시군구"],
                "발생건수": int(row["발생건수"]),
                "피해면적_ha": float(row["피해면적_ha"]),
            }
            for _, row in peer_df.iterrows()
        ],
    }
