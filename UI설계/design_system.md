---
name: "산불예방통계 (Sanbul Analytics)"
description: "Warm earth terracotta and forest sage design system for regional and cause-based forest fire prevention analytics."
---

## Overview

산불예방통계(Sanbul Analytics)는 산림청과 지자체 방재 담당자가 2022–2025년 산불 발생 이력 데이터를 기반으로 지역별 위험도와 세부 발생 원인을 심층 분석하고, 선제적 예방 자원을 배분할 수 있도록 설계된 **Warm Editorial-Technical** 데이터 분석 시스템입니다.

따뜻한 흙빛 테라코타(Terracotta `#6E2517` / `#8C3B2B`)를 경계·화재 집중도 포인트로, 깊은 산림 세이지 그린(`#2C694E`)을 예방·안전·방재 지표로 사용하여 차가운 관제실 느낌 대신 신뢰감 있고 명료한 공공 방재 브리핑 환경을 제공합니다.

## Colors

라이트 모드 전용의 따뜻한 미색 지면(`#FAF8F5`) 위에 순백색 카드(`#FFFFFF`)를 올려 데이터 테이블과 차트의 가독성을 극대화합니다.

- **Primary (Terracotta Firebreak):** 산불 발생 집중도, 주요 경고 지표, 활성 필터 및 핵심 액션에 사용합니다.
- **Secondary (Forest Sage):** 산불 예방 권고, 진화 완료·안정 지표, 비교 보조 데이터에 사용합니다.
- **Semantic Status:** `error`는 대형 산불(100ha 이상) 및 고위험 경보에, `warning`은 주의 구간(봄철 피크·소각 다발)에만 제한적으로 사용합니다.

```yaml
colors:
  warning: "#B45309"
  on-warning: "#FFFFFF"
  warning-container: "#FEF3C7"
  on-warning-container: "#78350F"
  light:
    primary: "#6E2517"
    on-primary: "#FFFFFF"
    primary-container: "#8C3B2B"
    on-primary-container: "#FFFFFF"
    secondary: "#2C694E"
    on-secondary: "#FFFFFF"
    secondary-container: "#D8F3E5"
    on-secondary-container: "#133A29"
    tertiary: "#004541"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#D2EBE8"
    on-tertiary-container: "#003733"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000A"
    background: "#FAF8F5"
    on-background: "#221A18"
    surface: "#FAF8F5"
    surface-dim: "#EAE3DC"
    surface-bright: "#FFFFFF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F5F1EC"
    surface-container: "#EFE9E2"
    surface-container-high: "#E8E0D8"
    surface-container-highest: "#E0D7CE"
    on-surface: "#221A18"
    surface-variant: "#EFE9E2"
    on-surface-variant: "#55423F"
    outline: "#88726E"
    outline-variant: "#DBC1BC"
    inverse-surface: "#382E2C"
    inverse-on-surface: "#FAF8F5"
    inverse-primary: "#FFB4A5"
```

## Typography

한글 통계 지표와 행정 지명(시도·시군구·읍면동)의 판독성을 위해 **IBM Plex Sans KR**을 제목과 핵심 KPI에, **Noto Sans KR**을 본문·테이블·필터 라벨에 적용합니다. 수치 비교가 잦은 피해면적(ha), 발생건수(건), 시간대 지표에는 **JetBrains Mono**와 `tabular-nums`를 결합해 열 정렬이 흐트러지지 않도록 합니다.

```yaml
typography:
  display-lg:
    fontFamily: "IBM Plex Sans KR"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 44px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "IBM Plex Sans KR"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "IBM Plex Sans KR"
    fontSize: 24px
    fontWeight: 700
    lineHeight: 32px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "IBM Plex Sans KR"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: -0.1px
  title-md:
    fontFamily: "Noto Sans KR"
    fontSize: 15px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: 0px
  body-md:
    fontFamily: "Noto Sans KR"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 21px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Noto Sans KR"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Noto Sans KR"
    fontSize: 13px
    fontWeight: 600
    lineHeight: 18px
    letterSpacing: 0px
  label-sm:
    fontFamily: "Noto Sans KR"
    fontSize: 11px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.1px
  mono-metric:
    fontFamily: "JetBrains Mono"
    fontSize: 28px
    fontWeight: 600
    lineHeight: 34px
    letterSpacing: -0.5px
  mono-sm:
    fontFamily: "JetBrains Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout & Spacing

데스크톱(1280px–1440px) 기준 최대 너비 `1360px`의 12컬럼 플루이드 그리드를 사용하며, 모바일·태블릿에서는 단일 컬럼 스택으로 자연스럽게 축소됩니다. 임원·방재 브리핑 밀도(Executive Briefing)를 유지하기 위해 섹션 간 여백은 `32px`(`section`), 카드 내부 패딩은 `20px`–`24px`로 넉넉하게 배치합니다.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 12px
  gutter-lg: 16px
  gutter-xl: 24px
  section: 32px
  page-margin: 32px
```

## Elevation & Depth

두꺼운 테두리나 과도한 그림자 대신 **Tonal Layers + Soft Analytical Shadow** 전략을 사용합니다. 기본 페이지 배경(`light-surface: #FAF8F5`) 위에 순백색 카드(`light-surface-container-lowest: #FFFFFF`)와 `1px`의 저대비 외곽선(`light-outline-variant`)을 조합하고, 주요 분석 패널에만 은은한 앰비언트 그림자(`0 2px 10px rgba(34, 26, 24, 0.04)`)를 적용해 시각적 피로도를 낮춥니다.

## Shapes

**Soft Analytical** 형태 언어를 따릅니다. 데이터 카드와 차트 패널은 `12px`(`md`), 버튼과 드롭다운·입력 컨트롤은 `8px`(`DEFAULT`), 작은 배지와 테이블 태그는 `6px`(`sm`), 필터 칩은 `9999px`(`full`)을 사용합니다.

```yaml
rounded:
  sm: 6px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  full: 9999px
```

## Motion & Micro-interaction

관제·분석 도구의 즉각성을 위해 전환은 빠르고 절제되게 동작합니다. 필터 칩 선택, 지표 토글(발생건수 ↔ 피해면적), 테이블 행 호버는 `120ms` 내에 반응하며, 패널 전환이나 상세 드로어 표시는 감속 커브로 `220ms` 동안 부드럽게 나타납니다.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 220ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **어조:** 간결하고 객관적인 공공 방재 브리핑 톤("경북 지역은 전체 피해면적의 87.1%를 차지하며 3월 소각·실화 집중 관리가 필요합니다").
- **용어 통일:** "발생건수(건)", "피해면적(ha)", "진화소요시간", "세부원인", "예방 우선순위"로 용어를 고정합니다.
- **수치 표기:** 천 단위 콤마(`2,020건`, `134,928.49 ha`)와 소수점 둘째 자리까지 일관되게 표기하며, 모든 숫자에는 `tabular-nums`를 적용합니다.
- **액션 라벨:** "지표 전환", "상세 이력 보기", "예방 대책 적용" 등 행동 결과가 드러나는 동사형 라벨을 사용합니다.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Chip** → `@components/chip.html` — `chip-action`, `chip-input`, `chip-with-icon`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
