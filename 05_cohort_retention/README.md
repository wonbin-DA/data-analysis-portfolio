
# 📈 온보딩 사용자 코호트 기반 Retention 및 Activation 분석

> 온보딩 콘텐츠 참여 여부에 따른 사용자 재방문 및 초기 활성화 수준을 비교하기 위해  
> **Weekly Cohort, Range Retention, Activation Rate를 설계하고 분석한 프로젝트**

---

## 📌 1. Project Overview

글로벌 앱마켓 운영 협력사에서 신규 사용자 대상 온보딩 콘텐츠의 이용 현황과 이후 사용자 재방문 행동을 분석했습니다.

고객사는 향후 온보딩 개선 목표를 설정하기 위해 콘텐츠 참여 여부에 따른 D7 Range Retention 비교를 요청했습니다.

이에 단순 재방문율 집계에 앞서 분석 대상 사용자의 선정 기준, 최초 방문일, 온보딩 참여 조건을 정의했습니다.

또한 앱마켓의 이용 특성과 콘텐츠 운영 주기를 고려해 **재방문 관측 구간을 D21까지 확장하고, 최초 방문일 다운로드를 기반으로 Activation Rate를 추가 설계**했습니다.

| 항목 | 내용 |
|---|---|
| 분석 목적 | 온보딩 참여 여부별 재방문 및 초기 활성화 수준 비교 |
| 분석 대상 | 직전 12주간 방문 이력이 없는 사용자 |
| 분석 단위 | Week × User |
| Lookback Window | 12 Weeks |
| 코호트 구성 | 전시 주차 기준 7일 |
| 핵심 지표 | Range Retention |
| 보조 지표 | Activation Rate |
| 후속 관측 기간 | 사용자별 D0 기준 D21까지 |
| 실무 분석 도구 | SQL, Amazon Athena |
| 수행 범위 | 분석 기준 및 지표 설계, 데이터 집계, 고객사 결과 전달 |

### Project Process

**1. 분석 대상 및 코호트 정의**

- 과거 방문 이력을 활용한 분석 대상 사용자 선정
- 대용량 로그 조회 제약을 고려해 12주 Lookback 적용
- 전시 주차별 코호트 및 사용자별 최초 방문일 정의

**2. 사용자 세그먼트 및 지표 설계**

- 온보딩 콘텐츠 참여군과 미참여군 분류
- D7 Range Retention의 관측 구간을 D21까지 확장 제안
- 최초 방문일 다운로드 기반 Activation Rate 설계

**3. 데이터 집계 및 결과 전달**

- Athena SQL을 활용한 사용자 행동 로그 집계
- 주차 및 참여 여부별 Retention과 Activation 산출
- 고객사에 분석 결과 전달

**4. 공개용 SQL 재구현 및 검증**

- 가상 스키마 기반 주차별 집계 SQL 구현
- 사용자 단위 지표 및 통합 요약 테이블 구성
- 가상 테스트 데이터를 활용한 집계 정확성 검증

공개용 SQL과 테스트 코드는 실무 경험을 바탕으로 이후 새롭게 작성했으며, 당시 사용한 내부 SQL 및 실제 분석 결과는 포함하지 않습니다.

---

## ❓ 2. Problem & Design Approach

### 신규 사용자 식별의 한계

사용자가 앱마켓을 생애 최초로 방문했는지 확인하려면 장기간의 과거 방문 이력을 조회해야 합니다.

그러나 대용량 행동 로그를 활용하는 환경에서는 조회 기간이 길어질수록 쿼리 실행 및 데이터 처리에 제약이 발생했습니다.

따라서 생애 최초 방문 여부를 직접 판정하는 대신, **직전 12주간 방문 이력이 없었던 사용자**를 분석 대상으로 정의했습니다.

```text
직전 12주간 방문 이력 없음
            +
해당 전시 주차 내 방문 발생
            ↓
주차별 분석 대상 사용자 선정
```

이 기준에는 실제 최초 방문자뿐 아니라 장기간 서비스를 이용하지 않다가 다시 방문한 사용자도 포함될 수 있습니다.

12주는 데이터 처리 환경의 제약을 고려해 선정한 분석 기준이며, 통계적으로 최적의 기간임을 검증한 것은 아닙니다.

### 사용자별 최초 방문일의 차이

동일한 전시 주차에 방문하더라도 사용자마다 최초 방문일은 다를 수 있습니다.

주차의 시작일을 모든 사용자의 재방문 기준일로 사용하면 실제 경과일과 측정 기간에 차이가 발생합니다.

따라서 해당 주차 내 사용자별 최초 방문일을 D0로 설정하고, 이후 재방문 여부를 D0 기준 상대 경과일로 집계했습니다.

### 앱마켓의 간헐적인 방문 특성

앱마켓은 사용자가 새로운 앱이 필요하거나 콘텐츠를 탐색할 때 방문하는 등 간헐적으로 이용할 수 있는 서비스입니다.

특정 일자의 재방문 여부만으로는 일정 기간 내 서비스에 다시 방문한 사용자를 충분히 파악하기 어려울 수 있습니다.

이에 고객사가 요청한 Range Retention 방식으로 분석을 구성하고, 온보딩 콘텐츠 전시 기간 이후의 재방문도 확인할 수 있도록 관측 구간을 D21까지 확장했습니다.

### 초기 서비스 가치 측정

단순 방문이나 클릭만으로는 사용자가 서비스의 핵심 가치를 경험했는지 판단하기 어렵습니다.

앱마켓의 주요 이용 목적은 필요한 앱을 탐색하고 다운로드하는 것이므로, **최초 방문일의 다운로드 행동을 초기 활성화 기준**으로 설정했습니다.

---

## 🎯 3. Analysis & Metric Design

### 3.1 Visit Definition

코호트 선정과 재방문 집계에는 동일한 방문 정의를 적용했습니다.

공개용 데이터에서는 다음 세 개의 가상 채널에서 발생한 Impression 로그를 방문으로 인정합니다.

| Channel | Event |
|---|---|
| home | impression |
| category_a | impression |
| category_b | impression |

동일한 날짜에 여러 번 Impression이 발생하더라도 방문 여부는 사용자와 일자 단위로 중복 제거합니다.

지정된 채널 이외의 행동이나 Click, Download 등의 이벤트는 방문 여부를 판단하는 데 사용하지 않습니다.

### 3.2 Weekly Cohort

각 전시 주차의 시작일을 기준으로 직전 84일간 방문 이력을 확인하고, 해당 주차 내에 처음 방문한 분석 대상 사용자를 선정합니다.

```text
Lookback Window             Cohort Week
Previous 12 Weeks           7 Days
─────────────────────────   ───────────
방문 이력 확인               분석 대상 선정
                                   ↓
                         사용자별 D0 정의
```

| 구분 | 정의 |
|---|---|
| Lookback Window | 주차 시작일 직전 84일 |
| Cohort Week | 주차 시작일부터 7일간 |
| D0 | 해당 주차 내 사용자별 최초 방문일 |
| Follow-up | 사용자별 D0 이후 21일까지 |

Lookback Window는 사용자별 D0가 아니라 **전시 주차 시작일을 기준으로 고정**합니다.

다음 주차의 코호트를 구성할 때는 Lookback Window와 분석 대상 주차를 함께 7일씩 이동합니다.

```text
W1  [ Previous 12 Weeks ] [ Cohort ] [ Follow-up ]
W2       [ Previous 12 Weeks ] [ Cohort ] [ Follow-up ]
W3            [ Previous 12 Weeks ] [ Cohort ] [ Follow-up ]
W4                 [ Previous 12 Weeks ] [ Cohort ] [ Follow-up ]
```

동일한 방문 정의를 적용하면 이전 주차에 선정된 사용자는 이후 주차의 Lookback Window에 포함되므로, 4개 연속 분석 주차에서는 동일 사용자가 신규 코호트에 중복 선정되지 않습니다.

### 3.3 User Segmentation

온보딩 콘텐츠의 단순 진입과 실질적인 탐색 행동을 구분하기 위해 콘텐츠 이용 종료 로그, Scroll Depth 및 Session Time을 활용했습니다.

| 조건 | 참여 기준 |
|---|---|
| 대상 콘텐츠 | 해당 주차의 온보딩 콘텐츠 |
| 행동 로그 | 콘텐츠 이용 종료 |
| Scroll Depth | 0이 아닌 경우 |
| Session Time | 300초 이하 |
| 판정 기간 | 해당 전시 주차 전체 |

위 조건을 모두 충족하는 이벤트가 한 번 이상 존재하면 참여자로 분류합니다.

Scroll Depth를 활용해 단순 진입 후 스크롤 없이 이탈한 사용자를 제외하고, 기존 Session Time 분석에서 수립한 이상치 제외 기준을 함께 적용했습니다.

관련 프로젝트: [Session Time 이상치 제거 기준 수립 및 시스템 적용](../03_sessiontime_quality/)

```mermaid
flowchart TD
    A[Weekly Cohort]
    B{주차 내 참여 조건 충족}
    C[Participated]
    D[Not Participated]

    A --> B
    B -->|Yes| C
    B -->|No| D
```

- **Participated:** 해당 주차 내 온보딩 참여 조건을 충족한 사용자
- **Not Participated:** 동일 코호트 내 참여 조건을 충족하지 않은 사용자

참여 여부는 D0에 한정하지 않고 해당 전시 주차 전체에서 판정합니다.

사용자 단위로 분류하므로 동일 주차에서 한 사용자가 두 세그먼트에 중복 포함되지 않습니다.

### 3.4 Range Retention

Range Retention은 사용자별 최초 방문일 이후 특정 기간 내에 한 번 이상 재방문한 사용자 비율입니다.

```text
D0       D1–D7       D8–D14       D15–D21
│        ├─────┤     ├──────┤     ├───────┤
│        Range 1     Range 2      Range 3
│
Activation
```

| Metric | Definition |
|---|---|
| DAY0 | 주차 및 세그먼트별 전체 코호트 사용자 수 |
| RANGE1 | D1–D7 내 1회 이상 재방문한 고유 사용자 수 |
| RANGE2 | D8–D14 내 1회 이상 재방문한 고유 사용자 수 |
| RANGE3 | D15–D21 내 1회 이상 재방문한 고유 사용자 수 |

```text
Range Retention (%) = Range Users / DAY0 × 100
```

집계 기준은 다음과 같습니다.

- 사용자별 D0를 기준으로 상대 경과일 계산
- 동일 구간 내 반복 방문은 한 명으로 집계
- 동일 사용자의 서로 다른 Range 중복 포함 허용
- 재방문하지 않은 사용자도 분모에 포함
- 모든 코호트 사용자의 D21까지 후속 관측

각 Range는 독립적인 관측 구간이며, 누적 리텐션이나 순차적인 퍼널을 의미하지 않습니다.

### 3.5 Activation Rate

앱마켓의 핵심 행동인 다운로드를 기준으로 최초 방문일의 Activation Rate를 정의했습니다.

```text
Activation Rate (%) =
D0 Download Users / DAY0 × 100
```

| 항목 | 집계 기준 |
|---|---|
| 핵심 행동 | 유효 다운로드 |
| 인정 기간 | 사용자별 D0 |
| 집계 단위 | Unique User |
| 인정 횟수 | 1회 이상 |
| 분모 | 주차 및 세그먼트별 전체 코호트 사용자 수 |

최초 방문일에 여러 앱을 다운로드한 사용자도 전체 Activation에는 한 명으로 집계합니다.

다운로드 재개에 해당하는 상태 및 분석 대상에서 제외한 채널의 이벤트는 유효 다운로드로 인정하지 않습니다.

공개용 데이터의 상세 필터와 NULL 처리 규칙은 [Data Contract](./docs/data_contract.md)에 정리했습니다.

추가로 고객사 요청에 따라 앱 및 콘텐츠별 다운로드 고유 사용자 수를 별도로 집계했습니다. 앱별 집계 결과를 합산하여 전체 Activation의 분자로 사용하지 않습니다.

---

## ⚙️ 4. Data Processing

공개용 SQL은 실제 업무에서 수행한 분석 방법론을 바탕으로 여러 주차를 일괄 집계할 수 있도록 신규 구현했습니다.

```mermaid
flowchart TD
    A[Raw Event Logs]
    B[Input Validation]
    C[Weekly Cohort and D0]
    D[User Segmentation]
    E[Range Retention]
    F[Activation Rate]
    G[Cohort Summary]

    A --> B
    B --> C
    C --> D
    D --> E
    D --> F
    E --> G
    F --> G
```

### SQL

| Step | SQL | Description |
|---|---|---|
| 00 | [Preflight](./sql/00_preflight.sql) | 주차, 콘텐츠 매핑, 관측 날짜 범위 검증 |
| 01 | [Weekly Cohort](./sql/01_weekly_cohort.sql) | 12주 Lookback 및 사용자별 D0 산출 |
| 02 | [User Segmentation](./sql/02_user_segmentation.sql) | 온보딩 참여군 및 미참여군 분류 |
| 03 | [Range Retention](./sql/03_range_retention.sql) | 사용자별 구간 재방문 여부 집계 |
| 04 | [Activation Rate](./sql/04_activation_rate.sql) | D0 다운로드 여부 집계 |
| 05 | [Cohort Summary](./sql/05_cohort_summary.sql) | 주차 및 세그먼트별 지표 통합 |
| 06 | [App Detail](./sql/06_app_detail_optional.sql) | 앱 및 콘텐츠별 다운로드 사용자 집계 |

사용자 단위의 Retention 및 Activation 여부를 먼저 산출한 뒤 주차와 세그먼트 기준으로 집계했습니다.

코호트 사용자가 없는 세그먼트도 요약 테이블에 유지하며, 분모가 0인 지표의 비율은 NULL로 반환합니다.

### Sample Data

공개용 테스트 데이터는 날짜 경계, 중복 이벤트, 유효 다운로드, 참여 조건 및 NULL 처리 등을 확인하기 위해 구성한 가상 행동 로그입니다.

실제 서비스의 사용자 행동 분포를 재현하거나 실제 분석 결과를 추정하기 위한 데이터는 아닙니다.

입력 테이블 구조 및 상세 실행 방법은 [Data Contract](./docs/data_contract.md)를 참고할 수 있습니다.

---

## ✅ 5. Outcome & Validation

### 실무 수행 결과

- 전시 주차별 코호트 및 사용자별 D0 정의
- 온보딩 참여군과 미참여군의 분석 기준 수립
- Range Retention 관측 구간을 D21까지 확장
- 다운로드 기반 Activation Rate 추가 설계
- Athena SQL을 활용한 지표 집계 및 고객사 결과 전달

당시 실제 분석 결과 수치와 후속 운영 적용 여부는 확인 가능한 자료가 없어 공개 자료에 포함하지 않았습니다.

### 공개용 SQL 검증

가상 로그를 활용해 다음 항목을 검증했습니다.

- Lookback 및 Retention 날짜 경계
- 주차별 코호트 중복 선정 방지
- 참여군 및 미참여군 분류
- 반복 방문 및 다운로드 중복 집계 방지
- NULL 처리 및 빈 세그먼트 유지
- Python 별도 구현과 SQL 집계 결과 대조

SQLite 기반 검증 및 SQL 조건을 의도적으로 변경하는 Mutation Testing을 활용해 집계 로직과 테스트의 오류 검출력을 확인했습니다.

검증 코드와 가상 결과 데이터는 다음 경로에서 확인할 수 있습니다.

- [SQL 검증 코드](./tests/verify.py)
- [Mutation Testing](./tests/mutation_test.py)
- [DuckDB 교차 검증 코드](./tests/duckdb_check.py)
- [코호트 요약 예제](./outputs/test_summary.csv)
- [앱별 다운로드 집계 예제](./outputs/test_app_detail.csv)

### Execution Guide

저장소를 내려받은 뒤 다음 명령어로 검증을 실행할 수 있습니다.

```bash
cd 05_cohort_retention

python tests/verify.py

python tests/mutation_test.py
```

기본 검증은 Python 표준 라이브러리만 사용합니다.

DuckDB 교차 검증을 실행하려면 추가 의존성을 설치합니다.

```bash
python -m pip install -r requirements-dev.txt

python tests/duckdb_check.py
```

공개용 SQL의 실제 Athena 및 Trino 실행과 대용량 성능 검증은 진행하지 않았습니다.

---

## 💡 6. Interpretation & Limitations

### Cohort Definition

12주간 방문 이력이 없는 사용자를 선정했으므로 생애 최초 방문자와 장기 미방문 후 복귀한 사용자를 완전히 구분할 수 없습니다.

또한 방문으로 인정하지 않은 채널의 활동은 과거 방문 이력에 포함되지 않습니다.

### Selection Bias

온보딩 참여 여부는 해당 주차 전체의 사용자 행동을 기준으로 분류합니다.

D0 이후 재방문하여 온보딩 콘텐츠에 참여한 사용자는 해당 방문이 Range Retention에도 포함될 수 있습니다.

따라서 참여군의 초기 재방문율에는 집단 분류 방식에 따른 편향이 발생할 수 있으며, 참여군과 미참여군의 지표 차이를 온보딩 콘텐츠의 인과적 효과로 해석하지 않습니다.

### Activation

Activation은 세션이나 이벤트 발생 순서가 아닌 날짜 단위로 집계합니다.

D0 다운로드가 온보딩 콘텐츠 참여 이후 발생했는지 또는 실제 설치 완료까지 이어졌는지는 확인할 수 없습니다.

### Data Quality & Performance

사전 검증은 분석 주차, 콘텐츠 매핑 및 이벤트의 관측 날짜 범위를 확인합니다.

중간 날짜의 로그 누락과 채널별 수집 완전성은 별도 검증이 필요합니다.

공개용 SQL은 분석 과정별 뷰를 연결하는 구조이므로 원천 로그가 반복 조회될 수 있습니다. 실제 대용량 환경에서는 날짜 파티션 필터 및 중간 집계 테이블 활용을 고려할 수 있으나, 성능 개선 효과는 검증하지 않았습니다.

---

## 📂 7. Repository Information

```text
05_cohort_retention/
├── README.md
├── sql/
├── tests/
├── outputs/
├── docs/
└── requirements-dev.txt
```

### SQL

주차별 코호트 선정, 참여군 분류, Range Retention, Activation Rate 및 통합 지표 집계

### Tests

가상 사용자 행동 로그, SQLite 검증, Python 별도 구현 대조, Mutation Testing 및 DuckDB 교차 검증

### Outputs

가상 로그를 활용한 코호트 요약 및 앱별 다운로드 집계 결과

### Documentation

입력 데이터 구조, 집계 조건, 날짜 범위 및 SQL 실행 순서

> 실제 회사 데이터, 내부 데이터베이스명, 사용자 식별자, 콘텐츠 식별자 및 실측 분석 결과는 포함하지 않습니다.

---

## 🛠 Tech Stack

`SQL` `Amazon Athena` `Python` `SQLite` `DuckDB` `Cohort Analysis` `Range Retention` `Activation` `User Segmentation`

---

[← Back to Data Analysis Portfolio](../)
