from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from application import real_gold_volatility as g


BASE = 1796169600  # broker-clock midnight, 2026-12-02


def bar(i, opening=100, high=101, low=99, close=100):
    return dict(time=BASE + i * 300, open=opening, high=high, low=low, close=close)


def warmed():
    model = g.ChannelPause()
    for i in range(30):
        model.advance(bar(i))
    return model


def enabled_guard(tmp_path):
    config, state = tmp_path / 'config.json', tmp_path / 'state.json'
    g.set_enabled(True, config)
    return g.GoldVolatilityGuard(config, state)


def fake_provider(rows, now):
    return SimpleNamespace(mt5=SimpleNamespace(symbol_info_tick=Mock(return_value=SimpleNamespace(time=now))),
                           get_recent_candles=Mock(return_value=rows))


def test_exact_threshold_only_up_closed_candle_and_frozen_anchor():
    m = warmed()
    assert m.advance(bar(30, 100, 105, 99, 104)) == 'PAUSE'
    assert m.anchor == 2 and m.atr > m.anchor
    frozen = m.anchor
    m.advance(bar(31, 104, 140, 103, 130))
    assert m.anchor == frozen and m.active
    down = warmed()
    assert down.advance(bar(30, 105, 105, 99, 100)) is None
    assert not down.active


def test_touch_is_remembered_but_atr_must_contract():
    m = warmed()
    m.advance(bar(30, 100, 140, 99, 135))
    assert not m.touched  # trigger candle cannot count as its own return
    m.advance(bar(31, 135, 136, 99, 102))
    assert m.active and m.touched and m.atr > 1.5 * m.anchor
    releases = []
    for i in range(32, 100):
        if m.advance(bar(i, 102, 102.5, 101.5, 102)) == 'RELEASE':
            releases.append(i)
    assert len(releases) == 1 and not m.active


def test_low_atr_without_touch_does_not_release():
    m = warmed()
    m.advance(bar(30, 100, 106, 99, 105))
    m.advance(bar(31, 105, 105.5, 104.5, 105))
    assert m.atr <= 1.5 * m.anchor and m.active and not m.touched


def test_disabled_performs_no_market_reads_or_state_writes(tmp_path):
    guard = g.GoldVolatilityGuard(tmp_path / 'missing.json', tmp_path / 'state.json')
    p = fake_provider([], BASE)
    assert guard.rejection(p, 'XAUUSD', datetime.now(timezone.utc).isoformat()) is None
    assert guard.status()['state'] == 'DISABLED'
    p.mt5.symbol_info_tick.assert_not_called()
    p.get_recent_candles.assert_not_called()
    assert not guard.state_path.exists()


def test_open_m5_is_ignored_then_triggers_at_close(tmp_path):
    guard = enabled_guard(tmp_path)
    rows = [bar(i) for i in range(30)] + [bar(30, 100, 140, 99, 135)]
    now = BASE + 30 * 300 + 150
    p = fake_provider(rows, now)
    guard.refresh(p, now=now)
    assert guard.error is None and not guard.model.active
    now = BASE + 31 * 300
    p.mt5.symbol_info_tick.return_value.time = now
    guard.refresh(p, now=now)
    assert guard.model.active and guard.model.anchor == 2


def test_persist_restart_and_incremental_cache(tmp_path):
    guard = enabled_guard(tmp_path)
    rows = [bar(i) for i in range(30)] + [bar(30, 100, 140, 99, 135)]
    now = BASE + 31 * 300
    p = fake_provider(rows, now)
    guard.refresh(p, now=now)
    state = asdict(guard.model)
    guard.refresh(p, now=now + 2)
    assert p.get_recent_candles.call_count == 1
    restored = g.GoldVolatilityGuard(guard.config_path, guard.state_path)
    restored.refresh(p, now=now + 2)
    assert restored.error is None and asdict(restored.model) == state


@pytest.mark.parametrize('failure', ['stale', 'duplicate', 'missing', 'nan', 'corrupt_state', 'corrupt_config'])
def test_bad_evidence_blocks_gold_only(tmp_path, failure, monkeypatch):
    guard = enabled_guard(tmp_path)
    rows = [bar(i) for i in range(30)]
    now = BASE + 30 * 300
    if failure == 'stale': rows = rows[:-1]
    if failure == 'duplicate': rows.insert(10, rows[10])
    if failure == 'missing': rows = []
    if failure == 'nan': rows[-1]['close'] = float('nan')
    if failure == 'corrupt_state': guard.state_path.write_text('{bad')
    if failure == 'corrupt_config': guard.config_path.write_text('{bad')
    monkeypatch.setattr(g.time, 'time', lambda: now)
    p = fake_provider(rows, now)
    assert guard.rejection(p, 'XAUUSD', datetime.now(timezone.utc).isoformat())
    assert guard.rejection(p, 'EURUSD', datetime.now(timezone.utc).isoformat()) is None
    assert guard.status()['state'] == 'DATA_UNAVAILABLE'


def test_release_never_reuses_prior_signal(tmp_path, monkeypatch):
    guard = enabled_guard(tmp_path)
    rows = [bar(i) for i in range(30)] + [bar(30, 100, 105, 99, 104), bar(31)]
    now = BASE + 32 * 300
    monkeypatch.setattr(g.time, 'time', lambda: now)
    p = fake_provider(rows, now)
    guard.refresh(p, now=now)
    assert not guard.model.active and guard.model.released_at == now
    assert guard.rejection(p, 'XAUUSD', datetime.fromtimestamp(now, timezone.utc).isoformat())
    assert guard.rejection(p, 'XAUUSD', datetime.fromtimestamp(now + 1, timezone.utc).isoformat()) is None


@pytest.mark.parametrize('source', ['M18', 'M29'])
@pytest.mark.parametrize('side', ['BUY', 'SELL'])
def test_follower_permanently_discards_paused_originals_and_reinforcements(tmp_path, monkeypatch, source, side):
    from tests.test_demo_real_follower import setup
    from application import demo_real_follower as f
    follower, record, provider = setup(tmp_path, monkeypatch)
    record['order'].update(symbol='XAUUSD', side=side,
                          operational_model='MODELO_23_BASKET_ACCUMULATOR_SOURCE_' + source)
    veto = Mock(return_value='Filtro ouro: pausa')
    monkeypatch.setattr(g, 'entry_rejection', veto)
    follower.run(provider)
    with follower.connect() as db:
        assert db.execute('SELECT state FROM deliveries').fetchone()[0] == 'FILTERED'
    veto.return_value = None
    f.DemoRealFollower(follower.path).run(provider)
    provider.submit_order.assert_not_called()
    provider.mt5.positions_get = Mock(side_effect=AssertionError('no cancellation or position mutation'))
    # A distinct future decision is the only thing eligible for submission.
    record['attempt_id'] = 'new-signal'
    follower.run(provider)
    provider.submit_order.assert_called_once()


def test_provider_revalidates_before_send(monkeypatch):
    from tests.test_demo_real_follower import record, provider
    from application import demo_real_follower as f
    r, p = record(), provider()
    r['order']['symbol'] = 'XAUUSD'
    order = f.make_order(r)
    p._demo_follow_context = dict(record=r, order=asdict(order))
    monkeypatch.setattr(f, 'proof', lambda _: {})
    monkeypatch.setattr(g, 'entry_rejection', lambda *args: 'paused at boundary')
    assert f.validation_error(p, order) == 'paused at boundary'


def test_dec02_frozen_history_prefixes_and_restart():
    fixture = json.loads((Path(__file__).parent / 'fixtures/gold_volatility_20261202.json').read_text())
    m = g.ChannelPause(**fixture['initial_state'])
    previous = fixture['initial_state']
    events = []
    for i, b in enumerate(fixture['bars']):
        # Reconstruct only the past at every prefix and compare streaming state.
        prefix = g.ChannelPause(**fixture['initial_state'])
        for row in fixture['bars'][:i + 1]:
            prefix.advance(row)
        event = m.advance(b)
        assert asdict(prefix) == asdict(m)
        restarted = g.ChannelPause(**json.loads(json.dumps(previous)))
        assert restarted.advance(b) == event
        assert asdict(restarted) == asdict(m)
        previous = asdict(m)
        if event:
            events.append((event, b['time'] + 300))
    expected = datetime(2026, 12, 2, 15, 35, tzinfo=timezone.utc).timestamp()
    assert events == [('PAUSE', expected)]  # 10:35 BRT, raw broker UTC+2
    assert m.active and m.touched
    assert m.anchor == pytest.approx(4.237193311491358)
    assert m.atr > 1.5 * m.anchor


def test_closed_boundary_invalidates_cache_immediately(tmp_path):
    guard = enabled_guard(tmp_path)
    rows = [bar(i) for i in range(30)]
    now = BASE + 31 * 300 - 1.1
    p = fake_provider(rows, now)
    guard.refresh(p, now=now)
    guard.refresh(p, now=now + 1)  # cached refresh just before boundary
    p.get_recent_candles.return_value = rows + [bar(30, 100, 140, 99, 135)]
    p.mt5.symbol_info_tick.return_value.time = now + 1.1
    guard.refresh(p, now=now + 1.1)
    assert guard.model.active and p.get_recent_candles.call_count == 2


def test_clock_offset_and_stale_tick_fail_closed(tmp_path):
    guard = enabled_guard(tmp_path)
    rows = [bar(i) for i in range(30)]
    broker_now = BASE + 30 * 300
    p = fake_provider(rows, broker_now)
    guard.refresh(p, now=broker_now - 7200)
    assert guard.error is None and guard.offset == 7200
    p.mt5.symbol_info_tick.return_value.time = broker_now - 60
    guard.refresh(p, now=broker_now - 7200, force=True)
    assert guard.error


def test_disabled_gold_preserves_order_payload_and_no_tp(tmp_path, monkeypatch):
    from tests.test_demo_real_follower import setup
    from application import demo_real_follower as f
    follower, record, provider = setup(tmp_path, monkeypatch)
    record['order'].update(symbol='XAUUSD', target=0)
    provider._gold_volatility_guard = g.GoldVolatilityGuard(tmp_path / 'config.json', tmp_path / 'state.json')
    expected = f.make_order(record)
    follower.run(provider)
    assert provider.submit_order.call_args.args[0] == expected
    assert expected.target == 0


def test_guard_never_prevents_existing_exit_management(monkeypatch):
    from scripts import run_additional_real as worker
    from tests.test_mt5_real_execution_account import MT5RealAccountTest
    mt5, _, _ = MT5RealAccountTest().real()
    service = Mock()
    service._evaluate_model23_risk_gate.return_value = None
    service._evaluate_model29_risk_gate.return_value = None
    service._demo_real_follower.run.return_value = {'status': 'FOLLOW_WAITING_DEMO'}
    guard = service.demo_robot_execution_service.provider._gold_volatility_guard
    guard.status.return_value = {'state': 'PAUSED', 'enabled': True, 'version': g.VERSION}
    guard.refresh.side_effect = lambda p: service.manage_mt5_open_execution_positions.assert_called_once()
    monkeypatch.setattr('core.mt5_execution_account.MT5ExecutionAccount.rejection', lambda *a: None)
    monkeypatch.setattr(worker, 'real_control_allows', lambda **kw: True)
    monkeypatch.setattr(worker, 'synchronize_inputs', lambda: None)
    monkeypatch.setattr(worker, 'apply_models', lambda s: None)
    monkeypatch.setattr(worker, 'read_json', lambda p: {'online': True})
    monkeypatch.setenv('TRADERIA_WEEKLY_ROBOT_SCHEDULE_ENABLED', '0')
    result = worker.cycle(service, mt5)
    assert result['gold_volatility_filter']['state'] == 'PAUSED'
    service.manage_mt5_open_execution_positions.assert_called_once()


def test_transport_veto_is_known_rejection_and_exits_bypass_it(monkeypatch):
    from tests.test_mt5_real_execution_account import MT5RealAccountTest
    mt5, provider, _ = MT5RealAccountTest().real()
    monkeypatch.setenv('TRADERIA_REAL_FOLLOW_DEMO', '1')
    monkeypatch.setenv('TRADERIA_WEEKLY_ROBOT_SCHEDULE_ENABLED', '0')
    reject = Mock(return_value='Filtro ouro: pausa')
    monkeypatch.setattr(g, 'entry_rejection', reject)
    request = {'action': mt5.TRADE_ACTION_DEAL, 'symbol': 'XAUUSD'}
    result = provider._result_from_response(provider._checked_order_send(request))
    assert result.status == 'REJECTED' and not result.accepted
    assert not mt5.requests
    reject.reset_mock()
    close = provider._result_from_response(provider._checked_order_send(dict(request, position=321)))
    assert close.accepted
    reject.assert_not_called()
    modify = provider._result_from_response(provider._checked_order_send(
        dict(request, position=321, action=mt5.TRADE_ACTION_SLTP)))
    assert modify.accepted
    reject.assert_not_called()
