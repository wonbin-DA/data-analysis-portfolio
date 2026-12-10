"""Mutation testing: break one SQL condition at a time and confirm verify.py fails.
Run: python tests/mutation_test.py [--write]. SQL files on disk are never modified."""
import sys
from pathlib import Path

import harness
from verify import CheckFailed, run_checks

C, S, R, A, D, P = ('01_weekly_cohort.sql', '02_user_segmentation.sql', '03_range_retention.sql',
                    '04_activation_rate.sql', '06_app_detail_optional.sql', '00_preflight.sql')

# The 22 mutations from the v1.1 review, restated with the v1.2 vocabulary.
CORE = [
    (C, '-84', '-85'),
    (C, '-84', '-83'),
    (C, "6, w.week_start", "7, w.week_start"),
    (C, ", 'category_b'", ''),
    (S, "6, w.week_start", "7, w.week_start"),
    (S, 'BETWEEN w.week_start AND', "BETWEEN date_add('day', -7, w.week_start) AND"),
    (S, 'o.week_start = w.week_start', '1=1'),
    (S, '<= 300000', '< 300000'),
    (S, '<= 300000', '<= 300999'),
    (S, '<= 300000', '<= 300000 OR e.session_time_ms IS NULL'),
    (R, ", 'category_b'", ''),
    (R, '7, c.first_date', '8, c.first_date'),
    (R, "AND event_type = 'impression'", ''),
    (R, "WHERE user_id IS NOT NULL AND event_type = 'impression'", 'WHERE user_id IS NOT NULL'),
    (A, "AND d.event_type = 'download'", ''),
    (A, "'RETRY_USER', 'RETRY_SYSTEM'", "'RETRY_USER'"),
    (A, 'd.event_date = c.first_date', 'd.event_date >= c.first_date'),
    (D, "AND d.event_type = 'download' ", ''),
    (D, "AND LOWER(d.channel) <> 'excluded_surface'", ''),
    (D, "AND d.download_status NOT IN ('RETRY_USER', 'RETRY_SYSTEM')", ''),
    (D, 'd.event_date = c.first_date', 'd.event_date >= c.first_date'),
    (D, 'c.segment, d.app_id, d.content_id,\n', 'c.segment, d.app_id, NULL AS content_id,\n'),
]
# Additional mutations for logic introduced in v1.2.
EXTRA = [
    (A, 'LOWER(d.channel)', 'd.channel'),
    (D, 'LOWER(d.channel)', 'd.channel'),
    (P, 't.n = 0', 't.n < 0'),
    (P, 'WHERE week_start IS NULL', 'WHERE 1=0'),
    (P, "week_start) <> 7", "week_start) > 7"),
    (P, "week_start) <> 7", "week_start) < 0"),
    (P, 'AND NOT EXISTS', 'AND 1=0 AND NOT EXISTS'),
    (P, "-84, a.week_start", "-83, a.week_start"),
    (P, "27, a.week_start", "26, a.week_start"),
]


def run(mutations, base):
    lines, survived, errors = [], 0, 0
    for i, (name, old, new) in enumerate(mutations, 1):
        if old not in base[name]:
            raise SystemExit(f'mutation pattern not found: {name} {old!r}')
        sql = dict(base)
        sql[name] = base[name].replace(old, new, 1)
        try:
            run_checks(sql)
            status = 'SURVIVED'
            survived += 1
        except CheckFailed as exc:
            status = f'KILLED by "{exc}"'
        except harness.PreflightError as exc:
            status = f'KILLED by preflight {exc}'
        except Exception as exc:  # broken SQL is not counted as detection
            status = f'ERROR {type(exc).__name__}: {exc}'
            errors += 1
        lines.append(f'{i:02d} {name}: {old.strip()!r} -> {new.strip()!r}\n     {status}')
    return lines, survived, errors


def main():
    base = harness.load_sql()
    run_checks(base)  # unmutated SQL must pass
    out, bad = ['Baseline: PASS'], 0
    for title, group in (('Core mutations (from review)', CORE), ('Additional mutations (v1.2)', EXTRA)):
        lines, survived, errors = run(group, base)
        killed = len(group) - survived - errors
        out += ['', f'{title}: {len(group)} total, {killed} killed, {survived} survived, {errors} errors'] + lines
        bad += survived + errors
    out += ['', 'Core mutations 13 and 14 have the same effect (event_type filter removed).']
    report = '\n'.join(out) + '\n'
    print(report)
    if '--write' in sys.argv:
        (Path(__file__).resolve().parents[1] / 'outputs' / 'mutation_report.txt').write_bytes(report.encode('utf-8'))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
