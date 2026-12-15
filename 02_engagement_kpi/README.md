# 📐 신규 매거진형 전시 탭 Engagement KPI 설계

> 방문자 수만으로는 파악하기 어려운 에디토리얼에 대한 사용자 반응을 행동 로그 기반으로 정의하고,  
> **Full / 1Depth / 2Depth Engagement 지표를 설계하여 정기 성과 리포트에 반영한 프로젝트**

---

## 📌 1. Project Overview

신규 매거진형 전시 탭은 에디토리얼을 통해 앱 탐색과 다운로드를 유도하며, 이용자 확대와 반복 방문 활성화를 목표로 운영되고 있었습니다.

초기에는 서비스 활성도를 측정하기 위해 Stickiness와 AU 활용을 검토했습니다. 하지만 매거진형 전시 탭의 특성상 Stickiness를 지속적으로 활용하기 어려웠으며, 단순 AU만으로는 **에디토리얼에 대한 사용자 반응과 앱 클릭 및 다운로드 등의 행동을 파악하기 어려운 한계**가 있었습니다.

이에 방문 여부뿐 아니라 전시 영역과 상세 에디토리얼 페이지에서 발생하는 사용자 행동을 기준으로 Engagement KPI를 설계했습니다.

| 항목 | 내용 |
|---|---|
| 분석 목적 | 매거진형 전시 탭의 사용자 행동 기반 Engagement KPI 설계 |
| 핵심 문제 | 단순 AU로는 에디토리얼에 대한 사용자 반응 파악에 한계 |
| 분석 기준 | 1Depth / 2Depth 행동 로그 |
| 핵심 행동 | Click / Download |
| 대표 KPI | Full Engagement |
| 세부 지표 | 1Depth Engagement / 2Depth Engagement |
| 집계 기준 | User × Date × Content → Weekly Unique User |
| 분석 도구 | SQL, Amazon Athena |
| 결과 | 해당 전시 탭의 내부 KPI 채택 및 정기 성과 리포트 반영 |

---

## ❓ 2. Problem & Design Approach

전시 탭 방문자 수인 AU는 전체 사용자 규모를 확인하기에는 유용하지만, **AU 증가가 곧 에디토리얼에 대한 적극적인 사용자 반응의 증가를 의미하지는 않습니다.**

```text
Service AU 증가
        ≠
Engagement 사용자 증가
```

같은 방문 사용자라도 에디토리얼에 대한 행동에는 차이가 있습니다.

- 에디토리얼 카드 노출
- 상세 에디토리얼 페이지 진입
- 앱 클릭 및 다운로드

따라서 지표 설계의 기준을 **“얼마나 많은 사용자가 방문했는가”**에서 **“전시 탭에서 적극적인 행동을 수행한 사용자가 얼마나 되는가”**로 확장했습니다.

전시 탭의 구조는 크게 1Depth와 2Depth로 구분했습니다.

```mermaid
flowchart LR
    A["1Depth<br/>에디토리얼 카드 전시 영역"]
    B["에디토리얼 카드 선택"]
    C["2Depth<br/>상세 에디토리얼 페이지"]
    D["Click / Download"]
    E["Download"]

    A --> B
    B --> C
    C --> D
    A --> E
```

- **1Depth**: 에디토리얼 카드가 전시되는 메인 영역
- **2Depth**: 에디토리얼의 상세 페이지
- **Light Action**: Impression / Enter
- **Active Action**: Click / Download

초기에는 2Depth 진입 이후 Impression 또는 Enter가 발생한 사용자를 별도의 `Reader`로 구분하는 방안도 검토했습니다.

다만 단순 진입 및 노출 로그만으로 실제 에디토리얼 열람 여부를 판단하기에는 한계가 있었기 때문에, 최종 Engagement KPI에서는 **사용자의 적극적인 행동을 확인할 수 있는 Click과 Download를 핵심 기준**으로 설정했습니다.

### Initial KPI Proposal & Validation

초기 KPI 설계 과정에서는 단순 AU를 세분화하여 사용자의 참여 수준을 구분할 수 있는지 검토했습니다.

이를 위해 매거진형 전시 탭의 1Depth와 2Depth에서 발생하는 행동을 Light Action(Impression, Enter)과 Active Action(Click, Download)으로 구분하고, 행동 조합에 따른 사용자 세그먼트를 정의했습니다.

초기에는 다음 세 가지 지표를 제안했습니다.

- **1Depth Engagement**: 2Depth 진입 없이 1Depth에서 Download가 발생한 사용자
- **Reader**: 2Depth 진입 후 Impression 또는 Enter 로그가 발생한 사용자
- **Full Engagement**: 1Depth 또는 2Depth에서 Click이나 Download가 발생한 사용자

정의한 조건을 바탕으로 실제 사용자 행동 로그를 집계하여 **2025년 W23, W24의 초기 Engagement 지표를 산출하고 고객사에 보고**했습니다.

이후 지표의 해석 가능성과 지속적인 집계 및 운영 활용 여부를 검토했습니다.

특히 Reader는 단순 진입 및 노출 로그만으로 실제 에디토리얼 열람 여부를 판단하기 어렵다는 한계가 있어 Scroll Depth 활용 여부를 추가로 검토했습니다. 1Depth Engagement 역시 앱 아이콘 클릭과 다운로드를 활용하는 방안을 검토하는 등 지표별 행동 조건을 조정했습니다.

이러한 검토를 거쳐 최종적으로는 Active Action을 중심으로 Full Engagement를 해당 전시 탭의 대표 KPI로 설정하고, 1Depth 및 2Depth Engagement를 세부 지표로 활용하는 구조로 정리했습니다.

---

## 🎯 3. Engagement KPI Definition

1Depth와 2Depth에서 발생한 행동 조합을 기준으로 세 가지 Engagement 지표를 설계했습니다.

이 중 **Full Engagement를 해당 전시 탭의 대표 참여 KPI**로 설정하고, 1Depth / 2Depth Engagement를 통해 화면 단계별 사용자 행동 특성을 추가로 파악할 수 있도록 구성했습니다.

| KPI | 행동 기준 | 의미 |
|---|---|---|
| **Full Engagement** | 1Depth 또는 2Depth에서 Click / Download | 하나 이상의 능동 행동을 수행한 전체 Engagement 사용자 |
| **1Depth Engagement** | 1Depth Download + 2Depth 행동 없음 | 2Depth 행동 기록 없이 1Depth에서 Download를 수행한 사용자 |
| **2Depth Engagement** | 1Depth Click + 2Depth Click / Download | 1Depth와 2Depth에서 정의된 행동 조건을 모두 충족한 사용자 |

### Full Engagement

전시 탭 내에서 하나 이상의 Active Action을 수행한 사용자

```text
1Depth Click / Download
        OR
2Depth Click / Download
```

단순 노출이나 상세 페이지 진입을 넘어 **에디토리얼에 대해 적극적인 반응을 보인 사용자 규모**를 확인하기 위한 대표 KPI입니다.

### 1Depth Engagement

1Depth에서 Download가 발생하고 2Depth 행동 기록이 없는 사용자

```text
1Depth Download
        AND
2Depth Action 없음
```

동일 사용자, 일자, 에디토리얼 카드를 기준으로 2Depth 행동 없이 전시 영역에서 Download를 수행한 사용자 규모를 확인하기 위한 지표입니다.

### 2Depth Engagement

1Depth에서 Click이 발생하고 2Depth에서도 Click 또는 Download가 발생한 사용자

```text
1Depth Click
        AND
2Depth Click / Download
```

동일 사용자, 일자, 에디토리얼 카드에서 1Depth와 2Depth의 능동 행동 조건을 모두 충족한 사용자 규모를 측정합니다.

---

## ⚙️ 4. Aggregation Logic

Engagement KPI는 이벤트 발생 횟수가 아니라 **조건을 만족한 사용자 수**를 기준으로 설계했습니다.

동일 사용자가 같은 에디토리얼에서 여러 번 행동하더라도 반복 이벤트 자체가 KPI를 증가시키지 않도록, 사용자 행동을 먼저 통합한 뒤 Engagement 조건을 적용했습니다.

집계 단위는 사용자, 일자, 에디토리얼 카드이며, 공개용 SQL에서는 카드 식별자를 `content_id`로 표현했습니다.

```text
Raw Event Log
        ↓
1Depth / 2Depth 구분
        ↓
User × Date × Content 단위 행동 집계
        ↓
1Depth / 2Depth Action 통합
        ↓
행동 조합 기반 Engagement Labeling
        ↓
Weekly Unique User 집계
```

SQL에서는 사용자별로 각 Depth에서 발생한 행동을 하나의 행동 집합으로 구성했습니다.

```sql
ARRAY_AGG(DISTINCT event_type)
FILTER (WHERE depth = 'depth_1')

ARRAY_AGG(DISTINCT event_type)
FILTER (WHERE depth = 'depth_2')
```

이후 행동 조합을 기준으로 세 가지 Engagement 조건을 적용했습니다.

```text
Full Engagement
→ 1Depth Active Action OR 2Depth Active Action

1Depth Engagement
→ 1Depth Download AND 2Depth Action 없음

2Depth Engagement
→ 1Depth Click AND 2Depth Active Action
```

최종 지표는 각 조건을 만족한 사용자를 주간 Unique User 기준으로 집계했습니다.

```sql
COUNT(DISTINCT full_engagement_user)
COUNT(DISTINCT first_engagement_user)
COUNT(DISTINCT second_depth_engagement_user)
```

이를 통해 단순 이벤트량보다 **실제 Engagement 조건을 충족한 사용자 규모**를 지속적으로 확인할 수 있도록 구성했습니다.

### Aggregation Rules & Interpretation

- 사용자 × 일자 × 에디토리얼 카드 단위에서 행동 조건 충족 여부를 판별합니다.
- 이벤트 발생 순서를 검증하는 순차 퍼널 분석은 아닙니다.
- 동일 사용자는 각 KPI에서 주간 기준 한 번만 집계합니다.
- 서로 다른 일자 또는 에디토리얼 카드에서 각 조건을 충족하면 동일 사용자가 1Depth Engagement와 2Depth Engagement에 모두 포함될 수 있습니다.
- Full Engagement는 1Depth Engagement와 2Depth Engagement의 단순 합계가 아닙니다.

---

## 🤝 5. Stakeholder Validation

초기 Engagement 지표와 샘플 결과를 산출한 이후 고객사 담당자와 지표 정의 및 활용 방향을 검토했습니다.

논의 과정에서는 세 가지 Engagement 지표의 정의뿐 아니라 **실제 정기 리포트에서 지속적으로 활용할 수 있는지**를 함께 확인했습니다.

### Full Engagement 중심 모니터링

해당 전시 탭의 사용자 반응을 대표하는 지표로 **Full Engagement를 중심으로 모니터링**하고, 1Depth / 2Depth Engagement를 통해 화면 단계별 행동 특성을 추가로 파악하는 구조로 정리했습니다.

```text
대표 KPI
Full Engagement

세부 Engagement
1Depth Engagement
2Depth Engagement
```

### KPI Definition Refinement

1Depth Engagement는 설계 과정에서 다음 두 기준을 비교했습니다.

```text
1Depth Download

vs.

1Depth Click + Download
```

Click까지 포함할 경우 Full Engagement와 지표의 역할이 유사해질 가능성이 있었기 때문에, 지표별 역할을 구분할 수 있도록 조건을 검토했습니다.

최종적으로 기존 지표 정의를 유지하여 **2Depth 행동이 없고 1Depth에서 Download가 발생한 사용자**를 1Depth Engagement로 분리했습니다.

---

## ✅ 6. Outcome

Engagement KPI 설계를 통해 신규 매거진형 전시 탭의 성과를 방문자 규모뿐 아니라 에디토리얼에 대한 사용자 행동으로도 측정할 수 있도록 구성했습니다.

```mermaid
flowchart LR
    A["AU 활용 검토 및<br/>한계 파악"]
    B["1Depth / 2Depth<br/>행동 구조 분석"]
    C["3개 Engagement<br/>지표 설계"]
    D["고객사 검토"]
    E["지표 정의 확정"]
    F["정기 성과<br/>리포트 반영"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
```

최종 운영 구조는 다음과 같습니다.

```text
대표 KPI
Full Engagement

세부 Engagement
1Depth Engagement
2Depth Engagement
```

고객사 검토 후 **Full Engagement를 해당 전시 탭의 내부 KPI로 채택**하고, 1Depth 및 2Depth Engagement와 함께 정기 성과 리포트에 반영했습니다.

이후 주간 성과 모니터링과 개별 에디토리얼 단위 분석에도 동일한 집계 로직을 활용했습니다.

이 프로젝트에서는 매거진형 전시 탭의 서비스 특성을 고려하여 기존 방문자 수 중심 지표의 한계를 검토하고, 사용자 행동 기반의 성과 측정 기준을 설계해 실제 운영에 반영한 과정에 초점을 두었습니다.

---

## 📂 7. Repository Information

### SQL

```text
sql/
└── engagement_metric.sql
```

Full / 1Depth / 2Depth Engagement를 주간 고유 사용자 기준으로 산출하기 위한 공개용 SQL입니다.

정규화된 사용자 행동 로그를 입력으로 가정하며, 실제 업무의 내부 이벤트 매핑 및 세부 예외 처리 로직은 공개 범위에서 제외했습니다.

사용자 행동 로그 통합, 행동 조합 기반 Engagement 조건 적용 및 주간 고유 사용자 집계 구조는 실제 분석 방식을 유지했습니다.

---

## 🛠 Tech Stack

`SQL`  `Event Log Analysis` `KPI Design` `User Segmentation` `User Behavior Analysis`

---

[← Back to Data Analysis Portfolio](../)
