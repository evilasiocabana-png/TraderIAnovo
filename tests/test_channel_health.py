import copy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from application import channel_health as health
from application import source_channel_gate as gate
from application import account_channel_continuity as continuity
from application.learning_store import digest
from tests.test_source_channel_gate import deals

NOW = datetime(2026, 11, 30, 23, tzinfo=timezone.utc)
ACCOUNT = dict(login=123, server='demo', trade_mode=0)
CFG = dict(login=123, server='demo')


@pytest.fixture(autouse=True)
def isolated_seed(tmp_path, monkeypatch):
    monkeypatch.setattr(continuity, 'CONFIG', tmp_path/'no_seed.json')


def snapshot(rows=None, now=NOW):
    return dict(observed_at=now.isoformat(), payload=dict(ok=True, account=ACCOUNT,
                rows=rows if rows is not None else deals(1), open_positions=[]))


def receipt(expected, stage='demo_reference', now=NOW):
    return dict(reference=expected['reference'], geometry=copy.deepcopy(expected['geometry']),
                curve_signature=expected['curve_signature'], observed_at=now.isoformat(),
                first_seen_at=now.isoformat(), stage=stage)


def key(stage='demo_reference'):
    return f'123|demo|7|XAUUSD|{stage}'


def test_no_close_no_recalculation_and_no_missing_stage_false_success(monkeypatch):
    first = health.reconcile(snapshot(), CFG, now=NOW)
    assert first['recomputed'] == 1
    monkeypatch.setattr(gate, 'channel_state', lambda *_: pytest.fail('Must reuse unchanged reference'))
    monkeypatch.setattr(gate, 'reconciled_results', lambda *_: pytest.fail('Must reuse unchanged native evidence'))
    later = health.reconcile(snapshot(now=NOW+timedelta(seconds=60)), CFG, first, now=NOW+timedelta(seconds=60))
    assert later['recomputed'] == 0
    assert later['groups']['7/XAUUSD']['stages']['demo_reference']['status'] == 'PENDING'


def test_only_changed_source_asset_recalculates(monkeypatch):
    first = health.reconcile(snapshot(deals(1)+deals(2, 'M18')), CFG, now=NOW)
    calls = []
    original = gate.channel_state
    monkeypatch.setattr(gate, 'channel_state', lambda rows: (calls.append(rows) or original(rows)))
    later = health.reconcile(snapshot(deals(1)+deals(2, 'M18')+deals(3)), CFG, first, now=NOW)
    assert later['recomputed'] == len(calls) == 1
    assert later['groups']['7/XAUUSD']['closed'] == 2
    assert later['groups']['18/XAUUSD']['reference'] == first['groups']['18/XAUUSD']['reference']


def test_floating_equity_and_quotes_do_not_invalidate_closed_history(monkeypatch):
    data = snapshot()
    data['payload']['account'] = dict(ACCOUNT, equity=100, balance=200)
    data['payload']['open_positions'] = [dict(identifier=99, price_current=100, profit=20)]
    first = health.reconcile(data, CFG, now=NOW)
    data['payload']['account']['equity'] = 300
    data['payload']['open_positions'][0].update(price_current=200, profit=100)
    monkeypatch.setattr(gate, 'reconciled_results', lambda *_: pytest.fail('Quotes must not rebuild history'))
    assert health.reconcile(data, CFG, first, now=NOW)['recomputed'] == 0


def test_history_regression_does_not_silently_replace_last_reference():
    first = health.reconcile(snapshot(deals(1)+deals(2)), CFG, now=NOW)
    failed = health.reconcile(snapshot(), CFG, first, now=NOW)
    assert failed['status'] == 'FAIL'
    assert health.reconcile(snapshot(), CFG, failed, now=NOW)['status'] == 'FAIL'


def test_disappearing_group_remains_tracked_as_history_failure():
    first = health.reconcile(snapshot(), CFG, now=NOW)
    failed = health.reconcile(snapshot([]), CFG, first, now=NOW)
    assert failed['status'] == 'FAIL' and '7/XAUUSD' in failed['groups']
    assert health.reconcile(snapshot([]), CFG, failed, now=NOW)['status'] == 'FAIL'


def test_changed_calculation_code_invalidates_cached_reference(monkeypatch):
    first = health.reconcile(snapshot(), CFG, now=NOW)
    monkeypatch.setattr(health, 'calculation_version', lambda: 'changed-code')
    assert health.reconcile(snapshot(), CFG, first, now=NOW)['recomputed'] == 1


def test_cost_correction_invalidates_even_same_count():
    first = health.reconcile(snapshot(), CFG, now=NOW)
    changed = deals(1); changed[1]['commission'] -= 1
    next_ = health.reconcile(snapshot(changed), CFG, first, now=NOW)
    assert next_['recomputed'] == 1
    assert next_['groups']['7/XAUUSD']['reference'] != first['groups']['7/XAUUSD']['reference']


@pytest.mark.parametrize('field', ['slope', 'lower', 'upper', 'anchor', 'pivots'])
def test_actual_geometry_divergence_detected_even_when_state_and_sum_match(field):
    data = snapshot(sum((deals(i) for i in range(1, 8)), []))
    first = health.reconcile(data, CFG, now=NOW)
    expected = first['groups']['7/XAUUSD']
    obs = receipt(expected)
    obs['geometry']['channel'] = {field: 'wrong'}
    result = health.reconcile(data, CFG, first, {key(): obs}, now=NOW)
    assert result['status'] == 'FAIL'
    assert result['groups']['7/XAUUSD']['stages']['demo_reference']['status'] == 'FAIL'


def test_new_close_same_or_absent_channel_is_healthy_and_waits_for_next_evaluation():
    first = health.reconcile(snapshot(), CFG, now=NOW)
    old_receipt = receipt(first['groups']['7/XAUUSD'])
    later = NOW+timedelta(seconds=60)
    result = health.reconcile(snapshot(deals(1)+deals(2), later), CFG, first,
                              {key(): old_receipt}, now=later)
    group = result['groups']['7/XAUUSD']
    assert group['geometry']['channel'] is None
    assert group['stages']['demo_reference']['status'] == 'PENDING'
    assert result['status'] == 'PENDING'
    matching = receipt(group, now=later)
    result = health.reconcile(snapshot(deals(1)+deals(2), later), CFG, result,
                              {key(): matching}, now=later)
    assert result['groups']['7/XAUUSD']['stages']['demo_reference']['status'] == 'OK'


def test_future_or_stale_native_evidence_never_green():
    for delta in (-181, 1):
        result = health.reconcile(snapshot(now=NOW+timedelta(seconds=delta)), CFG, now=NOW)
        assert result['status'] == 'PENDING' and not result['groups']
    assert health.reconcile(snapshot(), dict(login=456, server='demo'), now=NOW)['status'] == 'PENDING'


def test_newer_receipt_than_native_snapshot_is_pending_not_false_failure():
    first = health.reconcile(snapshot(), CFG, now=NOW)
    obs = receipt(first['groups']['7/XAUUSD'], now=NOW+timedelta(seconds=1))
    obs['reference'] = 'newer'
    result = health.reconcile(snapshot(), CFG, first, {key(): obs}, now=NOW+timedelta(seconds=2))
    assert result['groups']['7/XAUUSD']['stages']['demo_reference']['status'] == 'PENDING'


def test_report_matches_ordered_results_not_just_total():
    first = health.reconcile(snapshot(), CFG, now=NOW)
    obs = receipt(first['groups']['7/XAUUSD'], 'report')
    obs['reference'] = 'report has different ticket/time representation'
    result = health.reconcile(snapshot(), CFG, first, {key('report'): obs}, now=NOW)
    assert result['groups']['7/XAUUSD']['stages']['report']['status'] == 'OK'
    assert health.curve_signature([dict(net=10), dict(net=-5)]) != health.curve_signature([dict(net=-5), dict(net=10)])


def test_incomplete_history_cannot_reuse_prior_green():
    first = health.reconcile(snapshot(), CFG, now=NOW)
    broken = deals(1); broken[1]['volume'] = .05
    result = health.reconcile(snapshot(broken), CFG, first, now=NOW)
    assert result['status'] == 'FAIL'


def test_telemetry_never_waits_for_contended_writer(monkeypatch):
    monkeypatch.delenv('PYTEST_CURRENT_TEST', raising=False)
    monkeypatch.setattr(health, '_latest', {})
    with health._lock:
        health.record(ACCOUNT, 7, 'XAUUSD', gate.channel_state([]), stage='demo_reference')
    assert health._latest == {}


def test_telemetry_is_bounded_and_snapshot_does_not_alias_state(monkeypatch):
    monkeypatch.delenv('PYTEST_CURRENT_TEST', raising=False)
    monkeypatch.setattr(health, '_thread', SimpleNamespace(is_alive=lambda: True))
    monkeypatch.setattr(health, '_latest', {})
    state = gate.channel_state([])
    health.record(ACCOUNT, 7, 'XAUUSD', state, stage='demo_reference')
    state['m29_latch']['enabled'] = 'mutated'
    assert health._latest[key()]['geometry']['m29_latch']['enabled'] is False
    monkeypatch.setattr(health, '_latest', {str(i): {} for i in range(256)})
    health.record(ACCOUNT, 7, 'XAUUSD', state, stage='demo_reference')
    assert len(health._latest) == 256


def test_channel_audit_failure_does_not_change_existing_entry_gates():
    from application.system_supervisor import assess
    from tests.test_system_supervisor import healthy, NOW as supervisor_now
    obs = healthy()
    obs['channel_health'] = dict(status='FAIL', explanation='Geometry mismatch')
    result = assess(obs, now=supervisor_now)
    assert result['status'] == 'FAIL'
    assert result['block_entries'] is False and result['blocked_symbols'] == []


def test_report_uses_fresh_compact_reference_without_recalculating_or_reading_heavy_report(tmp_path, monkeypatch):
    from application import report_source_channels as report
    from application.system_supervisor import atomic_json
    state = health.reconcile(snapshot(deals(1)+deals(2)), CFG, now=NOW)
    path = tmp_path/'health.json'; atomic_json(path, state)
    monkeypatch.setenv('TRADERIA_DEMO_ACCOUNT_LOGIN', '123')
    monkeypatch.setenv('TRADERIA_DEMO_ACCOUNT_SERVER', 'demo')
    monkeypatch.setattr(report, 'channel_state', lambda *_: pytest.fail('No repeated channel computation'))
    groups, warning = report.current_source_channel_groups(path=path, now=NOW)
    assert not warning
    assert groups['M7 / XAUUSD']['summary']['Encerramentos'] == 2
    assert [row['net'] for row in groups['M7 / XAUUSD']['results']] == [95., 95.]
    assert report.current_source_channel_groups(path=path, now=NOW+timedelta(seconds=181))[1]
    monkeypatch.setenv('TRADERIA_DEMO_ACCOUNT_LOGIN', '456')
    assert report.current_source_channel_groups(path=path, now=NOW)[1]


def test_compact_reference_corruption_is_not_silently_displayed(tmp_path, monkeypatch):
    from application.report_source_channels import current_source_channel_groups
    from application.system_supervisor import atomic_json
    state = health.reconcile(snapshot(), CFG, now=NOW)
    state['groups']['7/XAUUSD']['results'][0]['net'] += 1
    path = tmp_path/'health.json'; atomic_json(path, state)
    monkeypatch.setenv('TRADERIA_DEMO_ACCOUNT_LOGIN', '123')
    monkeypatch.setenv('TRADERIA_DEMO_ACCOUNT_SERVER', 'demo')
    groups, warning = current_source_channel_groups(path=path, now=NOW)
    assert groups == {} and warning


def test_receipts_choose_latest_process_evidence_and_ignore_other_version(tmp_path):
    from application.system_supervisor import atomic_json
    folder = tmp_path/'supervisor_observations'
    for pid, stamp, version in [(1, NOW, health.VERSION), (2, NOW+timedelta(seconds=1), health.VERSION),
                                (3, NOW+timedelta(seconds=2), 'old-version')]:
        atomic_json(folder/f'channel_health_{pid}.json', dict(version=version,
            receipts={key(): dict(observed_at=stamp.isoformat(), process=pid)}))
    assert health.receipts(tmp_path)[key()]['process'] == 2
