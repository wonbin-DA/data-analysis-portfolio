-- Classify by qualifying activity ANY day in the same display week, not D0 only.
-- This is a descriptive segment, not a randomized treatment group.
WITH participants AS (
    SELECT DISTINCT w.week_start, e.user_id
    FROM analysis_weeks w
    JOIN onboarding_contents o ON o.week_start = w.week_start
    JOIN events e ON e.content_id = o.content_id
                 AND e.event_date BETWEEN w.week_start AND date_add('day', 6, w.week_start)
    WHERE e.user_id IS NOT NULL
      AND e.event_type = 'content_exit'
      AND COALESCE(e.scroll_depth, 0) <> 0
      AND e.session_time_ms <= 300000
)
SELECT c.week_start, c.user_id, c.first_date,
       CASE WHEN p.user_id IS NULL THEN 'not_participated' ELSE 'participated' END AS segment
FROM weekly_cohort c
LEFT JOIN participants p ON p.week_start = c.week_start AND p.user_id = c.user_id;
