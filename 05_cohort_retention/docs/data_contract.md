
# Data Contract & Execution Guide

This document defines the fictional input schema, metric calculation rules, SQL execution sequence, and validation procedures for the onboarding cohort analysis.

The SQL and test fixtures were newly implemented for public demonstration. They are not the original production queries or actual service data.

---

## 1. Input Tables

### Fictional Schema

| Table | Column | Athena Type | Contract |
|---|---|---|---|
| analysis_weeks | week_start | DATE | Unique and consecutive 7-day cohort starts |
| onboarding_contents | week_start | DATE | Mapped cohort/display week |
| onboarding_contents | content_id | VARCHAR | Non-null fictional content ID; composite logical key with week_start |
| events | user_id | VARCHAR | Fictional stable user key; NULL excluded |
| events | event_date | DATE | Service-local calendar day; non-null |
| events | event_type | VARCHAR | impression, click, content_exit, download |
| events | channel | VARCHAR | Nullable event channel |
| events | content_id | VARCHAR | Nullable fictional content ID |
| events | scroll_depth | DOUBLE | NULL treated as zero for participation |
| events | session_time_ms | BIGINT | Nullable measured duration in milliseconds |
| events | app_id | VARCHAR | Nullable fictional app ID |
| events | download_status | VARCHAR | Nullable download status |

All event data are assumed to be scoped to the same fictional market and valid analysis population before processing.

Week and content mappings must be complete and validated upstream.

Primary keys in this document describe logical data contracts. Their enforcement depends on the execution environment.

---

## 2. Visit Definition

A visit is defined as at least one `impression` event in one of the following fictional channels:

- `home`
- `category_a`
- `category_b`

Channel comparison is case-insensitive. Event type comparison is case-sensitive.

Other channels and event types are not counted as visits.

The same visit definition is applied to:

- Historical visit checks
- Weekly cohort selection
- D0 identification
- Subsequent revisit measurement

Multiple qualifying events from the same user on the same date are deduplicated at the user-date level.

---

## 3. Weekly Cohort Definition

For an analysis week starting on date `w`:

| Window | Date Range |
|---|---|
| Lookback | [w - 84, w - 1] |
| Cohort Selection | [w, w + 6] |
| Maximum Follow-up | Through w + 27 |

A user qualifies for the cohort when:

1. No qualifying visit exists during the 84-day lookback window.
2. At least one qualifying visit exists during the seven-day cohort week.

D0 is the earliest qualifying visit date within the cohort week.

The lookback window is fixed relative to the week start rather than the individual user's D0.

The cohort grain is:

```text
(week_start, user_id)
```

All cohort users must have complete follow-up through their individual D21.

Since the latest possible D0 is `w + 6`, input coverage must extend through at least `w + 27`.

Under a consistent visit definition and complete historical coverage, the same user cannot qualify for multiple cohorts within four consecutive analysis weeks.

Requalification after another sufficiently long period of inactivity is possible in a longer analysis.

This definition does not distinguish lifetime first-time users from returning users who have not visited during the lookback window.

---

## 4. Participation Rule

Participation is determined using events occurring within the entire cohort/display week.

A user is classified as `participated` when at least one event satisfies all of the following conditions:

| Condition | Rule |
|---|---|
| Content | Mapped onboarding content for the same week |
| Event Type | content_exit |
| Scroll Depth | COALESCE(scroll_depth, 0) <> 0 |
| Session Time | session_time_ms <= 300000 |
| Observation Window | [w, w + 6] |

The scroll depth and session time conditions must be satisfied by the same event.

The 300-second threshold is implemented as an exact millisecond comparison to avoid truncation caused by integer division.

Users who do not satisfy the participation rule are classified as `not_participated`.

Both segments are restricted to users already included in the weekly cohort.

Participation is not restricted to D0, and a user belongs to only one segment within each cohort week.

Invalid negative duration and scroll values are outside the scope of the fictional input contract. A production pipeline must define a separate data quality policy for these values.

---

## 5. Range Retention

Range Retention is calculated relative to the individual user's D0.

| Metric | Inclusive Range |
|---|---|
| range1 | D1–D7 |
| range2 | D8–D14 |
| range3 | D15–D21 |

Each range is represented by a binary user-level flag.

- `1`: At least one qualifying revisit exists within the range.
- `0`: No qualifying revisit exists within the range.

Repeated visits within the same range do not increase the user-level flag.

A user may qualify for multiple ranges.

```text
Range Retention (%) =
Unique users revisiting within the range
/ Eligible cohort users
× 100
```

The denominator is the total eligible cohort user count for the corresponding week and segment.

Users without revisits remain in the denominator.

These metrics are independent observation ranges rather than cumulative or rolling retention measures.

---

## 6. Activation Rule

Activation is defined as at least one qualifying download on the individual user's D0.

A download qualifies when:

```sql
event_type = 'download'
AND LOWER(channel) <> 'excluded_surface'
AND download_status NOT IN ('RETRY_USER', 'RETRY_SYSTEM')
```

The download date must equal the user's D0.

| Input Condition | Included in Activation |
|---|---|
| Valid download on D0 | Yes |
| Multiple valid downloads on D0 | Yes, counted once per user |
| Download before or after D0 | No |
| Excluded channel | No |
| Retry status | No |
| NULL channel | No |
| NULL download_status | No |
| Empty string channel or status | Yes, under the example convention |
| NULL app_id | Yes, if all other conditions are satisfied |

Channel comparison is case-insensitive. Download status comparison is case-sensitive.

Empty strings and NULL app IDs are retained to demonstrate the defined SQL behavior. A production data contract may require additional validation rules.

```text
Activation Rate (%) =
Unique users with a qualifying D0 download
/ Eligible cohort users
× 100
```

The denominator is defined at the same week-segment grain as Range Retention.

The optional app-detail query counts distinct users for each app and content combination.

App-level counts must not be summed to calculate the overall activation numerator because a user may download multiple apps.

No claim of completed installation is made.

---

## 7. SQL Execution Sequence

### Step 00: Input Validation

Run `00_preflight.sql` before creating the analytical views.

Continue only when the query returns zero rows.

The query checks:

- Missing analysis weeks
- NULL week starts
- Duplicate or non-consecutive weeks
- Missing or NULL-only content mappings
- Insufficient historical date coverage
- Insufficient follow-up date coverage

Date coverage is checked using the minimum and maximum event dates.

This does not prove that every intervening date, channel, or event type was collected completely.

Content mapping accuracy and logging completeness must be checked upstream.

### Steps 01–04: Analytical Views

Create the following views in order:

| SQL File | View Name |
|---|---|
| 01_weekly_cohort.sql | weekly_cohort |
| 02_user_segmentation.sql | segmented_cohort |
| 03_range_retention.sql | range_retention |
| 04_activation_rate.sql | activation_flags |

In the local SQLite test runner, SQL files 01–04 are wrapped in temporary views.

For Athena, after defining the input tables, create the corresponding views using:

```sql
CREATE OR REPLACE VIEW view_name AS
-- Associated SELECT or CTE statement
```

Environment-specific syntax, data types, permissions, and execution behavior must be verified before using the queries in Athena.

### Steps 05–06: Output Queries

Execute:

- `05_cohort_summary.sql`
- `06_app_detail_optional.sql` (optional)

The summary query returns one row per analysis week and segment.

Groups with no eligible users remain in the output with zero counts and NULL rates.

---

## 8. Test Fixtures and CSV Encoding

The authoritative test input is defined in `tests/fixtures.py`.

The fixture contains deterministic boundary cases rather than a representative synthetic user population.

The fictional analysis weeks start on:

- 2024-04-01
- 2024-04-08
- 2024-04-15
- 2024-04-22

The default content mappings are `demo_w1` through `demo_w4`.

### Input CSV Encoding

`tests/fixture_events.csv` is an exported representation of the Python fixtures.

To preserve the distinction between SQL NULL and empty strings, the input CSV uses the following encoding:

| Python Value | CSV Representation | SQL Meaning |
|---|---|---|
| None | `\N` | NULL |
| Empty string | Empty field | Empty string |
| Numeric value | Numeric text | Numeric value |
| String value | Original text | String value |

The token `\N` is reserved for NULL values.

When importing the fixture CSV:

1. Decode only `\N` as NULL.
2. Preserve empty strings.
3. Convert `scroll_depth` and `session_time_ms` to their declared numeric types.
4. Preserve the ISO date format or convert it to DATE, depending on the SQL engine.

The CSV round-trip validation checks that the exported data can be decoded back into the original Python fixtures.

The decoded data are also used to reproduce the summary and app-detail outputs.

### Output CSV Encoding

The output CSV files retain the standard CSV export format.

Blank rate fields in `test_summary.csv` represent NULL rates for empty cohorts.

Blank identifier fields in the current `test_app_detail.csv` represent NULL identifiers in the demonstration data.

Output CSV files are intended for inspection rather than as authoritative raw event inputs.

---

## 9. Local Validation

From the project directory, run:

```bash
python tests/verify.py
```

The basic validation uses Python's standard library and an in-memory SQLite database.

The SQLite harness implements day-level adapters for the Trino-style `date_add` and `date_diff` functions.

The validation covers:

- Input checks and date boundaries
- Cohort eligibility and user-key uniqueness
- Participation classification
- Range Retention flags
- Activation flags
- Empty segments and NULL handling
- Comparison with a separate Python implementation
- Fixture CSV round-trip validation

The Python implementation is a separate calculation using sets and date arithmetic. It is not an independent third-party audit.

The current Python oracle is scoped to the default fictional content mappings.

### Mutation Testing

```bash
python tests/mutation_test.py
```

The mutation runner deliberately modifies selected SQL conditions in memory and verifies that the existing checks detect the altered behavior.

The SQL files on disk are not changed.

Mutation testing does not prove the absence of all possible defects.

### DuckDB Cross-Engine Check

```bash
python -m pip install -r requirements-dev.txt

python tests/duckdb_check.py
```

SQL statements are transpiled from the Trino dialect to DuckDB using SQLGlot.

This check is not a substitute for direct Athena or Trino execution.

### Regenerating Test Outputs

```bash
python tests/verify.py --write
```

The write option regenerates:

- `tests/fixture_events.csv`
- `outputs/test_summary.csv`
- `outputs/test_app_detail.csv`
- `outputs/test_report.txt`

Without the write option, the existing tracked CSV files are not overwritten.

Optional mutation and DuckDB reports can also be generated using their respective `--write` options.

---

## 10. Interpretation and Limitations

### Cohort Measurement

The 84-day lookback identifies users without qualifying visits in the defined historical window. It does not identify lifetime first-time users.

Activities outside the qualifying visit channels are excluded from historical and subsequent visit measurements.

### Participation Bias

Participation is determined using the entire cohort week.

A user may revisit the service after D0 and subsequently participate in onboarding.

The same visit may contribute to both participation classification and early Range Retention.

The observed differences between segments must not be interpreted as causal effects of onboarding participation.

### Activation Measurement

Activation is measured at the calendar-date level.

The sequence of visits, onboarding participation, and downloads within the same date cannot be established from this schema.

### Data Completeness

Preflight checks validate the available date range and basic mapping conditions.

They do not guarantee complete event collection across all intervening dates or channels.

### Query Performance

The analytical views may reference the underlying event table multiple times.

Production implementations may require explicit partition filters, intermediate materialized tables, or other optimization strategies.

Athena and Trino execution plans, scan costs, and large-scale performance have not been validated.

### Project Scope

This project demonstrates metric design and SQL implementation using fictional data.

It does not conduct causal inference, hypothesis testing, churn analysis, or onboarding content performance experiments.

The test results are not actual business results.
