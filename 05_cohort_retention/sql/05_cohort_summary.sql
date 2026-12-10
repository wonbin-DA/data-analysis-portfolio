-- Each component has a unique (week_start, user_id) key.
-- Explicit segment grid retains empty groups; rates are NULL for zero denominators.
WITH segments AS (
    SELECT 'participated' AS segment
    UNION ALL SELECT 'not_participated'
), user_metrics AS (
    SELECT c.week_start, c.user_id, c.segment, r.range1, r.range2, r.range3, a.activated
    FROM segmented_cohort c
    JOIN range_retention r ON r.week_start = c.week_start AND r.user_id = c.user_id
    JOIN activation_flags a ON a.week_start = c.week_start AND a.user_id = c.user_id
), totals AS (
    SELECT w.week_start, s.segment, COUNT(m.user_id) AS day0,
           COALESCE(SUM(m.range1), 0) AS range1_users,
           COALESCE(SUM(m.range2), 0) AS range2_users,
           COALESCE(SUM(m.range3), 0) AS range3_users,
           COALESCE(SUM(m.activated), 0) AS activated_users
    FROM analysis_weeks w CROSS JOIN segments s
    LEFT JOIN user_metrics m ON m.week_start = w.week_start AND m.segment = s.segment
    GROUP BY w.week_start, s.segment
)
SELECT *, 100e0 * range1_users / NULLIF(day0, 0) AS range1_pct,
          100e0 * range2_users / NULLIF(day0, 0) AS range2_pct,
          100e0 * range3_users / NULLIF(day0, 0) AS range3_pct,
          100e0 * activated_users / NULLIF(day0, 0) AS activation_pct
FROM totals
ORDER BY week_start, segment;
