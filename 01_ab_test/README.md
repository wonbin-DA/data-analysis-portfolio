# 🧪 운영 기준 전환 A/B Test

> 기존 매출 중심 운영 기준과 신규 사용자 활성도 기반 기준을 비교하여,  
> **Click → Download 전환율(CVR)과 다운로드 성과 개선 여부를 검증한 A/B Test 진행**
---

## 📌 1. Project Overview

본 프로젝트는 기존 전시 운영 기준의 개선 가능성을 데이터로 검토하고, 고객사 제안부터 A/B Test 설계 및 검증, 정식 운영 기준 변경까지 진행한 프로젝트입니다.

글로벌 앱마켓 내 전시 영역은 콘텐츠 노출을 통한 다운로드 확대를 주요 목표로 운영되고 있었습니다.
다만 실험 대상 구좌의 기존 앱리스트 선정 기준은 매출 지표 중심으로 구성되어 있어, 운영 목표와 선정 기준 간 정합성을 검토할 필요가 있었습니다.

이에 **신규 사용자 활성도를 반영한 운영 기준이 기존 기준보다 실제 다운로드 전환에 유리한지 검증**하기 위해 한국과 브라질을 대상으로 A/B Test를 설계하고 분석했습니다.

| 항목 | 내용 |
|---|---|
| 분석 목적 | 신규 운영 기준의 CVR 및 Download 개선 여부 검증 |
| 실험 국가 | Korea / Brazil |
| 실험 기간 | Korea 8주 / Brazil 4주 |
| 기존 기준 | ARPU 기반 |
| 신규 기준 | NAU 비율 기반 |
| 핵심 지표 | CVR = Download / Click |
| 가드레일 지표 | 전시 Download |
| 분석 도구 | SQL, Python |
| 주 검정 | Proportion Z-Test |
| 보조 검증 | Fisher Exact Test |
---
### Project Process

**1. 사전 분석 및 개선안 제안**
- 기존 ARPU 중심의 콘텐츠 선정 기준이 전시 다운로드 확대라는 운영 목표에 적합한지 검토
- 과거 8주간의 전시 데이터를 활용해 NAU 상위 및 하위 콘텐츠 그룹의 Click과 Download 성과 비교
- 통계 검정 결과, Click에서는 유의한 차이가 없었으나 Download에서는 NAU 상위 그룹이 유의하게 높은 성과를 보임
- 분석 결과를 근거로 NAU 비율 중심의 신규 운영 기준을 설계하고 A/B Test 진행 제안

[사전 제안 보고서 확인 (Excel)](./reports/proposal_report_sample.xlsx)

**2. 고객사 협의 및 제안 승인**
- 사전 분석 결과와 신규 운영 기준을 제안 보고서로 작성
- 고객사 전시셀과 개선안 및 실험 필요성을 협의하고 A/B Test 진행 승인

**3. 실험 설계 및 내부 협업**
- 실험군과 대조군의 단말군을 분리하고, 실험 전후반에 운영 기준을 교차 적용하는 Cross-over 방식 설계
- 한국 8주, 브라질 4주 실험 계획 수립
- 실험 설계 및 운영 계획을 협력사 내부 기획팀과 전시팀에 공유하여 전시 운영 진행

**4. A/B Test 결과 분석 및 보고**
- 국가별 CVR을 핵심 지표로 설정하고 전시 Download를 가드레일 지표로 활용
- Proportion Z-Test와 Fisher Exact Test를 통해 신규 운영 기준의 성과 차이 검증
- 한국 CVR 54%, 브라질 CVR 73% 개선 및 전시 Download 증가 확인
- 실험 결과 보고서를 작성하고 NAU 기반 운영 기준으로의 변경 제안

[A/B Test 결과 보고서 확인 (Excel)](./reports/ab_test_result_report_sample.xlsx)

**5. 정식 운영 기준 전환**
- 한국과 브라질의 실험 결과를 근거로 신규 운영 기준 제안
- 고객사 승인 후 NAU Ratio 기반 선정 기준 정식 채택 및 전 권역 확대 적용
- 주간 데이터 추출 및 앱리스트 선정 프로세스를 수립하여 정기 운영에 적용
- 한국과 브라질의 후속 전시 성과 모니터링

---
## ❓ 2. Problem

전시 구좌의 운영 목표는 **다운로드 확대**였지만, 기존 앱리스트 선정 기준은 매출 관련 지표를 중심으로 구성되어 있었습니다.

운영 목표와 선정 기준 사이의 정합성을 높이기 위해 신규 사용자 활성도를 나타내는 **NAU 비율**을 주요 변수로 활용한 새로운 선정 기준을 검토했습니다.

```text
NAU Ratio = NAU / AU
```
- **NAU**: 분석 기간 내 고유 신규 활성 사용자 수
- **AU**: 분석 기간 내 일별 고유 활성 사용자 수의 합계

NAU Ratio는 신규 활성 사용자 규모를 누적 활성 사용자 규모 대비 비교하기 위한 운영 지표로 활용했습니다.

단순히 NAU가 높은 콘텐츠를 선택할 경우 사용자 규모가 큰 콘텐츠가 유리해질 수 있기 때문에, **콘텐츠별 활성 사용자 규모를 고려한 NAU Ratio**를 주요 선정 지표로 활용했습니다.

### Hypothesis

**H0**

> 운영 기준을 ARPU 기반에서 NAU 기반으로 변경해도 CVR에는 차이가 없다.

**H1**

> 운영 기준을 ARPU 기반에서 NAU 기반으로 변경하면 CVR이 증가한다.

---

## 🧪 3. Experiment Design

단말군별 사용자 규모나 기본 행동 성향의 차이가 운영 기준의 효과로 해석되는 것을 줄이기 위해 **Cross-over 방식의 A/B Test**를 적용했습니다.

### Korea

`2025-07-17 ~ 2025-09-10 / 8 Weeks`

| Period | Device Group A | Device Group B |
|---|---|---|
| First 4 Weeks | NAU | ARPU |
| Last 4 Weeks | ARPU | NAU |

### Brazil

`2025-07-31 ~ 2025-08-27 / 4 Weeks`

| Period | Device Group A | Device Group B |
|---|---|---|
| First 2 Weeks | NAU | ARPU |
| Last 2 Weeks | ARPU | NAU |

실험 전·후반에 NAU와 ARPU 기준을 교차 적용하여 **특정 단말군의 사용자 규모나 기본적인 클릭·다운로드 성향이 결과에 미치는 영향을 완화**했습니다.

또한 실험군과 대조군에서 운영되는 앱리스트의 구성 조건을 가능한 동일하게 유지하여 **운영 기준 외 변수의 영향을 최소화**했습니다.

---

## 🎯 4. Metric Design

### Primary Metric

#### CVR

```text
CVR = Download / Click
```

사용자가 콘텐츠를 클릭한 이후 실제 다운로드까지 이어지는 비율로, 신규 선정 기준이 다운로드 전환에 미치는 영향을 판단하는 핵심 지표로 사용했습니다.

### Guardrail Metric

#### Download

CVR만 개선되고 실제 다운로드 볼륨이 감소하는 상황을 방지하기 위해 **전시 구좌에서 발생한 Download 수를 함께 확인**했습니다.

### Supporting Metrics

추가적으로 아래 지표를 함께 확인했습니다.

```text
CTR = Click / Impression

IPM = Download / Impression × 1,000
```

---

## ⚙️ 5. Data Processing

분석 과정은 크게 다음과 같이 구성했습니다.

```text
Athena SQL
    ↓
실험 대상 로그 추출
    ↓
Impression / Click / Download 집계
    ↓
실험 기간 및 단말군 기준 매핑
    ↓
Cross-over 기준을 반영하여 NAU / ARPU 그룹 분류
    ↓
국가별 성과 지표 계산
    ↓
통계 검정
```

### SQL

SQL을 활용해 NAU 기반 운영 기준 산출에 필요한 콘텐츠별 성과 지표를 추출했습니다.

주요 처리 항목:

- 국가 × 콘텐츠 단위 데이터 구성
- NAU / AU 집계
- NAU Ratio 산출
- Download 집계
- Revenue / PU / ARPPU 산출

공개 코드에서는 실제 업무 데이터베이스명, 테이블명, 콘텐츠 ID 등 내부 정보를 익명화했습니다.

### Sample Data

분석 로직 재현을 위해 공개용으로 생성한 합성 샘플 데이터를 사용합니다.

> 일별 수치는 실제 회사 데이터를 사용하지 않았으며, 국가별 최종 집계값은 포트폴리오에 공개한 분석 결과와 동일하게 구성했습니다.

### Python

Python에서는 추출 데이터를 기반으로:

- 데이터 전처리 및 병합
- 실험 기간별 그룹 매핑
- Cross-over 이후 NAU / ARPU 기준 재분류
- 국가별 지표 집계
- CVR / CTR / IPM 계산
- 통계 검정
- 결과 시각화

를 수행했습니다.

---

## 📐 6. Statistical Test

핵심 지표인 CVR은 **Download / Click 형태의 비율 지표**이므로 두 집단의 비율 차이를 검정했습니다.

### Proportion Z-Test

각 집단의 성공 수(Download)와 실패 수(Click - Download)를 확인하여 정규근사 조건을 충족하는지 확인한 뒤, **Proportion Z-Test를 주 검정으로 적용**했습니다.

```text
H0 : CVR_NAU = CVR_ARPU
H1 : CVR_NAU > CVR_ARPU
```

유의수준은:

```text
α = 0.05
```

로 설정했습니다.

### Fisher Exact Test

**Proportion Z-Test 결과를 추가로 확인하기 위한 보조 검증으로 Fisher Exact Test를 적용**했습니다.

---

## 📊 7. Results

### Korea

| Metric | ARPU | NAU | Change |
|---|---:|---:|---:|
| Impression | 92,250 | 92,108 | - |
| Click | 1,821 | 2,003 | +10% |
| Download | 135 | 229 | **+70%** |
| CTR | 1.97% | 2.17% | +10% |
| CVR | 7.41% | **11.43%** | **+54%** |
| IPM | 1.463 | 2.486 | - |

CVR:

```text
7.41% → 11.43%
+4.02%p / +54%
```

통계 검정 결과:

```text
Proportion Z-Test p-value = 0.000012
Fisher Exact Test p-value = 0.000013
```

---

### Brazil

| Metric | ARPU | NAU | Change |
|---|---:|---:|---:|
| Impression | 507,287 | 518,231 | - |
| Click | 5,302 | 7,253 | +37% |
| Download | 825 | 1,956 | **+137%** |
| CTR | 1.05% | 1.40% | +34% |
| CVR | 15.56% | **26.97%** | **+73%** |
| IPM | 1.626 | 3.774 | - |

CVR:

```text
15.56% → 26.97%
+11.41%p / +73%
```

주 검정인 Proportion Z-Test에서 `p < 0.05`로 나타나 귀무가설을 기각했으며, Fisher Exact Test에서도 동일한 결과를 확인했습니다.

---

## 💡 8. Interpretation

두 국가 모두에서 신규 NAU 기반 운영 기준의 CVR이 기존 ARPU 기반 기준보다 높게 나타났습니다.

실제 전시 다운로드 역시 두 국가 모두 증가했습니다.

```text
Korea
CVR       +54%
Download  +70%

Brazil
CVR       +73%
Download +137%
```

신규 선정 기준이 다운로드 전환 효율과 실제 다운로드 규모 측면에서 기존 기준보다 높은 성과를 보였습니다.

서비스 전반의 변화가 실험 결과에 영향을 미쳤을 가능성을 검토하기 위해, 동일 실험 기간의 다른 주요 고정 구좌에서도 ARPU와 NAU 적용군의 주평균 전시 다운로드를 비교했습니다.

다른 고정 구좌의 차이는 -3~+4% 수준이었던 반면, 실험 구좌에서는 기존 기준 대비 한국 70%, 브라질 137%의 다운로드 증가가 확인되었습니다.

다른 구좌의 비교 결과는 실험 결과를 해석하기 위한 보조 근거로 활용했습니다.

### Limitations

단말군별 교차 적용을 통해 집단 간 사용자 규모 및 행동 성향 차이의 영향을 완화하고자 했습니다.

다만 사용자 단위의 무작위 배정이 아니므로 집단 간 차이가 남아 있을 수 있습니다. 또한 Click 및 Download 건수를 기준으로 비율 검정을 수행했으며, 동일 단말의 반복 행동과 모델 내 상관관계를 반영하지 못했습니다.

향후 집단 간 사전 균형을 점검하고 군집 및 실험 기간 효과를 고려한 추가 분석을 통해 결과의 강건성을 검토할 수 있습니다.

---

## ✅ 9. Decision

한국과 브라질의 실험 결과를 근거로 NAU Ratio 중심의 신규 선정 기준을 제안했습니다.

고객사 승인 후 **신규 선정 기준이 정식 운영 기준으로 채택되어 전 권역에 확대 적용**되었습니다.

데이터 추출부터 앱리스트 작성까지의 절차를 정리해 정기 운영에 반영했으며, 기준 적용 이후 한국과 브라질의 전시 성과를 모니터링했습니다.

```text
문제 정의
→ 가설 설정
→ 실험 설계
→ 데이터 추출
→ 통계 검정
→ 결과 해석
→ 운영 기준 채택 및 확대 적용
→ 후속 성과 모니터링
```

---

## 📂 10. Repository Information

### SQL

NAU 기반 운영 기준 산출을 위한 콘텐츠별 NAU, AU, Download, Revenue 지표 추출 및 가공

### Python

데이터 전처리, 성과 지표 계산, 시각화 및 통계 검정

### Sample Data

분석 로직 재현을 위해 공개용으로 생성한 합성 샘플 데이터를 사용합니다.

> 일별 수치는 회사 데이터를 사용하지 않았으며, 국가별 최종 집계값은 포트폴리오에 공개한 분석 결과와 동일하게 구성했습니다.

---

## 🛠 Tech Stack

`SQL` `Amazon Athena` `Python` `Pandas` `NumPy` `Statsmodels` `SciPy` `Matplotlib` `Seaborn`

---

[← Back to Data Analysis Portfolio](../)
