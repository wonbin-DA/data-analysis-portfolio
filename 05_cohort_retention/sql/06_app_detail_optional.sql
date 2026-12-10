
-- ============================================================
-- 06. 앱 및 콘텐츠별 다운로드 상세 집계
-- 목적: D0에 다운로드한 앱과 콘텐츠별 고유 사용자 수 확인
-- 집계 단위: week_start × segment × app_id × content_id
-- 입력 View: segmented_cohort
-- 분석 목적에 따라 선택적으로 실행하는 보조 집계
-- ============================================================

SELECT
    c.week_start,
    c.segment,
    d.app_id,
    d.content_id,

    -- 동일 앱 및 콘텐츠 조합 내 다운로드 사용자 중복 제거
    COUNT(
        DISTINCT c.user_id
    ) AS download_users

FROM segmented_cohort c

-- 실제 다운로드가 발생한 사용자만 상세 집계에 포함
JOIN events d
    ON d.user_id = c.user_id

   -- 사용자별 최초 방문일(D0)의 다운로드만 집계
   AND d.event_date = c.first_date

   -- 04번 Activation과 동일한 다운로드 인정 조건 적용
   AND d.event_type = 'download'

   -- 분석 제외 대상 채널 제거
   AND LOWER(d.channel) <> 'excluded_surface'

   -- 다운로드 재개에 해당하는 상태 제외
   AND d.download_status NOT IN (
       'RETRY_USER',
       'RETRY_SYSTEM'
   )

-- 주차, 참여 여부, 앱 및 콘텐츠 단위로 상세 집계
GROUP BY
    c.week_start,
    c.segment,
    d.app_id,
    d.content_id

ORDER BY
    c.week_start,
    c.segment,
    d.app_id,
    d.content_id;

-- 동일 사용자가 여러 앱 또는 콘텐츠 조합에 포함될 수 있음
-- 상세 집계의 download_users를 단순 합산하여
-- 전체 Activation 사용자 수로 사용하지 않음
-- 전체 Activation Rate는 05번 SQL의 결과를 사용
