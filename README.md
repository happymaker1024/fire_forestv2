# 산불예방통계 (Sanbul Analytics)

2022–2025년 산불 발생 통계를 바탕으로 지역·시기·발화 원인을 분석하고, 예방 계획 수립을 돕는 Streamlit 대시보드입니다.

## 주요 기능

- **지역별·원인별 심층 분석**: 전국 및 시도·시군구별 발생 건수와 피해면적, 발화 원인·시간대 분포, 예방 우선순위 확인
- **월별·연도별 추이 통계**: 지역별 월간 추이와 연도별 비교 및 연도×월 교차표 확인
- **발생 이력 탐색 & 리포트**: 조건별 이력 조회, 시군 비교, 정제 CSV 및 예방계획 브리핑 다운로드
- **위험도 시뮬레이터·경보**: 과거 이력과 사용자가 입력한 가상 기상 조건을 결합한 시뮬레이션

> 위험도 시뮬레이터는 가상 기상 조건 기반의 분석용 모형이며, 실시간 기상·산불 위험 예보가 아닙니다. 실제 현장 대응 판단을 대체하지 않습니다.

## 요구 사항

- Windows PowerShell 기준
- [uv](https://docs.astral.sh/uv/) 패키지 관리자
- 프로젝트 데이터 파일: `data/산불발생통계(20251110).csv`

Python 3.12는 프로젝트의 `.python-version`에 지정되어 있으며 uv가 관리합니다. 원천 CSV는 CP949 형식으로 읽으며, 분석을 위해 읽기 전용으로 사용합니다.

## 설치 및 실행

프로젝트 루트에서 PowerShell을 열고 다음을 실행합니다.

```powershell
# uv가 없는 경우 설치
irm https://astral.sh/uv/install.ps1 | iex

# 프로젝트가 요구하는 Python 3.12 설치
uv python install 3.12

# 잠금 파일 기준으로 의존성 설치
uv sync --locked

# 대시보드 실행
uv run streamlit run app/main.py
```

브라우저에서 <http://localhost:8501> 에 접속합니다. 실행을 종료하려면 PowerShell에서 `Ctrl+C`를 누릅니다.

다른 포트가 필요한 경우:

```powershell
uv run streamlit run app/main.py --server.port 8502
```

## 선택 사항: OpenAI 브리핑

Tab 3의 AI 예방계획 브리핑은 OpenAI API 키가 있을 때 외부 API를 사용합니다. 키가 없어도 실측 통계 기반 템플릿으로 브리핑을 생성합니다. PowerShell에서 실행 전에 키를 현재 세션 환경 변수로 설정할 수 있습니다.

```powershell
$env:OPENAI_API_KEY = "<발급받은 API 키>"
# 선택 사항: 모델 기본값은 gpt-4o-mini입니다.
$env:OPENAI_MODEL = "gpt-4o-mini"
uv run streamlit run app/main.py
```

API 키를 소스 코드나 README에 기록하거나 버전 관리에 포함하지 마세요. 환경 변수는 해당 PowerShell 세션에서만 유지됩니다.

## 데이터 및 유의 사항

- 원천 데이터는 `data/산불발생통계(20251110).csv`이며, 2022년부터 2025년 9월까지의 발생 이력을 포함합니다.
- 데이터 로더는 문자열 정리, 위치 결측치 보정, 표준 원인 분류 및 진화소요시간 이상치 표시를 수행합니다.
- 파일이 없거나 경로가 다르면 앱이 데이터를 읽지 못하므로 원천 파일을 지정 위치에 준비해야 합니다.
- 2025년 10–12월 통계는 미수집 기간이며, 0건으로 해석하지 않습니다.

## 프로젝트 구조

```text
app/
  main.py                 # Streamlit 진입점 및 4개 탭 셸
  theme.py                # 디자인 토큰, 공통 CSS 및 Plotly 레이아웃
  data_loader.py          # 원천 CSV 로드 및 정제
  analytics.py            # 통계 집계 및 분석
  ai_briefing.py          # AI 브리핑 및 템플릿 폴백
  views/                  # 탭별 화면
data/
  산불발생통계(20251110).csv
pyproject.toml            # Python 및 의존성 설정
uv.lock                   # 잠금된 의존성
```
