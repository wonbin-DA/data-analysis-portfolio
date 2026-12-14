# 📋 Data Contract & Execution Guide

온보딩 사용자 코호트 분석에 필요한 입력 데이터 구조, 지표별 집계 기준 및 SQL 실행 순서를 정리한 문서입니다.

공개용 SQL은 실제 업무에서 수행한 분석 방법을 바탕으로 재구현했으며, 실제 회사 데이터와 내부 SQL은 포함하지 않습니다.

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
| events | event_type | VARCHAR | 사용자 행동 유형 |
| events | channel | VARCHAR | 이벤트 발생 채널 |
| events | content_id | VARCHAR | 콘텐츠 식별자 |
| events | scroll_depth | DOUBLE | 콘텐츠 스크롤 깊이 |
| events | session_time_ms | BIGINT | 콘텐츠 체류시간 (밀리초) |
| events | download_status | VARCHAR | 다운로드 상태 |

### Data Grain

| Table | 집계 및 관리 단위 |
|---|---|
| analysis_weeks | Week |
| onboarding_contents | Week × Content |
| events | 개별 사용자 행동 이벤트 |

### Input Requirements

- 분석 대상 주차는 중복 및 NULL 없이 7일 간격으로 구성
- 주차별 온보딩 콘텐츠 매핑 정보 필요
- 동일한 분석 대상 시장 및 사용자 모집단의 행동 로그 사용
- 주차 시작일과 이벤트 발생 일자에 동일한 서비스 시간대 적용
- Scroll Depth와 Session Time은 음수가 아닌 정상적인 측정값을 전제로 함

> 테이블명, 컬럼명, 채널명 및 이벤트 값은 실제 내부 정보를 노출하지 않도록 공개용으로 재구성했습니다.

---

## 👤 2. Visit Definition

서비스 방문은 세 개의 주요 채널에서 Impression이 한 번 이상 발생한 경우로 정의합니다.

| Channel | Event Type |
|---|---|
| home | impression |
| category_a | impression |
| category_b | impression |

### SQL Conditions

```sql
user_id IS NOT NULL
AND event_type = 'impression'
AND LOWER(channel) IN (
    'home',
    'category_a',
    'category_b'
)
```

### Aggregation Rules

- 사용자와 일자 단위로 방문 기록 중복 제거
- 채널명은 대소문자를 구분하지 않음
- 이벤트 유형은 대소문자를 구분함
- 지정된 채널 이외의 행동 및 Click, Download 이벤트는 방문으로 집계하지 않음
- 과거 방문 이력, 코호트 선정, D0 정의 및 재방문 집계에 동일한 방문 기준 적용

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

Lookback Window는 사용자별 D0가 아닌 전시 주차 시작일을 기준으로 고정합니다.

### Cohort Grain

```text
Week × User
```

동일한 주차에서 한 사용자는 한 번만 코호트에 포함됩니다.

이전 주차의 방문 이력이 이후 주차의 Lookback Window에 포함되는 동안에는 동일 사용자가 다시 선정되지 않습니다.

장기간의 분석에서는 사용자가 다시 미방문 기간 조건을 충족할 경우 이후 코호트에 포함될 수 있습니다.

### Follow-up Window

가장 늦게 방문한 사용자의 D0는 `w + 6`이므로 모든 코호트 사용자의 D21까지 관측하려면 최소 `w + 27`까지의 로그가 필요합니다.

```text
Latest D0 = w + 6

Required Follow-up = w + 6 + 21
                   = w + 27
```

---

## 🔀 4. User Segmentation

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

Session Time은 밀리초 단위로 비교합니다.

### Segment Definition

| Segment | Definition |
|---|---|
| participated | 해당 주차 내 온보딩 참여 조건을 충족한 사용자 |
| not_participated | 동일 코호트 내 참여 조건을 충족하지 않은 사용자 |

공개용 SQL은 전체 코호트를 기준으로 주차와 사용자 식별자를 연결하여 참여 여부를 분류합니다.

따라서 동일 주차에서 한 사용자가 두 세그먼트에 중복 포함되지 않습니다.

Scroll Depth와 Session Time의 음수 값은 현재 SQL에서 별도로 필터링하지 않으며, 입력 데이터의 품질 관리 대상으로 구분합니다.

Session Time 300초 이하 기준은 기존 분석 업무에 적용하던 기준을 사용했습니다.

관련 프로젝트: [Session Time 이상치 제거 기준 수립 및 시스템 적용](../../03_sessiontime_quality/)

---

## 🎯 5. Range Retention

### Metric Definition

| Metric | Observation Window |
|---|---|
| Range 1 | D1–D7 |
| Range 2 | D8–D14 |
| Range 3 | D15–D21 |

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

### Aggregation Rules

- 사용자별 D0 기준 상대 경과일 계산
- 동일 구간 내 반복 방문은 한 명으로 집계
- 서로 다른 Range 간 사용자 중복 포함 허용
- 재방문하지 않은 사용자도 분모에 포함
- 주차 및 세그먼트별 전체 코호트 사용자 수를 분모로 사용
- 모든 코호트 사용자의 D21까지 관측

각 Range는 별도로 측정하는 재방문 구간이며, 누적 리텐션이나 순차적인 퍼널을 의미하지 않습니다.

---

## 📥 6. Activation Rate

### Download Definition

사용자별 최초 방문일에 다음 조건을 충족하는 다운로드 이벤트를 집계합니다.

```sql
event_type = 'download'
AND LOWER(channel) <> 'excluded_surface'
AND download_status NOT IN (
    'RETRY_USER',
    'RETRY_SYSTEM'
)
```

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
| 빈 문자열 Channel 또는 Status | 현재 SQL 조건상 인정 |

채널명은 대소문자를 구분하지 않으며, 다운로드 상태는 대소문자를 구분합니다.

빈 문자열 등 비정상적인 입력값은 별도의 데이터 품질 관리 대상으로 구분합니다.

### Calculation

```text
Activation Rate (%) =
D0 유효 다운로드 고유 사용자 수
/ 전체 코호트 사용자 수
× 100
```

분모는 Range Retention과 동일하게 해당 주차 및 세그먼트에 포함된 전체 코호트 사용자 수를 사용합니다.

Activation은 날짜 단위의 유효 다운로드 행동을 측정하며, 실제 앱 설치 완료 여부를 의미하지 않습니다.

---

## ⚙️ 7. SQL Execution Guide

### Analytical Views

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

### Output Query

| SQL | Description |
|---|---|
| [05_cohort_summary.sql](../sql/05_cohort_summary.sql) | 주차 및 세그먼트별 코호트 지표 통합 |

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

가상 집계 결과: [Sample Output](../outputs/test_summary.csv)

---

## 💡 8. Data Quality & Performance

### Data Completeness

분석에 필요한 전체 Lookback 및 Follow-up 기간의 로그가 확보되어 있어야 합니다.

관측 기간 내 로그 누락, 이벤트 수집 오류 및 채널별 데이터 완전성은 별도로 확인해야 합니다.

### Query Performance

공개용 SQL은 분석 단계별 View를 연결하는 구조이므로 원천 이벤트 로그가 반복 조회될 수 있습니다.

실제 대용량 분석 환경에서는 날짜 파티션 필터 및 중간 집계 테이블 활용 등을 고려할 수 있습니다.

공개용 SQL의 Athena 및 Trino 직접 실행과 대용량 환경에서의 성능은 별도로 검증하지 않았습니다.

분석 결과의 해석과 방법론적 한계는 [Project README](../README.md)를 참고할 수 있습니다.

---

[← Back to Project README](../README.md)

[← Back to Data Analysis Portfolio](../../)
