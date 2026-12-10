
-- ============================================================
-- 03. 사용자별 Range Retention 집계
-- 목적: D0 이후 각 관측 구간의 재방문 여부 산출
-- 관측 구간: D1-D7, D8-D14, D15-D21
-- 집계 단위: week_start × user_id
-- 입력 View: segmented_cohort
-- 생성 대상 View: range_retention
-- ============================================================

WITH visits AS (
    -- 1. 코호트 선정과 동일한 방문 정의 적용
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
)

-- 2. 사용자별 D0 기준 구간별 재방문 여부 산출
SELECT
    c.week_start,
    c.user_id,

    -- Range 1: D1-D7 내 재방문 여부
    MAX(
        CASE
            WHEN v.event_date BETWEEN
                date_add('day', 1, c.first_date)
                AND date_add('day', 7, c.first_date)
            THEN 1
            ELSE 0
        END
    ) AS range1,

    -- Range 2: D8-D14 내 재방문 여부
    MAX(
        CASE
            WHEN v.event_date BETWEEN
                date_add('day', 8, c.first_date)
                AND date_add('day', 14, c.first_date)
            THEN 1
            ELSE 0
        END
    ) AS range2,

    -- Range 3: D15-D21 내 재방문 여부
    MAX(
        CASE
            WHEN v.event_date BETWEEN
                date_add('day', 15, c.first_date)
                AND date_add('day', 21, c.first_date)
            THEN 1
            ELSE 0
        END
    ) AS range3

FROM segmented_cohort c

-- 재방문하지 않은 사용자도 최종 Retention 분모에 포함
-- 최초 방문일인 D0를 제외하고 D1-D21의 방문 기록만 연결
LEFT JOIN visits v
    ON v.user_id = c.user_id
   AND v.event_date BETWEEN
       date_add('day', 1, c.first_date)
       AND date_add('day', 21, c.first_date)

GROUP BY
    c.week_start,
    c.user_id;

-- MAX(CASE WHEN ...)을 활용하여 동일 구간 내 반복 방문 중복 제거
-- 동일 사용자는 서로 다른 Range에 각각 포함될 수 있음
-- 실제 Retention 비율은 05번 SQL에서 산출
