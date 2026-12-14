/*
===============================================================================
Low Performance Cutoff - Full Engagement Extraction
===============================================================================

Purpose
- Main / Auxiliary 사용자 행동 로그 통합
- 사용자 × 일자 × 에디토리얼 단위 행동 집계
- 주차 × 에디토리얼 단위 Full Engagement 산출

Public Repository Notice
- 공개용 가상 테이블 및 컬럼명 사용
- 내부 이벤트 매핑 및 예외 처리 로직은 공개 범위에서 제외
- 정규화된 행동 로그를 입력으로 가정
- 실제 프로젝트의 Full Engagement 집계 기준 유지

SQL Dialect: Amazon Athena (Presto / Trino)
===============================================================================
*/

WITH params AS (
    SELECT
        DATE '2026-01-01' AS start_dt,
        DATE '2026-05-20' AS end_dt,
        ARRAY['000'] AS country_codes
)

-- Main Content Log
, main_events AS (
    SELECT
        CAST(event_date AS DATE) AS event_date,
        country_code,
        user_id,
        content_id,
        depth,
        event_type
    FROM "sample_catalog"."sample_schema"."content_event_log"
)

-- Auxiliary Content Log
, auxiliary_events AS (
    SELECT
        CAST(event_date AS DATE) AS event_date,
        country_code,
        user_id,
        content_id,
        depth,
        event_type
    FROM "sample_catalog"."sample_schema"."auxiliary_event_log"
)

-- 사용자 행동 로그 통합
, combined_events AS (
    SELECT * FROM main_events

    UNION ALL

    SELECT * FROM auxiliary_events
)

-- 분석 대상 및 유효 행동 필터링
, filtered_events AS (
    SELECT
        SUBSTRING(
            CAST(
                YEAR_OF_WEEK(
                    DATE_ADD('day', -3, event_date)
                ) AS VARCHAR
            ),
            3,
            2
        )
        || 'Y W' ||
        LPAD(
            CAST(
                WEEK(DATE_ADD('day', -3, event_date))
                AS VARCHAR
            ),
            2,
            '0'
        ) AS year_week,

        event_date,
        user_id,
        content_id,
        depth,
        event_type

    FROM combined_events AS e
    CROSS JOIN params AS p

    WHERE event_date BETWEEN p.start_dt AND p.end_dt
      AND CONTAINS(p.country_codes, e.country_code)
      AND user_id IS NOT NULL
      AND content_id IS NOT NULL
      AND depth IN ('depth_1', 'depth_2')
      AND event_type IN ('impression', 'click', 'download')
)

-- 사용자 × 일자 × 에디토리얼 단위 행동 집계
, aggregated AS (
    SELECT
        year_week,
        event_date,
        user_id,
        content_id,

        ARRAY_AGG(DISTINCT event_type)
            FILTER (WHERE depth = 'depth_1') AS first_events,

        ARRAY_AGG(DISTINCT event_type)
            FILTER (WHERE depth = 'depth_2') AS second_events

    FROM filtered_events

    GROUP BY 1, 2, 3, 4
)

-- Full Engagement 조건 적용
, labeled AS (
    SELECT
        year_week,
        event_date,
        content_id,
        user_id,

        CASE
            WHEN COALESCE(
                CONTAINS(first_events, 'click'), FALSE
            )
            OR COALESCE(
                CONTAINS(first_events, 'download'), FALSE
            )
            OR COALESCE(
                CONTAINS(second_events, 'click'), FALSE
            )
            OR COALESCE(
                CONTAINS(second_events, 'download'), FALSE
            )
            THEN user_id
        END AS full_engagement_user

    FROM aggregated
)

-- 주차 × 에디토리얼 단위 고유 참여 사용자 수
SELECT
    year_week,
    content_id,
    COUNT(DISTINCT full_engagement_user) AS full_engagement

FROM labeled

WHERE full_engagement_user IS NOT NULL

GROUP BY 1, 2

ORDER BY 1, 2;
