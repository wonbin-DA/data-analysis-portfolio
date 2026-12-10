
-- ============================================================
-- 00. 분석 데이터 사전 점검
-- 목적: 분석 주차, 콘텐츠 매핑 및 관측 기간의 적정성 확인
-- 실행 순서: 01~06번 SQL 실행 전 수행
-- 결과: 점검 항목별 오류 유형 및 해당 주차 반환
-- ============================================================

WITH weeks AS (
    -- 현재 주차와 직전 주차의 시작일 구성
    SELECT
        week_start,
        LAG(week_start) OVER (
            ORDER BY week_start
        ) AS prev_start
    FROM analysis_weeks
    WHERE week_start IS NOT NULL
),

bounds AS (
    -- 원천 이벤트 로그의 전체 관측 날짜 범위 확인
    SELECT
        MIN(event_date) AS min_date,
        MAX(event_date) AS max_date
    FROM events
)

-- 1. 분석 대상 주차가 존재하지 않는 경우
SELECT
    'no_analysis_week' AS issue,
    CAST(NULL AS DATE) AS week_start
FROM (
    SELECT COUNT(*) AS n
    FROM analysis_weeks
) t
WHERE t.n = 0

UNION ALL

-- 2. 주차 시작일이 NULL인 경우
SELECT
    'null_week_start',
    week_start
FROM analysis_weeks
WHERE week_start IS NULL

UNION ALL

-- 3. 주차가 중복되거나 7일 간격으로 연속되지 않는 경우
SELECT
    'duplicate_or_gap_week',
    week_start
FROM weeks
WHERE prev_start IS NOT NULL
  AND date_diff('day', prev_start, week_start) <> 7

UNION ALL

-- 4. 해당 주차의 유효한 온보딩 콘텐츠 매핑이 없는 경우
SELECT
    'missing_content_mapping',
    a.week_start
FROM analysis_weeks a
WHERE a.week_start IS NOT NULL
  AND NOT EXISTS (
      SELECT 1
      FROM onboarding_contents o
      WHERE o.week_start = a.week_start
        AND o.content_id IS NOT NULL
  )

UNION ALL

-- 5. 주차 시작일 직전 84일의 관측 범위가 부족한 경우
SELECT
    'insufficient_history',
    a.week_start
FROM analysis_weeks a
CROSS JOIN bounds b
WHERE a.week_start IS NOT NULL
  AND (
      b.min_date IS NULL
      OR b.min_date > date_add('day', -84, a.week_start)
  )

UNION ALL

-- 6. 모든 코호트 사용자의 D21까지 관측할 수 없는 경우
-- 가장 늦은 D0는 주차 시작일 + 6일이므로
-- 최소 주차 시작일 + 27일까지의 데이터가 필요함
SELECT
    'insufficient_followup',
    a.week_start
FROM analysis_weeks a
CROSS JOIN bounds b
WHERE a.week_start IS NOT NULL
  AND (
      b.max_date IS NULL
      OR b.max_date < date_add('day', 27, a.week_start)
  );

-- 결과가 0행인 경우 다음 분석 단계로 진행
-- 단, 날짜 범위 점검만으로 중간 날짜의 로그 누락이나
-- 채널별 이벤트 수집 완전성까지 보장할 수는 없음
