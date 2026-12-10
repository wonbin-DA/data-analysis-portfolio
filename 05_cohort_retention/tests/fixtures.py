"""Deterministic boundary-case fixtures (not a simulated population). Standard library only."""
from datetime import date, timedelta

START = date(2024, 4, 1)  # fictitious dates
WEEKS = [START + timedelta(days=7*i) for i in range(4)]
HISTORY_START, OBSERVED_END = START - timedelta(days=85), WEEKS[-1] + timedelta(days=27)
FIELDS = ['user_id', 'event_date', 'event_type', 'channel', 'content_id', 'scroll_depth',
          'session_time_ms', 'app_id', 'download_status']
ROWS = []

def event(u, offset, kind='impression', channel='home', content=None, scroll=None, ms=None, app=None, status=None):
    ROWS.append((u,(START+timedelta(days=offset)).isoformat(),kind,channel,content,scroll,ms,app,status))

def visit(u, *days, channel='home'):
    for d in days: event(u,d,channel=channel)

def exit_event(u, day, content='demo_w1', scroll=20, ms=1000, kind='content_exit'):
    event(u,day,kind=kind,content=content,scroll=scroll,ms=ms)

def download(u, day, app='app_a', status='START', channel='item_page', content=None):
    event(u,day,kind='download',channel=channel,app=app,status=status,content=content)

# Boundary and negative examples. Offsets are relative to the fictitious W1 start.
visit('history_boundary', -84,0)  # exactly -84 is included in lookback
visit('outside_history', -85,0)  # outside W1 lookback despite being observed
for boundary in (1,7,8,14,15,21,22): visit(f'boundary_{boundary}',0,boundary)
visit('no_history', 0,1,1,7,8,14,15,21,22)
exit_event('no_history',3)  # later participation, not D0
for app in ('app_a','app_b','app_b'): download('no_history',0,app=app)
visit('never_returns', 0)
visit('only_d22', 0,22)
visit('next_day_download', 0,1); download('next_day_download',1)
visit('resume',0); download('resume',0,status='RETRY_USER'); download('resume',0,status='RETRY_SYSTEM')
visit('null_status',0); download('null_status',0,status=None)
visit('excluded_download_channel',0); download('excluded_download_channel',0,channel='excluded_surface')
visit('null_channel_download',0); download('null_channel_download',0,channel=None)
visit('zero_scroll',0); exit_event('zero_scroll',0,scroll=0)
visit('null_scroll',0); exit_event('null_scroll',0,scroll=None)
visit('too_long',0); exit_event('too_long',0,ms=300001)
visit('null_time',0); exit_event('null_time',0,ms=None)
visit('exact_time',0); exit_event('exact_time',0,ms=300000)
visit('wrong_event',0); exit_event('wrong_event',0,kind='click')
visit('wrong_content',0); exit_event('wrong_content',0,content='unmapped')
visit('wrong_week',0,7); exit_event('wrong_week',7,content='demo_w2')
visit('other_tab',0,7,channel='CaTeGoRy_A')
visit('not_visit',0,channel='excluded_surface')
exit_event('no_visit_participant',0)
visit('late_d0',6,13,14,20,21,27,28); exit_event('late_d0',6)
visit('w2_user',7,8); exit_event('w2_user',7,content='demo_w2'); download('w2_user',7)
visit('w3_user',14,21); download('w3_user',14)
visit('w4_user',27,48)  # last D0, last D21 of study
visit('null_user',0); ROWS[-1]=(None,)+ROWS[-1][1:]

# Added in v1.2
visit('third_channel_return', 0, 1, channel='category_b')
visit('exit_next_week', 0); exit_event('exit_next_week', 7)
visit('exit_prior_week', 0); exit_event('exit_prior_week', -1)
visit('other_week_content', 0); exit_event('other_week_content', 0, content='demo_w2')
visit('click_return', 0); event('click_return', 1, kind='click')
visit('click_with_status', 0); event('click_with_status', 0, kind='click', channel='item_page', status='START')
download('third_channel_return', 0, content='demo_item')
download('third_channel_return', 1, app='app_late')
visit('mixed_case_excluded', 0); download('mixed_case_excluded', 0, channel='Excluded_Surface')
visit('empty_values', 0); download('empty_values', 0, channel='', status='', app=None)
download('download_before_visit', 0); visit('download_before_visit', 3)
visit('other_surface_before', -10, channel='search'); visit('other_surface_before', 0)
visit('return_to_participate', 0, 2); exit_event('return_to_participate', 2)
visit('split_condition', 0); exit_event('split_condition', 0, scroll=0); exit_event('split_condition', 0, ms=400000)
