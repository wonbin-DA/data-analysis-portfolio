
-- ============================================================
-- 04. 사용자별 Activation 집계
-- 목적: 최초 방문일(D0)의 유효 다운로드 여부 산출
-- 집계 단위: week_start × user_id
-- 입력 View: segmented_cohort
-- 생성 대상 View: activation_flags
-- ============================================================

SELECT
    c.week_start,
    c.user_id,

    -- D0에 유효 다운로드가 한 번 이상 발생하면 1
    -- 여러 앱을 다운로드하더라도 사용자 기준 한 번으로 집계
    MAX(
        CASE
            WHEN d.user_id IS NOT NULL
            THEN 1
            ELSE 0
        END
    ) AS activated

FROM segmented_cohort c

-- 다운로드하지 않은 사용자도 Activation 분모에 유지
LEFT JOIN events d
    ON d.user_id = c.user_id

   -- 사용자별 최초 방문일의 이벤트만 연결
   AND d.event_date = c.first_date

   -- 다운로드 이벤트만 인정
   AND d.event_type = 'download'

   -- 분석 제외 대상 채널 제거
   -- 채널명의 대소문자는 구분하지 않음
   AND LOWER(d.channel) <> 'excluded_surface'

   -- 다운로드 재개에 해당하는 상태 제외
   AND d.download_status NOT IN (
       'RETRY_USER',
       'RETRY_SYSTEM'
   )

GROUP BY
    c.week_start,
    c.user_id;

-- Channel 또는 Download Status가 NULL인 이벤트는 인정하지 않음
-- 현재 집계는 날짜 단위이므로 동일 날짜 내 이벤트 순서는 확인하지 않음
-- Activation은 유효 다운로드 행동을 의미하며 설치 완료를 의미하지 않음
-- 최종 Activation Rate는 05번 SQL에서 산출
