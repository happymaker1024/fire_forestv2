# 검증 리포트: 산불예방통계 (Sanbul Analytics)

> **기준 문서**
> - PRD: [prd-산불예방통계.md](file:///E:/happymaker_lab/kwu_lab2/tasks/prd-산불예방통계.md)
> - 작업 목록: [tasks-prd-산불예방통계.md](file:///E:/happymaker_lab/kwu_lab2/tasks/tasks-prd-산불예방통계.md)

---

## 검증 이력

| 작업 ID | 연결 요구사항 | 검증 일시 | 검증 방법 | 기대값 | 관찰값 | 판정 |
|---|---|---|---|---|---|---|
| `T-01` | `FR-01`~`FR-09` (공통 기반) | 2026-12-03 | `uv run python --version`, 패키지 import 검증, `uv lock --check` | Python `3.12.x`, `.venv` 실행 경로, `streamlit`/`plotly`/`pandas`/`openai`/`dotenv` import 성공, `uv lock --check` exit code 0 | `Python 3.12.13`, `E:\happymaker_lab\kwu_lab2\.venv\Scripts\python.exe`, `Streamlit: 1.68.0`, `Plotly: 7.2.0`, `Pandas: 3.1.2`, `OpenAI: 3.63.0`, `Resolved 48 packages in 2ms` (exit code 0) | **Pass** |
| `T-02` | `FR-01` (`AC-01`, `AC-02`) | 2026-12-03 | `app/data_loader.py` `load_wildfire_data()` 실행 및 정제·분류·이상치 검증 | 총 `2020`건/`134928.49` ha, 강릉 `25`건/`4345.87` ha, 충남 `224`건, `'미분류'` ≤ 5.0%, 이상치 14건 격리 | `Total: 2020 134928.49`, `Gangneung: 25 4345.87`, `Chungnam: 224`, `미분류: 3.47%` (`0.0347`), `Anomalies: 14` (정상 최소 `9.0`분 ~ 최대 `532.6`시간) | **Pass** |
| `T-03` | `FR-01`, `FR-04`, `FR-05`, `FR-06` (`AC-04`~`AC-06`) | 2026-12-03 | `app/analytics.py` KPI·매트릭스·교차표·권고·시군비교·빈 DataFrame 검증 | 전국(`2,020건/134,928.49 ha`, 2~4월 `64.5%`, 12~15시 `52.9%`), 강원(`218건/5,686.21 ha`, 2~4월 `59.2%`, 12~15시 `50.5%`, 면적 `강릉>양구>영월`), 빈 입력 0 반환 | 전국(`2020건/134928.49 ha`, `64.5%`, `52.9%`), 강원(`218건/5686.21 ha`, `59.2%`, `50.5%`, `강릉 4345.87 > 양구 734.50 > 영월 200.81`), 2025 10~12월 `nan`, 3개 시군 비교 `48`건, 빈 입력 `count: 0, area: 0.0` | **Pass** |
| `T-04` | `FR-02` (`AC-03`) | 2026-12-03 | `uv run streamlit run app/main.py --server.headless true --server.port 8501`; 브라우저에서 탭 전환·계산 스타일 및 셸 헤더와 상단 툴바 좌표 비교; 필수 색상·Plotly 토큰 검사; `uv run python -m compileall -q app` | 네 탭 정상 렌더링·전환, 공통 헤더 및 `2022–2025 · 2,020건` 데이터 배지, 배경 `#FAF8F5`, 카드 `#FFFFFF`, Primary `#6E2517`, Secondary `#2C694E`, `tabular-nums` 수치 정렬, 셸 헤더가 상단 툴바 아래 최소 `12px` 간격으로 표시 | 네 탭 모두 정상 표시 및 선택 확인. 데이터 배지 `2022–2025 (9월) · 2,020건`; 계산된 배경 `rgb(250, 248, 245)`, 카드 `rgb(255, 255, 255)`, JetBrains Mono 및 `font-variant-numeric: tabular-nums` 확인. 상단 툴바 하단 `60px`, 셸 헤더 상단 `80px`으로 간격 `20px` 확인. 필수 색상 토큰·공통 Plotly 레이아웃·Python 문법 검사 통과 | **Pass** |
