
-- ============================================================
-- 05. 주차별 코호트 지표 통합 및 최종 집계
-- 목적: 온보딩 참여 여부별 Range Retention 및 Activation Rate 산출
-- 집계 단위: week_start × segment
-- 입력 View: segmented_cohort, range_retention, activation_flags
-- ============================================================

WITH segments AS (
    -- 1. 전체 분석 세그먼트 정의
    -- 사용자가 없는 세그먼트도 최종 결과에 유지하기 위한 기준
    SELECT 'participated' AS segment

    UNION ALL

    SELECT 'not_participated'
),

user_metrics AS (
    -- 2. 사용자 단위 Retention 및 Activation 지표 통합
    SELECT
        c.week_start,
        c.user_id,
        c.segment,
        r.range1,
        r.range2,
        r.range3,
        a.activated

    FROM segmented_cohort c

    -- 사용자별 Range Retention 플래그 연결
    JOIN range_retention r
        ON r.week_start = c.week_start
       AND r.user_id = c.user_id

    -- 사용자별 Activation 플래그 연결
    JOIN activation_flags a
        ON a.week_start = c.week_start
       AND a.user_id = c.user_id
),

totals AS (
    -- 3. 주차 및 세그먼트 단위로 지표 집계
    SELECT
        w.week_start,
        s.segment,

        -- 전체 코호트 사용자 수
        COUNT(m.user_id) AS day0,

        -- 구간별 재방문 고유 사용자 수
        COALESCE(
            SUM(m.range1), 0
        ) AS range1_users,

        COALESCE(
            SUM(m.range2), 0
        ) AS range2_users,

        COALESCE(
            SUM(m.range3), 0
        ) AS range3_users,

        -- D0 유효 다운로드 고유 사용자 수
        COALESCE(
            SUM(m.activated), 0
        ) AS activated_users

    FROM analysis_weeks w

    -- 모든 분석 주차와 두 세그먼트의 조합 생성
    CROSS JOIN segments s

    -- 사용자가 없는 주차 및 세그먼트도 결과에 유지
    LEFT JOIN user_metrics m
        ON m.week_start = w.week_start
       AND m.segment = s.segment

    GROUP BY
        w.week_start,
        s.segment
)

-- 4. 전체 코호트 사용자 수를 분모로 최종 비율 산출
SELECT
    *,

    -- D1-D7 Range Retention (%)
    100e0 * range1_users
        / NULLIF(day0, 0) AS range1_pct,

    -- D8-D14 Range Retention (%)
    100e0 * range2_users
        / NULLIF(day0, 0) AS range2_pct,

    -- D15-D21 Range Retention (%)
    100e0 * range3_users
        / NULLIF(day0, 0) AS range3_pct,

    -- D0 다운로드 기반 Activation Rate (%)
    100e0 * activated_users
        / NULLIF(day0, 0) AS activation_pct

FROM totals

ORDER BY
    week_start,
    segment;

-- 사용자 단위 플래그를 합산하여 조건별 고유 사용자 수 산출
-- 100e0을 사용하여 부동소수점 연산으로 백분율 계산
-- 코호트 사용자 수가 0인 세그먼트는 비율을 NULL로 반환
