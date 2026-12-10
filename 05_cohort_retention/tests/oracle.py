"""Separate pure-Python implementation (sets and date arithmetic, no SQL).
Written by the same author from the same definitions: a cross-check, not an independent audit."""
from datetime import date, timedelta

VISIT_CHANNELS = {'home', 'category_a', 'category_b'}


def compute(rows, weeks):
    visits = {}
    for u, dt, kind, ch, *_ in rows:
        if u is not None and kind == 'impression' and ch and ch.lower() in VISIT_CHANNELS:
            visits.setdefault(u, set()).add(date.fromisoformat(dt))
    users, groups, detail = {}, {}, {}
    for i, w in enumerate(weeks):
        for u, days in visits.items():
            if any(w - timedelta(days=84) <= d < w for d in days):
                continue
            candidates = [d for d in days if w <= d < w + timedelta(days=7)]
            if not candidates:
                continue
            d0 = min(candidates)
            participant, apps = False, []
            for eu, dt, kind, ch, content, scroll, ms, app, status in rows:
                if eu != u:
                    continue
                if (kind == 'content_exit' and content == f'demo_w{i+1}'
                        and w <= date.fromisoformat(dt) < w + timedelta(days=7)
                        and scroll is not None and scroll != 0 and ms is not None and ms <= 300000):
                    participant = True
                if (kind == 'download' and dt == d0.isoformat()
                        and ch is not None and ch.lower() != 'excluded_surface'
                        and status is not None and status not in {'RETRY_USER', 'RETRY_SYSTEM'}):
                    apps.append((app, content))
            segment = 'participated' if participant else 'not_participated'
            flags = tuple(int(any(lo <= (d - d0).days <= hi for d in days)) for lo, hi in [(1, 7), (8, 14), (15, 21)])
            key = (w.isoformat(), u)
            users[key] = (d0.isoformat(), segment, flags, int(bool(apps)))
            group = groups.setdefault((w.isoformat(), segment), [0] * 5)
            for j, v in enumerate((1, *flags, int(bool(apps)))):
                group[j] += v
            for app, content in set(apps):
                detail.setdefault((w.isoformat(), segment, app, content), set()).add(u)
    return users, groups, {k: len(v) for k, v in detail.items()}
