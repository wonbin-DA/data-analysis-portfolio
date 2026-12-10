
-- ============================================================
-- 01. 주차별 코호트 선정
-- 목적: 직전 12주간 방문 이력이 없는 사용자 선정 및 D0 정의
-- 집계 단위: week_start × user_id
-- 생성 대상 View: weekly_cohort
-- ============================================================

WITH visits AS (
    -- 1. 방문 조건을 충족하는 이벤트 추출
    -- 동일 사용자의 동일 일자 방문은 한 번으로 처리
    SELECT DISTINCT
        user_id,
        event_date
    FROM events
    WHERE user_id IS NOT NULL
      AND event_type = 'impression'
      AND LOWER(channel) IN (
          'home',
          'category_a',
          'category_b'
      )
),

per_user AS (
    -- 2. 주차별 사용자 방문 이력 및 최초 방문일 확인
    SELECT
        w.week_start,
        v.user_id,

        -- 직전 84일 동안 방문 이력이 존재하면 1
        MAX(
            CASE
                WHEN v.event_date < w.week_start
                THEN 1
                ELSE 0
            END
        ) AS had_prior_visit,

        -- 해당 주차 내 최초 방문일을 D0 후보로 산출
        MIN(
            CASE
                WHEN v.event_date >= w.week_start
                THEN v.event_date
            END
        ) AS first_date

    FROM analysis_weeks w

    -- 주차 시작일 직전 84일부터 해당 주차 종료일까지 조회
    -- Lookback 기간은 사용자별 D0가 아닌 주차 시작일 기준
    JOIN visits v
        ON v.event_date BETWEEN
            date_add('day', -84, w.week_start)
            AND date_add('day', 6, w.week_start)

    GROUP BY
        w.week_start,
        v.user_id
)

-- 3. 과거 방문 이력이 없고 해당 주차에 방문한 사용자 선정
SELECT
    week_start,
    user_id,
    first_date
FROM per_user
WHERE had_prior_visit = 0
  AND first_date IS NOT NULL;

-- first_date는 해당 주차 내 사용자별 최초 관측 방문일(D0)
-- 생애 최초 방문자뿐 아니라 장기 미방문 후 복귀한 사용자도 포함
