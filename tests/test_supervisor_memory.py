from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from application.supervisor_memory import evaluate, processes

NOW = datetime(2026, 12, 1, 3, tzinfo=timezone.utc)


def inputs(rss=900):
    return ([dict(pid=10, created_at=NOW.timestamp()-120, rss_mb=rss)],
            [dict(pid=20, created_at=NOW.timestamp()-300, limit_mb=1600)],
            dict(version=1, guard_pid=20, guard_started_at=(NOW-timedelta(seconds=300)).isoformat(),
                 updated_at=NOW.isoformat(), last_completed_at=NOW.isoformat(), phase='COMPLETED',
                 memory_limit_mb=1600, tracked_process_id=10))


def statuses(result):
    return {row['name']: row['status'] for row in result['checks']}


@pytest.mark.parametrize('rss,status', [(900, 'OK'), (1279, 'OK'), (1280, 'PENDING'), (1599, 'PENDING'), (1600, 'FAIL')])
def test_warning_and_limit_do_not_restart_anything(rss, status):
    result = evaluate(*inputs(rss), now=NOW)
    assert statuses(result)['Memória do painel'] == status
    assert statuses(result)['Proteção automática de memória'] == 'OK'


def test_running_guard_without_fresh_heartbeat_is_not_healthy():
    panels, guards, heartbeat = inputs()
    assert statuses(evaluate(panels, guards, {}, now=NOW))['Proteção automática de memória'] == 'PENDING'
    for field in ('updated_at', 'last_completed_at'):
        bad = {**heartbeat, field: (NOW-timedelta(seconds=181)).isoformat()}
        assert statuses(evaluate(panels, guards, bad, now=NOW))['Proteção automática de memória'] == 'FAIL'


def test_guard_pid_reuse_or_changed_target_never_passes():
    panels, guards, heartbeat = inputs()
    heartbeat['guard_started_at'] = (NOW-timedelta(seconds=500)).isoformat()
    assert statuses(evaluate(panels, guards, heartbeat, now=NOW))['Proteção automática de memória'] == 'PENDING'
    panels, guards, heartbeat = inputs()
    heartbeat['tracked_process_id'] = 99
    assert statuses(evaluate(panels, guards, heartbeat, now=NOW))['Proteção automática de memória'] == 'PENDING'


def test_missing_or_duplicate_guard_and_panel_never_pass():
    panels, guards, heartbeat = inputs()
    for collection in ([], guards+guards):
        assert statuses(evaluate(panels, collection, heartbeat, now=NOW))['Proteção automática de memória'] == 'FAIL'
    for collection in ([], panels+panels):
        assert statuses(evaluate(collection, guards, heartbeat, now=NOW))['Memória do painel'] == 'FAIL'


def test_started_is_not_recovered_until_new_cycle_and_current_process_confirmed():
    panels, guards, heartbeat = inputs()
    heartbeat['recovery_attempt'] = dict(attempted_at=(NOW-timedelta(seconds=150)).isoformat(), previous_process_id=9, reason='memory_limit')
    for cycle, server in [((NOW-timedelta(seconds=130)).isoformat(), True), (NOW.isoformat(), False),
                          ((NOW-timedelta(seconds=181)).isoformat(), True)]:
        result = evaluate(panels, guards, heartbeat, now=NOW, cycle_at=cycle, server_ok=server)
        assert result['recovery']['status'] == 'PENDING'
    verified = evaluate(panels, guards, heartbeat, now=NOW, cycle_at=NOW.isoformat(), server_ok=True)
    assert verified['recovery']['status'] == 'CONFIRMED'
    # Historical confirmation survives a later absent cycle; current checks stay separate.
    assert evaluate(panels, guards, heartbeat, previous=verified, now=NOW)['recovery']['status'] == 'CONFIRMED'


@pytest.mark.parametrize('change', ['same_pid', 'old_process', 'high_memory', 'bad_time', 'future_time'])
def test_recovery_requires_real_change_not_just_started_record(change):
    panels, guards, heartbeat = inputs()
    attempt = dict(attempted_at=(NOW-timedelta(seconds=150)).isoformat(), previous_process_id=9)
    if change == 'same_pid': attempt['previous_process_id'] = 10
    if change == 'old_process': panels[0]['created_at'] = NOW.timestamp()-200
    if change == 'high_memory': panels[0]['rss_mb'] = 1600
    if change == 'bad_time': attempt['attempted_at'] = 'invalid'
    if change == 'future_time': attempt['attempted_at'] = (NOW+timedelta(seconds=1)).isoformat()
    heartbeat['recovery_attempt'] = attempt
    result = evaluate(panels, guards, heartbeat, now=NOW, cycle_at=NOW.isoformat(), server_ok=True)
    assert result['recovery']['status'] == 'PENDING'


def test_growth_compares_same_process_only():
    before = evaluate(*inputs(800), now=NOW-timedelta(seconds=60))
    result = evaluate(*inputs(900), previous=before, now=NOW)
    assert result['delta_mb'] == 100 and result['interval_seconds'] == 60
    before['panel']['created_at'] -= 10
    assert 'delta_mb' not in evaluate(*inputs(900), previous=before, now=NOW)


def test_process_matching_excludes_foreign_apps_and_inline_shell_text(tmp_path):
    root = tmp_path
    def proc(pid, name, cmd, cwd=root):
        return SimpleNamespace(pid=pid, info=dict(pid=pid,name=name,cmdline=cmd,create_time=123),
                               cmdline=lambda:cmd, create_time=lambda:123,
                               cwd=lambda:str(cwd), memory_info=lambda:SimpleNamespace(rss=900*1024**2))
    panel = ['python.exe','-m','streamlit','run','dashboard_app.py','--server.port','8532']
    guard = ['powershell.exe','-File',str(root/'scripts/traderianovo_ram_guard.ps1'),'-MemoryLimitMB','1600']
    ps = SimpleNamespace(process_iter=lambda _: [proc(1,'python.exe',panel),proc(2,'python.exe',panel,root/'foreign'),
        proc(3,'powershell.exe',guard),proc(4,'powershell.exe',['powershell.exe','-Command',' '.join(guard)])],
        NoSuchProcess=RuntimeError,AccessDenied=PermissionError)
    panels, guards = processes(root, psutil_module=ps)
    assert [p['pid'] for p in panels] == [1]
    assert [p['pid'] for p in guards] == [3]


def test_memory_failure_is_observational_and_does_not_change_entry_gates():
    from application.system_supervisor import assess
    from tests.test_system_supervisor import healthy, NOW as clock
    obs = healthy();obs['memory'] = evaluate(*inputs(1700), now=NOW)
    result = assess(obs, now=clock)
    assert result['status'] == 'FAIL' and not result['block_entries'] and not result['blocked_symbols']
