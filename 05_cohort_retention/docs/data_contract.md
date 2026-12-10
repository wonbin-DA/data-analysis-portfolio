
# 📋 Data Contract & Execution Guide

온보딩 사용자 코호트 분석에 필요한 입력 데이터 구조, 지표별 집계 기준 및 SQL 실행 순서를 정리한 문서입니다.

공개용 SQL은 실제 업무에서 수행한 분석 방법론을 기반으로 새롭게 작성했으며, 실제 회사 데이터와 내부 SQL은 포함하지 않습니다.

---

## 📌 1. Input Tables

### Schema Definition

| Table | Column | Data Type | Description |
|---|---|---|---|
| analysis_weeks | week_start | DATE | 분석 대상 주차의 시작일 |
| onboarding_contents | week_start | DATE | 온보딩 콘텐츠 전시 주차의 시작일 |
| onboarding_contents | content_id | VARCHAR | 온보딩 콘텐츠 식별자 |
| events | user_id | VARCHAR | 사용자 식별자 |
| events | event_date | DATE | 이벤트 발생 일자 |
| events | event_type | VARCHAR | Impression, Click, 콘텐츠 이용 종료, Download 등의 행동 유형 |
| events | channel | VARCHAR | 이벤트 발생 채널 |
| events | content_id | VARCHAR | 콘텐츠 식별자 |
| events | scroll_depth | DOUBLE | 콘텐츠 스크롤 깊이 |
| events | session_time_ms | BIGINT | 콘텐츠 체류시간 (밀리초) |
| events | app_id | VARCHAR | 앱 식별자 |
| events | download_status | VARCHAR | 다운로드 상태 |

### Data Grain

| Table | 집계 및 관리 단위 |
|---|---|
| analysis_weeks | Week |
| onboarding_contents | Week × Content |
| events | 개별 사용자 행동 이벤트 |

분석 대상 주차는 7일 간격으로 연속 구성하며, 주차별 온보딩 콘텐츠 매핑 정보가 필요합니다.

사용자 행동 로그는 동일한 분석 대상 시장 및 사용자 모집단을 기준으로 구성되어 있다고 가정합니다.

주차 시작일과 이벤트 발생 일자는 동일한 서비스 시간대의 날짜 기준을 사용합니다.

> 테이블명, 컬럼명, 채널명 및 이벤트 값은 실제 내부 정보를 노출하지 않도록 공개용으로 재구성했습니다.

---

## 👤 2. Visit Definition

서비스 방문은 지정된 주요 채널에서 Impression이 한 번 이상 발생한 경우로 정의합니다.

공개용 SQL에서는 다음과 같은 가상의 채널을 사용합니다.

| Channel | Event Type |
|---|---|
| home | impression |
| category_a | impression |
| category_b | impression |

채널명은 대소문자를 구분하지 않으며, 이벤트 유형은 대소문자를 구분합니다.

지정된 채널 이외의 행동과 Click, Download 등의 이벤트는 방문으로 집계하지 않습니다.

동일한 사용자가 같은 날짜에 여러 번 방문하더라도 사용자와 일자 단위로 중복을 제거합니다.

```text
Raw Event Logs
      ↓
방문 조건을 충족하는 Impression 추출
      ↓
User × Date 단위 중복 제거
      ↓
사용자별 방문 일자 구성
```

동일한 방문 정의를 다음 분석 과정에 일관되게 적용합니다.

- 과거 방문 이력 확인
- 주차별 코호트 선정
- 사용자별 D0 정의
- D0 이후 재방문 여부 집계

사용자 식별자가 NULL인 이벤트는 분석 대상에서 제외합니다.

---

## 📅 3. Weekly Cohort Definition

분석 대상 주차의 시작일을 `w`로 정의합니다.

| Window | Date Range |
|---|---|
| Lookback Window | w - 84일부터 w - 1일까지 |
| Cohort Week | w일부터 w + 6일까지 |
| Required Follow-up | 최소 w + 27일까지 |

다음 두 조건을 모두 충족하는 사용자를 해당 주차의 코호트로 선정합니다.

1. 주차 시작일 직전 84일 동안 방문 이력이 없는 사용자
2. 해당 전시 주차 내 방문이 한 번 이상 발생한 사용자

해당 주차 내 최초 방문일을 사용자별 D0로 정의합니다.

```text
Lookback Window              Cohort Week
Previous 12 Weeks            7 Days

[ w-84 to w-1 ]              [ w to w+6 ]

직전 방문 이력 없음      +    해당 주차 내 방문
                                    ↓
                            사용자별 D0 정의
```

Lookback Window는 사용자별 D0가 아닌 **전시 주차 시작일을 기준으로 고정**합니다.

### Cohort Grain

```text
Week × User
```

동일한 주차에서 한 사용자는 한 번만 코호트에 포함됩니다.

연속된 4개 주차를 분석하는 경우, 이전 주차에 선정된 사용자의 방문 이력이 이후 주차의 Lookback Window에 포함되므로 동일한 사용자가 여러 코호트에 중복 선정되지 않습니다.

다만 장기간의 분석에서는 사용자가 다시 충분한 미방문 기간을 충족할 경우 이후 코호트에 포함될 수 있습니다.

### Follow-up Window

모든 코호트 사용자의 D21까지 재방문 여부를 확인할 수 있도록 충분한 관측 기간이 필요합니다.

가장 늦게 방문한 사용자의 D0는 `w + 6`이므로, 해당 사용자의 D21까지 관측하려면 최소 `w + 27`까지의 로그가 필요합니다.

```text
Latest D0 = w + 6

Required Follow-up = w + 6 + 21

                   = w + 27
```

이 코호트 정의는 생애 최초 방문자를 직접 식별하는 방식이 아니므로 장기 미방문 후 복귀한 사용자도 포함할 수 있습니다.

---

## 🔀 4. User Segmentation

주차별 코호트 사용자를 온보딩 콘텐츠 참여 여부에 따라 두 개의 세그먼트로 구분합니다.

### Participation Rule

다음 조건을 모두 충족하는 이벤트가 한 번 이상 존재하면 온보딩 참여자로 분류합니다.

| Condition | Rule |
|---|---|
| 대상 콘텐츠 | 해당 주차에 매핑된 온보딩 콘텐츠 |
| 이벤트 유형 | content_exit |
| Scroll Depth | 0이 아닌 경우 |
| Session Time | 300초 이하 |
| 판정 기간 | 해당 전시 주차 전체 |

주요 SQL 조건은 다음과 같습니다.

```sql
event_type = 'content_exit'
AND COALESCE(scroll_depth, 0) <> 0
AND session_time_ms <= 300000
```

Scroll Depth와 Session Time 조건은 동일한 이벤트에서 충족되어야 합니다.

Scroll Depth가 NULL인 경우에는 0으로 처리하며, Session Time이 NULL인 이벤트는 참여 조건을 충족하지 않습니다.

Session Time은 밀리초 단위로 비교하여 정수 나눗셈에 따른 경계값 오차를 방지합니다.

### Segment Definition

```mermaid
flowchart TD
    A[Weekly Cohort]
    B{Participation Rule 충족}
    C[Participated]
    D[Not Participated]

    A --> B
    B -->|Yes| C
    B -->|No| D
```

- **Participated:** 해당 주차 내 온보딩 참여 조건을 충족한 사용자
- **Not Participated:** 동일 코호트 내 참여 조건을 충족하지 않은 사용자

참여 여부는 D0에 한정하지 않고 해당 주차 전체에서 판정합니다.

사용자 단위로 분류하므로 동일 주차에서 한 사용자가 두 세그먼트에 중복 포함되지 않습니다.

음수 Scroll Depth 및 음수 Session Time은 정상 입력 범위에서 제외하며, 실제 데이터 처리 환경에서는 별도의 품질 검증 기준이 필요합니다.

Session Time 제외 기준과 관련된 분석은 다음 프로젝트에서 확인할 수 있습니다.

[Session Time 이상치 제거 기준 수립 및 시스템 적용](../../03_sessiontime_quality/)

---

## 🎯 5. Range Retention

Range Retention은 사용자별 최초 방문일 이후 특정 기간 내에 한 번 이상 재방문한 사용자 비율입니다.

### Metric Definition

| Metric | Observation Window |
|---|---|
| Range 1 | D1–D7 |
| Range 2 | D8–D14 |
| Range 3 | D15–D21 |

```text
D0       D1–D7       D8–D14       D15–D21
│        ├─────┤     ├──────┤     ├───────┤
│        Range 1     Range 2      Range 3
│
Cohort Entry
```

각 구간의 재방문 여부는 사용자 단위의 이진 플래그로 산출합니다.

| Flag | Definition |
|---|---|
| 1 | 해당 구간 내 재방문이 한 번 이상 발생 |
| 0 | 해당 구간 내 재방문이 발생하지 않음 |

### Calculation

```text
Range Retention (%) =
해당 구간 내 재방문 고유 사용자 수
/ 전체 코호트 사용자 수
× 100
```

분모는 해당 주차 및 세그먼트에 포함된 전체 코호트 사용자 수입니다.

### Aggregation Rules

- 사용자별 D0 기준 상대 경과일 계산
- 동일 구간 내 반복 방문은 한 명으로 집계
- 서로 다른 Range 간 사용자 중복 포함 허용
- 재방문하지 않은 사용자도 분모에 포함
- 모든 코호트 사용자의 D21까지 관측

각 Range는 별도로 측정하는 재방문 구간이며, 누적 리텐션이나 순차적인 퍼널을 의미하지 않습니다.

---

## 📥 6. Activation Rate

앱마켓의 핵심 행동인 다운로드를 기준으로 사용자별 최초 방문일의 Activation Rate를 산출합니다.

### Download Definition

다음 조건을 충족하는 다운로드 이벤트를 집계합니다.

```sql
event_type = 'download'
AND LOWER(channel) <> 'excluded_surface'
AND download_status NOT IN ('RETRY_USER', 'RETRY_SYSTEM')
```

다운로드 발생 일자는 해당 사용자의 D0와 일치해야 합니다.

### Aggregation Rules

| Condition | Activation 인정 여부 |
|---|---|
| D0 유효 다운로드 | 인정 |
| D0 다운로드 여러 건 | 사용자 기준 한 명으로 집계 |
| D0 이전 또는 이후 다운로드 | 제외 |
| 제외 대상 채널 | 제외 |
| 다운로드 재개 상태 | 제외 |
| NULL Channel | 제외 |
| NULL Download Status | 제외 |
| 빈 문자열 Channel 또는 Status | 현재 공개용 SQL 조건상 인정 |
| NULL App ID | 나머지 조건 충족 시 인정 |

채널명은 대소문자를 구분하지 않으며, 다운로드 상태는 대소문자를 구분합니다.

빈 문자열과 누락된 앱 식별자는 실제 데이터 처리 환경에서 별도의 품질 기준을 적용할 수 있습니다.

### Calculation

```text
Activation Rate (%) =
D0 유효 다운로드 고유 사용자 수
/ 전체 코호트 사용자 수
× 100
```

분모는 Range Retention과 동일하게 해당 주차 및 세그먼트에 포함된 전체 코호트 사용자 수를 사용합니다.

### App Detail

전체 Activation 집계와 별도로 앱 및 콘텐츠별 다운로드 고유 사용자 수를 산출합니다.

```text
Week × Segment × App × Content
```

한 사용자가 여러 앱을 다운로드할 수 있으므로 앱별 고유 사용자 수를 단순 합산하여 전체 Activation의 분자로 사용하지 않습니다.

Activation은 유효 다운로드 행동을 측정하는 지표이며, 실제 앱 설치 완료 여부를 의미하지 않습니다.

---

## ⚙️ 7. SQL Execution Guide

SQL은 입력 데이터 확인, 코호트 선정, 사용자 분류, 지표 집계 순서로 구성합니다.

### Step 00. Input Validation

[00_preflight.sql](../sql/00_preflight.sql)

분석을 실행하기 전에 다음 항목을 확인합니다.

- 분석 대상 주차 존재 여부
- 주차 시작일 NULL 여부
- 중복 주차 및 비연속 주차 여부
- 온보딩 콘텐츠 매핑 누락 여부
- Lookback 관측 기간 충족 여부
- D21 후속 관측 기간 충족 여부

검증 쿼리에서 결과가 반환되지 않는 경우 다음 집계 단계로 진행합니다.

관측 기간은 이벤트 발생 일자의 최솟값과 최댓값을 기준으로 확인합니다.

중간 날짜의 로그 누락이나 채널별 수집 완전성까지 보장하는 것은 아니므로 별도의 사전 확인이 필요합니다.

### Step 01–04. Analytical Views

다음 순서에 따라 분석용 View를 생성합니다.

| SQL | View Name | Description |
|---|---|---|
| [01_weekly_cohort.sql](../sql/01_weekly_cohort.sql) | weekly_cohort | 주차별 코호트 및 사용자별 D0 산출 |
| [02_user_segmentation.sql](../sql/02_user_segmentation.sql) | segmented_cohort | 온보딩 참여군 및 미참여군 분류 |
| [03_range_retention.sql](../sql/03_range_retention.sql) | range_retention | 사용자별 구간 재방문 여부 집계 |
| [04_activation_rate.sql](../sql/04_activation_rate.sql) | activation_flags | 사용자별 D0 다운로드 여부 집계 |

Athena에서 입력 테이블을 구성한 뒤 각 SQL 파일의 SELECT 또는 CTE 구문을 활용해 View를 생성하는 구조입니다.

```sql
CREATE OR REPLACE VIEW view_name AS
-- 해당 SQL 파일의 SELECT 또는 CTE 구문
```

실제 실행 전에는 사용 환경에 따른 데이터 타입, 테이블 경로, SQL 문법 및 권한 등을 확인해야 합니다.

### Step 05–06. Output Queries

| SQL | Description |
|---|---|
| [05_cohort_summary.sql](../sql/05_cohort_summary.sql) | 주차 및 세그먼트별 코호트 지표 통합 |
| [06_app_detail_optional.sql](../sql/06_app_detail_optional.sql) | 앱 및 콘텐츠별 다운로드 사용자 집계 |

앱별 상세 집계는 분석 목적에 따라 선택적으로 실행할 수 있습니다.

### Processing Flow

```mermaid
flowchart TD
    A[Raw Event Logs]
    B[Input Validation]
    C[Weekly Cohort]
    D[User Segmentation]
    E[Range Retention]
    F[Activation]
    G[Cohort Summary]
    H[App Detail]

    A --> B
    B --> C
    C --> D
    D --> E
    D --> F
    E --> G
    F --> G
    D --> H
```

### Output Schema

최종 코호트 요약 테이블은 주차 및 세그먼트 단위로 구성합니다.

| Column | Description |
|---|---|
| week_start | 코호트 주차 시작일 |
| segment | 온보딩 참여 여부 |
| day0 | 전체 코호트 고유 사용자 수 |
| range1_users | D1–D7 재방문 고유 사용자 수 |
| range2_users | D8–D14 재방문 고유 사용자 수 |
| range3_users | D15–D21 재방문 고유 사용자 수 |
| activated_users | D0 유효 다운로드 고유 사용자 수 |
| range1_pct | Range 1 Retention (%) |
| range2_pct | Range 2 Retention (%) |
| range3_pct | Range 3 Retention (%) |
| activation_pct | Activation Rate (%) |

코호트 사용자가 없는 세그먼트도 결과 테이블에 유지합니다.

사용자 수는 0으로 표시하고, 분모가 0인 비율 지표는 NULL로 반환합니다.

---

## 💡 8. Interpretation & Limitations

### Cohort Definition

직전 12주 동안 방문 이력이 없는 사용자를 대상으로 분석하므로 생애 최초 방문자와 장기 미방문 후 복귀한 사용자를 완전히 구분할 수 없습니다.

방문 조건에 포함되지 않은 채널의 활동은 과거 방문 및 재방문 이력에서 제외됩니다.

### Selection Bias

온보딩 참여 여부는 D0가 아닌 해당 주차 전체의 행동을 기반으로 분류합니다.

따라서 D0 이후 재방문하여 온보딩 콘텐츠에 참여한 사용자는 해당 재방문이 Range Retention에도 포함될 수 있습니다.

집단 분류 방식에 따른 편향이 발생할 수 있으므로 참여군과 미참여군의 지표 차이를 온보딩 콘텐츠의 인과적 효과로 해석하지 않습니다.

### Activation Measurement

Activation은 이벤트 발생 순서가 아닌 날짜 단위로 집계합니다.

D0에 발생한 다운로드가 실제 최초 방문 이벤트 이후에 발생했는지, 또는 온보딩 참여 이후에 발생했는지는 확인할 수 없습니다.

### Data Completeness

사전 검증은 분석 주차, 콘텐츠 매핑 및 이벤트의 관측 날짜 범위를 확인합니다.

관측 기간 내 로그 누락, 이벤트 수집 오류 및 채널별 데이터 완전성은 별도로 확인해야 합니다.

### Query Performance

공개용 SQL은 분석 단계별 View를 연결하는 구조이므로 원천 이벤트 로그가 반복 조회될 수 있습니다.

실제 대용량 분석 환경에서는 날짜 파티션 필터, 중간 집계 테이블 및 데이터 스캔 범위 최적화 등을 고려할 수 있습니다.

공개용 SQL의 Athena 및 Trino 직접 실행과 대용량 환경에서의 성능은 별도로 검증하지 않았습니다.

### Project Scope

본 프로젝트는 실무에서 수행한 온보딩 사용자 코호트 분석의 지표 설계, 사용자 분류 기준 및 SQL 집계 구조를 정리하는 데 목적이 있습니다.

실제 분석 결과 수치, 내부 업무 데이터 및 당시 사용한 원본 SQL은 포함하지 않습니다.

---

[← Back to Project README](../README.md)

[← Back to Data Analysis Portfolio](../../)
