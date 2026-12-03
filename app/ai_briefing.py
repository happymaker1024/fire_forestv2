"""외부 LLM API(OpenAI) 연동 및 템플릿 폴백 기반 산불 예방계획 브리핑 생성 모듈."""

from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv

load_dotenv()

DEFAULT_OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


def render_template_briefing(ctx: dict[str, Any]) -> str:
    """외부 API 없이 실측 JSON 컨텍스트만으로 정확한 예방계획 브리핑 초안을 생성한다."""
    region = ctx.get("대상지역", "전체")
    period = ctx.get("목표시기", "봄철(2~4월)")
    count = int(ctx.get("총발생건수", 0))
    area = float(ctx.get("총피해면적_ha", 0.0))
    avg_area = float(ctx.get("건당평균피해면적_ha", 0.0))
    peak_hr = ctx.get("피크시간대", "-")
    peak_win_pct = float(ctx.get("오후12_15시_비중_pct", 0.0))
    causes = ctx.get("상위발화원인", [])
    months = ctx.get("상위발생월", [])
    peer_regions = ctx.get("동일시도_비교시군", [])

    if count == 0:
        return (
            f"# {region} 산불 예방계획 브리핑 ({period})\n\n"
            f"- 선택 조건({region}) 내 2022–2025년 산불 발생 이력이 **0건**입니다.\n"
            "- 선택 지역의 발생 이력이 없어 지역별 원인·시기 패턴을 산출할 수 없습니다. 비교 통계가 제공된 경우에만 동일 시도 시군 통계를 참고하십시오.\n"
        )

    cause_lines = (
        "\n".join(
            f"  - **{c['원인']}**: {c['건수']:,}건 ({c['비율_pct']:.1f}%)"
            for c in causes[:3]
        )
        or "  - 집계된 원인 정보 없음"
    )
    month_lines = (
        ", ".join(f"{m['월']}({m['건수']:,}건/{m['피해면적_ha']:,.2f} ha)" for m in months[:3])
        or "-"
    )
    peer_lines = (
        "\n".join(
            f"- **{peer['시군구']}**: {peer['발생건수']:,}건 / {peer['피해면적_ha']:,.2f} ha"
            for peer in peer_regions
        )
        or "- 동일 시도 비교 통계 없음"
    )

    cause_names = " ".join(c["원인"] for c in causes)
    checklist = [
        f"**[집중 시간대 순찰]** 목표 시기 발생의 {peak_win_pct:.1f}%가 몰리는 **12:00–15:00(최빈 {peak_hr})** 산불 감시원·진화대 현장 배치 강화",
    ]
    if "봄철" in period:
        checklist.append("**[봄철 선제 대응]** 2~4월 산불조심기간 전 방화선·진화장비를 점검하고 산림 인접 발화 요인 순찰 강화")
    elif "가을·겨울" in period:
        checklist.append("**[난방기 예방]** 11~2월 난방재 취급·불씨 관리 실태를 점검하고 산림 인접 가구 및 시설 순찰 강화")
    else:
        checklist.append(f"**[연중 계절 대응]** 발생 상위 시기({month_lines}) 전 예방 순찰과 장비 점검을 집중")
    if "화목" in cause_names or "주택" in cause_names:
        checklist.append("**[화목보일러·주택 비화 예방]** 산림 인접 화목보일러 사용 가구 재처리 용기 보급 및 연통·불티 차단망 방문 점검")
    if "소각" in cause_names:
        checklist.append("**[불법 소각 차단]** 농산부산물·생활쓰레기 소각 다발 구간 파쇄 지원 및 합동 단속 실시")
    if "입산" in cause_names or "담배" in cause_names:
        checklist.append("**[입산자 실화 계도]** 주말·건조특보 발효 시 주요 등산로 입구 화기 소지 안내 및 흡연 계도")

    checklist_md = "\n".join(f"{idx}. {item}" for idx, item in enumerate(checklist, start=1))

    return (
        f"# {region} 산불 예방계획 브리핑 ({period})\n\n"
        f"> 데이터 기준: {ctx.get('데이터기간', '2022–2025')} 산림청 실측 통계 집계\n\n"
        f"## 1. 핵심 현황 요약\n"
        f"- **누적 규모:** 총 **{count:,}건**, 총 피해면적 **{area:,.2f} ha** (건당 평균 **{avg_area:,.2f} ha**)\n"
        f"- **목표 시기별 최다 발생 월:** {month_lines}\n"
        f"- **시간대 패턴:** 최빈 발화 시각 **{peak_hr}**, 12–15시 비중 **{peak_win_pct:.1f}%**\n\n"
        f"## 2. 주요 발화 원인 TOP 3\n"
        f"{cause_lines}\n\n"
        f"## 3. 동일 시도 비교 시군\n"
        f"{peer_lines}\n\n"
        f"## 4. 현장 중점 점검 체크리스트\n"
        f"{checklist_md}\n"
    )


def generate_ai_briefing(ctx: dict[str, Any], timeout_sec: float = 20.0) -> tuple[str, str, str]:
    """외부 OpenAI API로 예방계획 브리핑을 생성하고, 실패/미설정 시 템플릿으로 폴백한다.

    Returns:
        (briefing_markdown, mode, notice_message)
        mode: 'llm' | 'fallback'
    """
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return (
            render_template_briefing(ctx),
            "fallback",
            "OPENAI_API_KEY가 설정되지 않아 실측 통계 기반 표준 브리핑 템플릿으로 생성했습니다.",
        )

    if int(ctx.get("총발생건수", 0)) == 0:
        return (
            render_template_briefing(ctx),
            "fallback",
            "선택 조건의 발생 이력이 0건이어서 표준 안내 템플릿으로 생성했습니다.",
        )

    system_prompt = (
        "너는 대한민국 산림청·지자체 산불 예방 업무를 지원하는 베테랑 방재 기획자다. "
        "반드시 사용자가 제공한 JSON 내부의 실측 수치와 항목만 인용해 간결하고 객관적인 공공 방재 브리핑을 작성하라. "
        "JSON에 없는 수치나 발생 이력을 절대 추측하거나 만들어내지 마라. "
        "비교 시군 데이터는 동일 시도 통계이며 지리적 인접성을 의미하지 않으므로 인접 지역이라고 표현하지 마라. "
        "출력은 Markdown 형식으로 (1) 핵심 현황 5줄 요약, (2) 원인별 위험 분석, (3) 동일 시도 비교 시군, (4) 현장 중점 점검 체크리스트(화목보일러·소각·입산자 등 데이터 근거 연계)로 구성하라."
    )
    user_prompt = (
        "다음 확정 실측 통계 JSON을 바탕으로 지자체 산불 예방계획 브리핑 초안을 작성해줘.\n\n"
        f"```json\n{json.dumps(ctx, ensure_ascii=False, indent=2)}\n```"
    )

    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key, timeout=timeout_sec)
        model_name = os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL)
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            max_tokens=900,
        )
        content = (response.choices[0].message.content or "").strip()
        if not content:
            raise ValueError("Empty response from OpenAI API")
        return (
            content,
            "llm",
            f"OpenAI ({model_name}) 연동 · 실측 통계 컨텍스트 기반 AI 브리핑이 생성되었습니다.",
        )
    except Exception as exc:
        err_type = type(exc).__name__
        return (
            render_template_briefing(ctx),
            "fallback",
            f"외부 LLM 호출 오류({err_type})로 실측 통계 기반 표준 브리핑 템플릿으로 안전하게 폴백했습니다.",
        )
