-- Supplemental descriptive output, separate from the overall activation numerator.
SELECT c.week_start, c.segment, d.app_id, d.content_id,
       COUNT(DISTINCT c.user_id) AS download_users
FROM segmented_cohort c
JOIN events d ON d.user_id = c.user_id AND d.event_date = c.first_date
             AND d.event_type = 'download' AND LOWER(d.channel) <> 'excluded_surface'
             AND d.download_status NOT IN ('RETRY_USER', 'RETRY_SYSTEM')
GROUP BY c.week_start, c.segment, d.app_id, d.content_id
ORDER BY c.week_start, c.segment, d.app_id, d.content_id;
