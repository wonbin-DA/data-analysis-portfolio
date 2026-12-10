
-- ============================================================
-- 02. 온보딩 참여 여부에 따른 사용자 분류
-- 목적: 주차별 코호트를 참여군과 미참여군으로 구분
-- 집계 단위: week_start × user_id
-- 입력 View: weekly_cohort
-- 생성 대상 View: segmented_cohort
-- ============================================================

WITH participants AS (
    -- 1. 해당 주차 내 온보딩 참여 조건을 충족한 사용자 추출
    -- 반복적인 콘텐츠 이용은 사용자와 주차 단위로 중복 제거
    SELECT DISTINCT
        w.week_start,
        e.user_id

    FROM analysis_weeks w

    -- 주차별 온보딩 콘텐츠 매핑
    JOIN onboarding_contents o
        ON o.week_start = w.week_start

    -- 해당 주차에 전시된 온보딩 콘텐츠의 행동 로그 연결
    JOIN events e
        ON e.content_id = o.content_id
       AND e.event_date BETWEEN
           w.week_start
           AND date_add('day', 6, w.week_start)

    WHERE e.user_id IS NOT NULL

      -- 콘텐츠 이용 종료 로그 기준
      AND e.event_type = 'content_exit'

      -- 스크롤 행동이 없는 사용자 제외
      -- NULL Scroll Depth는 0으로 처리
      AND COALESCE(e.scroll_depth, 0) <> 0

      -- 300초 초과 체류시간 제외
      -- 밀리초 단위로 비교하여 정수 나눗셈에 따른 오차 방지
      AND e.session_time_ms <= 300000
)

-- 2. 전체 코호트 사용자를 기준으로 참여 여부 분류
SELECT
    c.week_start,
    c.user_id,
    c.first_date,

    CASE
        WHEN p.user_id IS NULL
        THEN 'not_participated'
        ELSE 'participated'
    END AS segment

FROM weekly_cohort c

-- 참여 기록이 없는 사용자도 코호트에 유지하기 위해 LEFT JOIN
-- 주차와 사용자 식별자를 함께 연결하여 다른 주차의 참여 기록 제외
LEFT JOIN participants p
    ON p.week_start = c.week_start
   AND p.user_id = c.user_id;

-- 참여 조건은 D0에 한정하지 않고 해당 전시 주차 전체에서 판정
-- 참여군과 미참여군은 사용자 행동 기반 세그먼트이며,
-- 무작위 배정된 실험군과 대조군을 의미하지 않음
