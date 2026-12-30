# 서울시 2030 타겟 카페 상권 분석 파이프라인 및 대시보드

## 1. 개요 
본 프로젝트는 서울시 열린데이터광장의 '생활인구' 데이터와 '상권 상가업소' 데이터를 수집하여, 2030 세대를 타겟으로 하는 카페 창업 최적 입지를 도출하는 데이터 파이프라인 및 대시보드입니다.
* **핵심 목표:** 거주인구가 아닌 '실제 유동인구'와 '경쟁 카페 수'를 교차 분석하여 생존 확률이 높은 블루오션 상권 발굴
* **주요 기술:** Python, MariaDB, Streamlit, Pandas
* **아키텍처:** 데이터 수집기(Collector) - 데이터베이스(DB: Raw/Mart 분리) - 대시보드(App)의 3계층 단방향 구조 적용

# 미니 프로젝트 2 - 서울시 유동인구 대시보드

**최종 대시보드 배포 링크:** [여기를 클릭해서 대시보드 확인하기](https://hwamini-project2-yyayszvvsxwtuqxa63zuoy.streamlit.app/)

배포 대시보드는 기본적으로 SQLite에서 2026년 7월 15일 분석 결과를 읽습니다. 외부 DB 계정이나 Secrets 없이 실행할 수 있습니다.

---

## 2. 대시보드 스크린샷 
**1. 핵심 KPI 및 최종 추천 상권 요약**
> 상단에 데이터 필터링을 거친 1~3위 추천 상권 타이틀과 이상치 제외 안내 문구가 표시되며, 주요 4대 지표(블루오션 지수, 유동인구, 활동 배율, 잠재고객)를 요약합니다.
![메인 KPI 화면](dashboard_01_main_kpi.png)

**2. [Tab 1] 전체 시장 데이터 (팩트 체크)**
> 서울시 전체 상권의 거주 인구와 유동 인구 불균형을 보여주는 표입니다. (통계적 이상치가 포함된 원본 데이터)
![데이터 테이블](dashboard_02_tab1_market_table.png)

**3. [Tab 2] 상권별 블루오션 지수 격차 (Top 10)**
> 유동인구(수요) 대비 경쟁 카페 수를 교차 연산한 '블루오션 지수'를 정렬형 가로 막대 차트로 직관적으로 비교합니다.
![블루오션 지수 차트](dashboard_03_tab2_blueocean_chart.png)

**4. [Tab 3] 타겟 상권 24시간 유동인구 추이**
> 사이드바에서 선택한 특정 상권의 24시간 흐름을 선 그래프로 나타내어, 매장 피크 타임 및 인력 배치 전략 수립의 근거를 제공합니다.
![시간대별 유동인구 추이](dashboard_04_tab3_hourly_trend.png)

---

## 3. 실행 순서
복구된 분석 결과를 보려면 아래 명령으로 대시보드를 실행합니다.

```bash
pip install -r requirements.txt
streamlit run app/main.py
```

SQLite는 [저장된 상위 10개 행정동 표](dashboard_02_tab1_market_table.png)에서 확인한 생활인구, 거주인구, 카페 수를 [SQL 파일](db/recovered_kpi.sql)로 불러옵니다. 활동 배율, 점포당 잠재고객, 블루오션 지수는 기존 마트의 산식으로 다시 계산합니다.

시간대별 차트에는 서울 생활인구 파일의 2026년 7월 15일 자료를 사용했습니다. 원본에서 424개 행정동의 24시간 자료를 확인했으며, 20~39세 남녀 8개 연령 구간을 합산했습니다. 각 동의 24시간 합계가 기존 표의 생활인구와 정확히 일치하는지 확인하고, 상위 10개 동의 시간대별 집계값 240건을 담았습니다. 전체 행정동의 거주인구와 카페 점포 데이터는 이 복구본에 포함되어 있지 않습니다. [서울 열린데이터광장 – 행정동 단위 서울 생활인구(내국인)](https://data.seoul.go.kr/dataList/OA-14991/S/1/datasetView.do)

출처: 서울특별시·KT, 서울시 통신데이터

아래 단계는 원본 파일과 API 키를 확보해 MariaDB 수집 파이프라인을 실행할 때 사용합니다.

## Step 0. 환경 설정
`project/` 최상위 경로에 `.env` 파일을 생성하고 아래 정보를 입력합니다.

```text
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=본인비밀번호
DB_NAME=project_db
SEOUL_API_KEY=본인API키
```

## Step 1. 기초 CSV 데이터 준비
**기초 CSV 데이터 다운로드**
> 미니프로젝트1에서 했던 데이터 파일을 그대로 가져와 사용하였습니다.
> 원본 CSV 데이터는 `.gitignore`로 제외되었습니다.
> 코드를 실행하기 전, CSV 파일을 다운로드하여 `project/data/` 폴더에 넣어주세요.
- 소상공인시장진흥공단_상가(상권)정보:
  제공기관: 소상공인시장진흥공단
  URL: https://www.data.go.kr/data/15083033/fileData.do
  기준 시점: 20260630
- 행정안전부_지역별(행정동) 성별 연령별 주민등록 인구수:
  제공기관: 행정안전부
  URL: https://www.data.go.kr/data/15097972/fileData.do
  기준 시점: 20260630

## Step 2. MariaDB 스키마(테이블) 생성
> Python으로 데이터를 적재하기 전, 데이터베이스에 빈 테이블과 인덱스를 먼저 세팅해야 합니다. 터미널에 아래 명령어를 입력하세요.
```bash
mysql -u root -p project_db < db/schema.sql
```

## Step 3. 데이터 파이프라인 가동 (수집 ➔ 적재 ➔ 마트 구축)
파이썬 모듈 경로 인식 오류를 방지하기 위해 반드시 -m 옵션을 사용하여 순서대로 실행합니다.
### 1. 서울시 생활인구 API 데이터 24시간 수집
```bash
python -m collector.seoul_pop
```

### 2. 기초 CSV 데이터 DB 적재
```bash
python -m collector.load_csv_to_db
```

### 3. 행정동 맵핑 테이블 DB 적재
```bash
python -m collector.load_mapping
```

### 4. 원본 데이터(JSON, CSV) DB에 밀어 넣기
```bash
python -m collector.load_to_db
```

### 5. 데이터 마트 조립 및 블루오션 KPI 집계
```bash
python -m collector.build_mart
```

## Step 4. 대시보드 실행
MariaDB에 적재한 결과를 보려면 `.env`에 `DASHBOARD_DATA_SOURCE=mysql`을 추가한 뒤 대시보드를 구동합니다.
```bash
streamlit run app/main.py
```

### Streamlit Community Cloud 배포

메인 파일을 `app/main.py`로 지정합니다. SQLite 복구본은 추가 설정 없이 사용할 수 있습니다. MariaDB 모드가 필요할 때는 앱의 **Settings → Secrets**에 다음 값을 TOML 최상위 항목으로 설정합니다.

```toml
DASHBOARD_DATA_SOURCE = "mysql"
DB_HOST = "Streamlit Cloud에서 접속 가능한 DB 호스트"
DB_PORT = 3306
DB_USER = "대시보드 조회 전용 계정"
DB_PASSWORD = "DB 계정 비밀번호"
DB_NAME = "project_db"
```

`localhost`와 `127.0.0.1`은 Cloud 앱 서버 자체를 가리킵니다. 연결 시간 초과가 지속되면 DB 서버가 실행 중인지, 호스트와 포트가 맞는지, DB 방화벽이 Streamlit Cloud의 접속을 허용하는지 확인합니다. DB에 위의 마트 구축 단계까지 완료해야 대시보드에 분석 결과가 표시됩니다.

DB에 접속할 수 없거나 마트가 비어 있으면 저장소에 포함된 기존 분석 화면을 표시합니다. 연결을 복구한 뒤 **다시 불러오기**를 누르면 DB에서 데이터를 다시 조회합니다.
