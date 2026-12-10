"""Runs the SQL files in SQLite. date_add / date_diff are day-only Python adapters."""
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from fixtures import ROWS, WEEKS

SQL_DIR = Path(__file__).resolve().parents[1] / 'sql'
VIEWS = [('01_weekly_cohort.sql', 'weekly_cohort'), ('02_user_segmentation.sql', 'segmented_cohort'),
         ('03_range_retention.sql', 'range_retention'), ('04_activation_rate.sql', 'activation_flags')]


class PreflightError(Exception):
    pass


def load_sql():
    return {p.name: p.read_text(encoding='utf-8') for p in sorted(SQL_DIR.glob('*.sql'))}


def date_add(unit, amount, iso):
    if unit != 'day':
        raise ValueError(unit)
    return (date.fromisoformat(iso) + timedelta(days=amount)).isoformat()


def date_diff(unit, start, end):
    if unit != 'day':
        raise ValueError(unit)
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def default_maps(weeks):
    return [(w, f'demo_w{i+1}') for i, w in enumerate(weeks)]


def connect(rows=ROWS, weeks=None, maps=None):
    weeks = [w.isoformat() for w in WEEKS] if weeks is None else weeks
    con = sqlite3.connect(':memory:')
    con.row_factory = sqlite3.Row
    con.create_function('date_add', 3, date_add, deterministic=True)
    con.create_function('date_diff', 3, date_diff, deterministic=True)
    # No primary keys on purpose: Athena does not enforce them, so preflight must.
    con.executescript("""CREATE TABLE analysis_weeks (week_start TEXT);
CREATE TABLE onboarding_contents (week_start TEXT, content_id TEXT);
CREATE TABLE events (user_id TEXT, event_date TEXT, event_type TEXT, channel TEXT, content_id TEXT,
 scroll_depth REAL, session_time_ms INTEGER, app_id TEXT, download_status TEXT);""")
    con.executemany('INSERT INTO analysis_weeks VALUES (?)', [(w,) for w in weeks])
    con.executemany('INSERT INTO onboarding_contents VALUES (?,?)', default_maps(weeks) if maps is None else maps)
    con.executemany('INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?)', rows)
    return con


def preflight(con, sql):
    return [dict(r) for r in con.execute(sql['00_preflight.sql'])]


def run_pipeline(con, sql):
    """Preflight first; refuse to produce metrics when it reports an issue."""
    issues = preflight(con, sql)
    if issues:
        raise PreflightError(issues)
    for filename, view in VIEWS:
        con.execute(f'CREATE TEMP VIEW {view} AS ' + sql[filename].strip().rstrip(';'))
    summary = [dict(r) for r in con.execute(sql['05_cohort_summary.sql'])]
    detail = [dict(r) for r in con.execute(sql['06_app_detail_optional.sql'])]
    return summary, detail
