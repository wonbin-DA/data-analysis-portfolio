# Data contract & execution order

## Input tables (fictional schema)

| Table | Column | Athena type | Contract |
|---|---|---|---|
| analysis_weeks | week_start | DATE | unique, consecutive 7-day cohort start |
| onboarding_contents | week_start | DATE | mapped cohort/display week |
| onboarding_contents | content_id | VARCHAR | fictional content ID; composite PK with week_start |
| events | user_id | VARCHAR | fictional stable user key; NULL excluded |
| events | event_date | DATE | service-local calendar day, non-null |
| events | event_type | VARCHAR | impression, click, content_exit, download (case-sensitive) |
| events | channel | VARCHAR | nullable; visit channels are home, category_a, category_b |
| events | content_id | VARCHAR | nullable fictional content ID |
| events | scroll_depth | DOUBLE | NULL treated as zero for participation |
| events | session_time_ms | BIGINT | nullable; non-negative measured duration assumed |
| events | app_id | VARCHAR | nullable fictional app ID |
| events | download_status | VARCHAR | nullable; case-sensitive values |

All event data are scoped to the same fictional market and valid population before analysis. Week/content mappings must be complete and validated upstream. The 300-second threshold is an exact millisecond comparison (300000), preventing integer division from rounding down events that exceed the threshold. Raw invalid negative duration/scroll values are not modeled; actual pipelines must define a separate policy. The example preserves the nonzero scroll condition.

## Visit definition and measurement scope

A visit is at least one `impression` in `home`, `category_a` or `category_b` (case-insensitive). Other channels and event types are not visits, neither for the 84-day history nor for D0 and revisits. A download dated before the first qualifying visit is not counted as activation.

## Download rule

A download qualifies when `event_type = 'download'`, `LOWER(channel) <> 'excluded_surface'` and `download_status NOT IN ('RETRY_USER', 'RETRY_SYSTEM')`. NULL channel or NULL status does not qualify. Empty strings and a NULL `app_id` do qualify under this convention; clean them upstream if that is not intended. No claim of installation completion is made.

## SQL execution sequence

Run `00_preflight.sql` first and continue only when it returns zero rows. Each analysis week must have at least one mapped row with a non-NULL content ID. Mapping accuracy and logging completeness require upstream checks. The date check compares only MIN and MAX.

In the test runner, the first four files are wrapped in temporary SQLite views; `05` and `06` return results. For Athena, after defining the input tables, create views in the following order using `CREATE OR REPLACE VIEW <view_name> AS` followed by the associated SELECT/CTE statement. Verify environment-specific syntax and types before execution.

| File | View name |
|---|---|
| 01_weekly_cohort.sql | weekly_cohort |
| 02_user_segmentation.sql | segmented_cohort |
| 03_range_retention.sql | range_retention |
| 04_activation_rate.sql | activation_flags |

Then execute `05_cohort_summary.sql` and optionally `06_app_detail_optional.sql`. The test fixture is defined in `tests/fixtures.py` and exported by `tests/verify.py --write` with fictitious consecutive starts on 2024-04-01, 04-08, 04-15 and 04-22. Input content mappings are `demo_w1` through `demo_w4` respectively. No actual service dates are used in this candidate package.

## Time windows

For a week starting `w`, history is `[w-84, w-1]`, cohort selection is `[w, w+6]`. All users must have complete follow-up through D21, so data must be complete at least through `w+27`. The raw log may extend earlier or later. The history period is fixed relative to week start, not to each user's D0. Revisit dates are relative to D0. The cohort grain is `(week_start, user_id)`. Within four consecutive weeks the same user cannot requalify under a consistent visit definition and complete history. Beyond 12 weeks, requalification after another sufficiently long absence is possible.

## Interpretation and scope

This is a deterministic boundary-case exercise, not a representative synthetic population model. No causal inference, hypothesis testing, churn analysis or content performance test is conducted. Input checks run in `00_preflight.sql`; view-key uniqueness is validated in the local runner. Production quality, permissions, optimization and operational effect remain unverified.
