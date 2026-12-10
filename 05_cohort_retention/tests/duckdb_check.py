"""Cross-engine check: transpile the SQL (Trino dialect) to DuckDB with DATE columns and
compare with the Python oracle. Needs requirements-dev.txt. Not an Athena/Trino execution.
Run: python tests/duckdb_check.py [--write]"""
import sys
from pathlib import Path

import duckdb
import sqlglot

import harness
import oracle
from fixtures import OBSERVED_END, ROWS, WEEKS


def tr(sql):
    return sqlglot.transpile(sql, read='trino', write='duckdb')[0]


def connect(rows, weeks, maps):
    con = duckdb.connect()
    con.execute('CREATE TABLE analysis_weeks (week_start DATE)')
    con.execute('CREATE TABLE onboarding_contents (week_start DATE, content_id VARCHAR)')
    con.execute('CREATE TABLE events (user_id VARCHAR, event_date DATE, event_type VARCHAR, channel VARCHAR, '
                'content_id VARCHAR, scroll_depth DOUBLE, session_time_ms BIGINT, app_id VARCHAR, download_status VARCHAR)')
    for w in weeks:
        con.execute('INSERT INTO analysis_weeks VALUES (?)', [w])
    for row in maps:
        con.execute('INSERT INTO onboarding_contents VALUES (?, ?)', list(row))
    if rows:
        con.executemany('INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?)', [list(r) for r in rows])
    return con


def main():
    sql = harness.load_sql()
    weeks = [w.isoformat() for w in WEEKS]
    maps = harness.default_maps(weeks)
    passed = []

    def check(name, ok):
        if not ok:
            raise SystemExit('FAIL ' + name)
        passed.append(name)

    def issues(rows=ROWS, w=weeks, m=maps):
        return sorted({r[0] for r in connect(rows, w, m).execute(tr(sql['00_preflight.sql'])).fetchall()})

    check('preflight valid', issues() == [])
    check('preflight no week', issues(w=[]) == ['no_analysis_week'])
    check('preflight null week', 'null_week_start' in issues(w=weeks + [None]))
    check('preflight duplicate', issues(w=[weeks[0]] + weeks) == ['duplicate_or_gap_week'])
    check('preflight gap', issues(w=[weeks[0], weeks[2], weeks[3]]) == ['duplicate_or_gap_week'])
    check('preflight mapping', issues(m=maps[:-1]) == ['missing_content_mapping'])
    check('preflight null-only content mapping',
          issues(m=maps[:-1] + [(weeks[-1], None)]) == ['missing_content_mapping'])
    check('preflight follow-up', issues(rows=[r for r in ROWS if r[1] < OBSERVED_END.isoformat()]) == ['insufficient_followup'])
    check('preflight empty events', issues(rows=[]) == ['insufficient_followup', 'insufficient_history'])

    con = connect(ROWS, weeks, maps)
    for filename, view in harness.VIEWS:
        con.execute(f'CREATE VIEW {view} AS ' + tr(sql[filename]))

    def rows(q):
        return con.execute(q).fetchall()

    users, groups, detail = oracle.compute(ROWS, WEEKS)
    cohort = {(str(w), u): str(d) for w, u, d in rows('SELECT week_start, user_id, first_date FROM weekly_cohort')}
    seg = {(str(w), u): s for w, u, s in rows('SELECT week_start, user_id, segment FROM segmented_cohort')}
    rng = {(str(w), u): (a, b, c) for w, u, a, b, c in rows('SELECT * FROM range_retention')}
    act = {(str(w), u): a for w, u, a in rows('SELECT * FROM activation_flags')}
    check('user-level rows equal oracle', {k: (d, seg[k], rng[k], act[k]) for k, d in cohort.items()} == users)

    summary = con.execute(tr(sql['05_cohort_summary.sql'])).fetchall()
    check('eight summary rows', len(summary) == 8)
    for r in summary:
        key, counts, rates = (str(r[0]), r[1]), [int(x) for x in r[2:7]], r[7:11]
        check(f'summary {key}', counts == groups.get(key, [0] * 5))
        check(f'rates {key}', all(rate is None if counts[0] == 0 else abs(rate - 100 * n / counts[0]) < 1e-9
                                  for n, rate in zip(counts[1:], rates)))
    got = {(str(w), s, a, c): n for w, s, a, c, n in con.execute(tr(sql['06_app_detail_optional.sql'])).fetchall()}
    check('app detail equals oracle', got == detail)

    report = (f'PASS: {len(passed)} checks\nDuckDB {duckdb.__version__}, sqlglot {sqlglot.__version__}\n'
              'SQL transpiled from Trino dialect. Athena and Trino not executed.\n\n'
              + ''.join(f'PASS {p}\n' for p in passed))
    print(report)
    if '--write' in sys.argv:
        (Path(__file__).resolve().parents[1] / 'outputs' / 'duckdb_report.txt').write_bytes(report.encode('utf-8'))


if __name__ == '__main__':
    main()
