from datetime import datetime, timezone, timedelta
import json
import pytest

from application.supervisor_gold_volatility import VERSION, NAME, evaluate, observe
from application.system_supervisor import assess
from tests.test_system_supervisor import healthy, NOW


def evidence(state='READY'):
    cfg = dict(enabled=True, version=VERSION, mode='DEMO', login='1', server='Demo', updated_at=NOW.isoformat())
    receipt = dict(version=VERSION, enabled=True, state=state, pid=12, updated_at=NOW.isoformat(),
                   config_updated_at=NOW.isoformat(), periodic_checked_at=NOW.timestamp(),
                   checked_at=NOW.timestamp(), last_closed_m5_utc=NOW.timestamp()-300, atr=5, frozen_atr=3, sma_touched=False)
    return cfg, receipt


def test_default_disabled_is_not_claimed_active():
    result = evaluate({}, {}, now=NOW)
    assert result['status'] == 'OK'
    assert 'desligado' in result['explanation']


def test_configured_is_not_confirmed_active():
    cfg, _ = evidence()
    result = evaluate(cfg, {}, panel_pid=12, now=NOW)
    assert result['status'] == 'PENDING'
    assert 'não comprova ativação' in result['explanation']


@pytest.mark.parametrize('state', ['READY', 'PAUSED'])
def test_natural_filter_states_are_healthy_and_explained(state):
    cfg, receipt = evidence(state)
    result = evaluate(cfg, receipt, panel_pid=12, now=NOW)
    assert result['status'] == 'OK'
    if state == 'PAUSED':
        assert 'Pausa' in result['explanation'] and '4.5000' in result['explanation']
        receipt['sma_touched'] = True
        assert 'já registrado' in evaluate(cfg, receipt, panel_pid=12, now=NOW)['explanation']
    else:
        assert 'novo sinal' in result['explanation']


@pytest.mark.parametrize('mutation', ['stale','future','old_process','old_config','wrong_version','off_receipt'])
def test_missing_current_evidence_is_pending_not_failure(mutation):
    cfg, receipt = evidence()
    if mutation == 'stale': receipt['updated_at'] = (NOW-timedelta(seconds=181)).isoformat()
    if mutation == 'future': receipt['updated_at'] = (NOW+timedelta(seconds=1)).isoformat()
    if mutation == 'old_process': receipt['pid'] = 11
    if mutation == 'old_config': receipt['config_updated_at'] = 'old'
    if mutation == 'wrong_version': receipt['version'] = 'old'
    if mutation == 'off_receipt': receipt['enabled'] = False
    assert evaluate(cfg, receipt, panel_pid=12, now=NOW)['status'] == 'PENDING'


def test_error_alert_does_not_add_global_entry_hold_or_repair():
    cfg, receipt = evidence('DATA_UNAVAILABLE')
    result = evaluate(cfg, receipt, panel_pid=12, now=NOW)
    assert result['status'] == 'FAIL'
    observation = healthy()
    observation['gold_volatility'] = result
    state = assess(observation, now=NOW)
    assert state['status'] == 'FAIL' and not state['block_entries'] and not state['blocked_symbols']
    row = next(row for row in state['checks'] if row['name'] == NAME)
    assert not row['critical'] and 'não ativa' in row['action']
    assert state['gold_volatility'] == result


def test_disabled_request_still_awaits_old_active_receipt():
    cfg, receipt = evidence()
    cfg['enabled'] = False
    assert evaluate(cfg, receipt, panel_pid=12, now=NOW)['status'] == 'PENDING'


@pytest.mark.parametrize('value', [None, 0, -1, float('nan')])
def test_pause_without_valid_anchor_is_not_green(value):
    cfg, receipt = evidence('PAUSED')
    receipt['frozen_atr'] = value
    assert evaluate(cfg, receipt, panel_pid=12, now=NOW)['status'] == 'FAIL'


def test_passive_read_only_observation(tmp_path):
    cfg, receipt = evidence('PAUSED')
    runtime = tmp_path / '.traderia/runtime'
    runtime.mkdir(parents=True)
    for name, payload in [('gold_volatility_config.json', cfg), ('gold_volatility_status.json', receipt),
                          ('supervisor_config.json', {'login':1,'server':'Demo'})]:
        (runtime/name).write_text(json.dumps(payload))
    before = {p.name:p.read_bytes() for p in runtime.iterdir()}
    assert observe(tmp_path, panel_pid=12, now=NOW)['status'] == 'OK'
    assert before == {p.name:p.read_bytes() for p in runtime.iterdir()}
    (runtime/'gold_volatility_status.json').write_text('{bad')
    assert observe(tmp_path, panel_pid=12, now=NOW)['status'] == 'FAIL'


def test_wrong_demo_identity_never_green(tmp_path):
    cfg, _ = evidence()
    runtime = tmp_path / '.traderia/runtime'
    runtime.mkdir(parents=True)
    (runtime/'gold_volatility_config.json').write_text(json.dumps(cfg))
    (runtime/'supervisor_config.json').write_text(json.dumps({'login':2,'server':'Demo'}))
    assert observe(tmp_path, now=NOW)['status'] == 'FAIL'


def test_pause_transition_is_in_supervisor_message_without_repair(tmp_path, monkeypatch):
    from scripts import system_supervisor as runner
    from unittest.mock import Mock
    cfg, receipt = evidence()
    observation = healthy()
    observation['gold_volatility'] = evaluate(cfg, receipt, panel_pid=12, now=NOW)
    monkeypatch.setattr(runner, 'RUNTIME', tmp_path)
    monkeypatch.setattr(runner, 'STATE', tmp_path / 'state.json')
    monkeypatch.setattr(runner, 'observe', lambda: observation)
    # Freeze assessment time so only the intended gold transition changes.
    monkeypatch.setattr(runner, 'assess', lambda obs, old: assess(obs, old, now=NOW))
    event = Mock()
    monkeypatch.setattr(runner, 'event', event)
    monkeypatch.setattr(runner, 'notify', lambda _: None)
    monkeypatch.setattr(runner, 'child', lambda *a, **kw: pytest.fail('No repairs'))
    runner.run_once(repair=False)
    receipt['state'] = 'PAUSED'
    observation['gold_volatility'] = evaluate(cfg, receipt, panel_pid=12, now=NOW)
    runner.run_once(repair=False)
    assert event.call_count == 2
    assert 'Pausa por volatilidade' in event.call_args.args[2]


@pytest.mark.parametrize('mutation', ['missing_periodic', 'stale_periodic', 'future_periodic',
                                     'old_candle', 'open_candle', 'invalid_candle', 'stale_checked'])
def test_periodic_and_closed_candle_required_even_with_fresh_entry_receipt(mutation):
    cfg, receipt = evidence()
    if mutation == 'missing_periodic': receipt.pop('periodic_checked_at')
    if mutation == 'stale_periodic': receipt['periodic_checked_at'] -= 181
    if mutation == 'future_periodic': receipt['periodic_checked_at'] += 1
    if mutation == 'old_candle': receipt['last_closed_m5_utc'] -= 300
    if mutation == 'open_candle': receipt['last_closed_m5_utc'] += 300
    if mutation == 'invalid_candle': receipt['last_closed_m5_utc'] = float('nan')
    if mutation == 'stale_checked': receipt['checked_at'] -= 600
    result = evaluate(cfg, receipt, panel_pid=12, now=NOW)
    assert result['status'] == 'PENDING'
    assert 'candidato de ouro' not in result['explanation']


def test_recovery_removes_current_error_only_after_verified_current_candle():
    cfg, receipt = evidence()
    receipt['recovery']={'status':'CONFIRMED','confirmed_at':NOW.timestamp()}
    result=evaluate(cfg,receipt,panel_pid=12,now=NOW)
    assert result['status']=='OK' and result['corrected']=='SIM'
    observation=healthy();observation['gold_volatility']=result
    row=next(r for r in assess(observation,now=NOW)['checks'] if r['name']==NAME)
    assert row['corrected']=='SIM'
    receipt['error']='still broken'
    result=evaluate(cfg,receipt,panel_pid=12,now=NOW)
    assert result['status']=='FAIL' and result['corrected'] is None


@pytest.mark.parametrize('quote,expected', [
    ({'age_seconds': 420, 'checked_at': NOW.timestamp()}, '420.0 s'),
    ({'age_seconds': -2, 'checked_at': NOW.timestamp()}, 'idade negativa'),
    ({}, 'ainda não registrada'),
    ({'age_seconds': 420, 'checked_at': NOW.timestamp()-181}, 'ainda não registrada'),
    ({'age_seconds': float('nan'), 'checked_at': NOW.timestamp()}, 'ainda não registrada'),
])
def test_quote_failure_explains_freshness_without_claiming_session_or_atr_failure(quote, expected):
    cfg, receipt = evidence('DATA_UNAVAILABLE')
    receipt.update(error='Relogio/tick XAUUSD sem confirmacao recente', quote=quote,
                   recovery={'status': 'CONFIRMED'})
    result = evaluate(cfg, receipt, panel_pid=12, now=NOW)
    assert result['status'] == 'FAIL' and result['corrected'] is None
    assert expected in result['explanation']
    assert 'Não é pausa por ATR' in result['explanation']
    assert '200 candles' in result['explanation']
    assert 'Verificar sessão' in result['explanation']
