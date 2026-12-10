"""Deterministic tests for the SQL files. Run: python tests/verify.py [--write]"""
import csv
import io
import sys
from datetime import timedelta
from pathlib import Path

import harness
import oracle
from fixtures import FIELDS, HISTORY_START, OBSERVED_END, ROWS, START, WEEKS

ROOT = Path(__file__).resolve().parents[1]


class CheckFailed(Exception):
    pass


def run_checks(sql):
    CHECKS = []

    def check(name, condition):
        if not condition:
            raise CheckFailed(name)
        CHECKS.append(name)

    w1, w2, w3, w4 = [w.isoformat() for w in WEEKS]

    # Preflight guard (SQL), including blocked execution on bad input.
    def issues(**kw):
        return sorted({r['issue'] for r in harness.preflight(harness.connect(**kw), sql)})
    weeks = [w1, w2, w3, w4]
    check('preflight passes valid input', issues() == [])
    check('preflight: no analysis week', issues(weeks=[]) == ['no_analysis_week'])
    check('preflight: null week', 'null_week_start' in issues(weeks=weeks + [None], maps=harness.default_maps(weeks)))
    check('preflight: duplicate week', issues(weeks=[w1] + weeks, maps=harness.default_maps(weeks)) == ['duplicate_or_gap_week'])
    check('preflight: gap between weeks', issues(weeks=[w1, w3, w4], maps=harness.default_maps(weeks)) == ['duplicate_or_gap_week'])
    check('preflight: missing content mapping', issues(maps=harness.default_maps(weeks)[:-1]) == ['missing_content_mapping'])
    null_mapping = harness.default_maps(weeks)[:-1] + [(w4, None)]
    check('preflight: null-only content mapping',
          issues(maps=null_mapping) == ['missing_content_mapping'])
    first, last = (START - timedelta(days=84)).isoformat(), OBSERVED_END.isoformat()
    check('preflight: exact date range accepted', issues(rows=[r for r in ROWS if first <= r[1] <= last]) == [])
    check('preflight: insufficient history', issues(rows=[r for r in ROWS if r[1] > first]) == ['insufficient_history'])
    check('preflight: insufficient follow-up', issues(rows=[r for r in ROWS if r[1] < last]) == ['insufficient_followup'])
    def probe(day):  # one event exactly on the given date
        return ('probe', day, 'impression', 'home', None, None, None, None, None)
    day_after_first = (START - timedelta(days=83)).isoformat()
    day_before_last = (OBSERVED_END - timedelta(days=1)).isoformat()
    check('preflight: history one day short', issues(rows=[r for r in ROWS if r[1] > first] + [probe(day_after_first)]) == ['insufficient_history'])
    check('preflight: follow-up one day short', issues(rows=[r for r in ROWS if r[1] < last] + [probe(day_before_last)]) == ['insufficient_followup'])
    check('preflight: empty events', issues(rows=[]) == ['insufficient_followup', 'insufficient_history'])
    try:
        harness.run_pipeline(harness.connect(rows=[]), sql)
        blocked = False
    except harness.PreflightError:
        blocked = True
    check('pipeline blocked when preflight fails', blocked)

    con = harness.connect()
    summary, app_detail = harness.run_pipeline(con, sql)
    cohort = {(r['week_start'], r['user_id']): r['first_date'] for r in con.execute('SELECT * FROM weekly_cohort')}
    segments = {(r['week_start'], r['user_id']): r['segment'] for r in con.execute('SELECT * FROM segmented_cohort')}
    ranges = {(r['week_start'], r['user_id']): (r['range1'], r['range2'], r['range3']) for r in con.execute('SELECT * FROM range_retention')}
    activation = {(r['week_start'], r['user_id']): r['activated'] for r in con.execute('SELECT * FROM activation_flags')}
    # Fixed expectations for edge cases, independent of SQL output.
    check('84-day boundary excluded', (w1,'history_boundary') not in cohort)
    check('day -85 outside fixed lookback', (w1,'outside_history') in cohort)
    for boundary in (1,7,8,14,15,21,22):
        check('individual range boundary D'+str(boundary), ranges[(w1,f'boundary_{boundary}')]==tuple(int(lo<=boundary<=hi) for lo,hi in [(1,7),(8,14),(15,21)]))
    check('missing user ID excluded', all(k[1] is not None for k in cohort))
    check('non-visit channel excluded', (w1,'not_visit') not in cohort)
    check('participation without eligible visit excluded', (w1,'no_visit_participant') not in cohort)
    check('valid new user retained', cohort[(w1,'no_history')]==w1)
    check('weekly cohorts disjoint within four weeks', len({k[1] for k in cohort})==len(cohort))
    check('repeat in next week excluded', (w2,'wrong_week') not in cohort)
    check('late weekly participation qualifies',segments[(w1,'no_history')]=='participated')
    check('next-week participation does not change segment',segments[(w1,'wrong_week')]=='not_participated')
    for u in ('zero_scroll','null_scroll','too_long','null_time','wrong_event','wrong_content'):
        check('participation negative: '+u,segments[(w1,u)]=='not_participated')
    check('exact 300 seconds included',segments[(w1,'exact_time')]=='participated')
    check('range boundaries and duplicate visits',ranges[(w1,'no_history')]==(1,1,1))
    check('D0 and D22 excluded',ranges[(w1,'only_d22')]==(0,0,0))
    check('no return retained with zero flags',ranges[(w1,'never_returns')]==(0,0,0))
    check('other valid tab counts as visit',ranges[(w1,'other_tab')]==(1,0,0))
    check('user-specific D0 offset',cohort[(w1,'late_d0')]==(START+timedelta(days=6)).isoformat() and ranges[(w1,'late_d0')]==(1,1,1))
    check('last study day D21 included',ranges[(w4,'w4_user')]==(0,0,1))
    check('multiple downloads count once',activation[(w1,'no_history')]==1)
    for u in ('next_day_download','resume','null_status','excluded_download_channel','null_channel_download','never_returns'):
        check('activation negative: '+u,activation[(w1,u)]==0)
    check('supplemental app detail deduplicates app',[(r['app_id'],r['download_users']) for r in app_detail if r['week_start']==w1 and r['segment']=='participated']==[('app_a',1),('app_b',1)])
    for view in ('weekly_cohort','segmented_cohort','range_retention','activation_flags'):
        n=con.execute(f'SELECT COUNT(*) FROM {view}').fetchone()[0]
        d=con.execute(f'SELECT COUNT(*) FROM (SELECT DISTINCT week_start,user_id FROM {view})').fetchone()[0]
        check('unique and complete keys: '+view,n==d==len(cohort))
    check('all user-level key sets match',set(cohort)==set(segments)==set(ranges)==set(activation))

    # Added in v1.2
    check('third visit channel user in cohort', (w1, 'third_channel_return') in cohort)
    check('third visit channel counts', ranges[(w1, 'third_channel_return')] == (1, 0, 0))
    for u in ('exit_next_week', 'exit_prior_week', 'other_week_content', 'split_condition'):
        check('participation negative: ' + u, segments[(w1, u)] == 'not_participated')
    check('click is not a return visit', ranges[(w1, 'click_return')] == (0, 0, 0))
    check('click with status is not a download', activation[(w1, 'click_with_status')] == 0)
    check('excluded channel is case-insensitive', activation[(w1, 'mixed_case_excluded')] == 0)
    check('empty strings and null app still qualify (documented)', activation[(w1, 'empty_values')] == 1)
    check('download before first visit is not D0 activation',
          cohort[(w1, 'download_before_visit')] == (START + timedelta(days=3)).isoformat()
          and activation[(w1, 'download_before_visit')] == 0)
    check('non-visit-channel history does not disqualify (documented)', (w1, 'other_surface_before') in cohort)
    check('participation visit also counts as Range1 (documented bias)',
          ranges[(w1, 'return_to_participate')][0] == 1 and segments[(w1, 'return_to_participate')] == 'participated')

    expected_user, expected, expected_detail = oracle.compute(ROWS, WEEKS)
    check('all user-level rows equal Python oracle',
          {k: (d, segments[k], ranges[k], activation[k]) for k, d in cohort.items()} == expected_user)
    check('eight week-segment output rows', len(summary) == 8)
    for row in summary:
        counts = [row[k] for k in ('day0', 'range1_users', 'range2_users', 'range3_users', 'activated_users')]
        label = row['week_start'] + ' ' + row['segment']
        check('summary equals oracle: ' + label, counts == expected.get((row['week_start'], row['segment']), [0] * 5))
        for count, rate in zip(counts[1:], ('range1_pct', 'range2_pct', 'range3_pct', 'activation_pct')):
            if counts[0] == 0:
                check(f'NULL rate for empty group: {label} {rate}', row[rate] is None)
            else:
                check(f'rate: {label} {rate}', row[rate] is not None and abs(row[rate] - 100 * count / counts[0]) < 1e-9)
    check('at least one empty group exists', any(r['day0'] == 0 for r in summary))
    check('app detail equals oracle for all weeks and segments',
          {(r['week_start'], r['segment'], r['app_id'], r['content_id']): r['download_users'] for r in app_detail}
          == expected_detail)
    return CHECKS, summary, app_detail, cohort


def to_csv(header, rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow(header)
    writer.writerows(rows)
    return buf.getvalue()


def main():
    checks, summary, detail, cohort = run_checks(harness.load_sql())
    report = (f'PASS: {len(checks)} checks\n'
              f'Fixture: {len(ROWS)} event rows; {len(cohort)} eligible user-week rows; {len(summary)} summary rows\n'
              f'Python {sys.version.split()[0]}, SQLite {harness.sqlite3.sqlite_version}\n'
              'Execution: SQLite with Python date_add/date_diff adapters. Athena and Trino not executed.\n'
              'Test data only; not business results.\n\n' + ''.join(f'PASS {c}\n' for c in checks))
    print(report)
    if '--write' in sys.argv:
        files = {
            ROOT / 'tests' / 'fixture_events.csv': to_csv(FIELDS, ROWS),
            ROOT / 'outputs' / 'test_summary.csv': to_csv(list(summary[0]), [list(r.values()) for r in summary]),
            ROOT / 'outputs' / 'test_app_detail.csv': to_csv(list(detail[0]), [list(r.values()) for r in detail]),
            ROOT / 'outputs' / 'test_report.txt': report,
        }
        for path, text in files.items():
            path.write_bytes(text.encode('utf-8'))


if __name__ == '__main__':
    main()
