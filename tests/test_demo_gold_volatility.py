from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from application import demo_gold_volatility as g


@pytest.fixture(autouse=True)
def isolated_config(tmp_path, monkeypatch):
    monkeypatch.setattr(g, 'configured_identity', lambda: ('1', 'Test-Demo'))
    monkeypatch.setattr(g, 'CONFIG', tmp_path / 'global_config.json')
    monkeypatch.setattr(g, 'STATE', tmp_path / 'global_state.json')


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
    return SimpleNamespace(execution_account=SimpleNamespace(mode='DEMO'),
                           mt5=SimpleNamespace(account_info=lambda:SimpleNamespace(login=1, server='Test-Demo', trade_mode=0),
                           symbol_info_tick=Mock(return_value=SimpleNamespace(time=now))),
                           get_recent_candles=Mock(return_value=rows))


def prime_tick(guard, provider, now):
    """Give scenarios a prior observed tick; startup behavior has separate tests."""
    if guard.tick_seen is None:
        tick = provider.mt5.symbol_info_tick.return_value
        saved = tick.time
        tick.time = saved - 1
        guard.refresh(provider, now=now-1, monotonic_now=now-1, force=True)
        tick.time = saved


def refresh_market(guard, provider, *, now, force=False):
    prime_tick(guard, provider, now)
    guard.refresh(provider, now=now, monotonic_now=now, force=force)


def periodic_market(provider, *, now):
    guard = getattr(provider, '_gold_volatility_guard', None)
    if guard is not None:
        prime_tick(guard, provider, now)
    return g.periodic_check(provider, now=now, monotonic_now=now)


@pytest.mark.parametrize('trigger', [bar(30, 100, 105, 99, 104), bar(30, 105, 105, 99, 100)])
def test_exact_threshold_both_directions_closed_candle_and_frozen_anchor(trigger):
    m = warmed()
    assert m.advance(trigger) == 'PAUSE'
    assert m.anchor == 2 and m.atr > m.anchor
    frozen = m.anchor
    m.advance(bar(31, 104, 140, 103, 130))
    assert m.anchor == frozen and m.active


@pytest.mark.parametrize('candle', [bar(30, 100, 105, 99, 100),
                                   bar(30, 100, 104.99, 99, 104),
                                   bar(30, 104, 104.99, 99, 100)])
def test_neutral_or_below_threshold_does_not_trigger(candle):
    m = warmed()
    assert m.advance(candle) is None
    assert not m.active and m.anchor is None


def test_existing_pause_survives_opposite_shock_and_releases_normally():
    m = warmed()
    m.advance(bar(30,100,106,99,105))
    anchor, triggered = m.anchor, m.triggered_at
    # Resume persisted active state; a downside shock must not reset its anchor.
    m = g.ChannelPause(**json.loads(json.dumps(asdict(m))))
    assert m.advance(bar(31,105,106,95,96)) is None
    assert m.active and m.anchor == anchor and m.triggered_at == triggered
    events = []
    for i in range(32,100):
        event = m.advance(bar(i,100,101,99,100))
        if event: events.append(event)
    assert events == ['RELEASE'] and not m.active
    assert m.anchor == anchor and m.touched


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


@pytest.mark.parametrize('trigger', [bar(30,100,140,99,135), bar(30,135,140,99,100)])
def test_open_m5_is_ignored_then_triggers_at_close(tmp_path, trigger):
    guard = enabled_guard(tmp_path)
    rows = [bar(i) for i in range(30)] + [trigger]
    now = BASE + 30 * 300 + 150
    p = fake_provider(rows, now)
    refresh_market(guard, p, now=now)
    assert guard.error is None and not guard.model.active
    now = BASE + 31 * 300
    p.mt5.symbol_info_tick.return_value.time = now
    refresh_market(guard, p, now=now)
    assert guard.model.active and guard.model.anchor == 2


def test_persist_restart_and_incremental_cache(tmp_path):
    guard = enabled_guard(tmp_path)
    rows = [bar(i) for i in range(30)] + [bar(30, 100, 140, 99, 135)]
    now = BASE + 31 * 300
    p = fake_provider(rows, now)
    refresh_market(guard, p, now=now)
    state = asdict(guard.model)
    refresh_market(guard, p, now=now + 2)
    assert p.get_recent_candles.call_count == 1
    restored = g.GoldVolatilityGuard(guard.config_path, guard.state_path)
    refresh_market(restored, p, now=now + 2)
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
    monkeypatch.setattr(g.time, 'monotonic', lambda: now)
    p = fake_provider(rows, now)
    assert guard.rejection(p, 'XAUUSD', datetime.now(timezone.utc).isoformat())
    assert guard.rejection(p, 'EURUSD', datetime.now(timezone.utc).isoformat()) is None
    assert guard.status()['state'] == 'DATA_UNAVAILABLE'


def test_release_never_reuses_prior_signal(tmp_path, monkeypatch):
    guard = enabled_guard(tmp_path)
    rows = [bar(i) for i in range(30)] + [bar(30, 100, 105, 99, 104), bar(31)]
    now = BASE + 32 * 300
    monkeypatch.setattr(g.time, 'time', lambda: now)
    monkeypatch.setattr(g.time, 'monotonic', lambda: now)
    p = fake_provider(rows, now)
    refresh_market(guard, p, now=now)
    assert not guard.model.active and guard.model.released_at == now
    assert guard.rejection(p, 'XAUUSD', datetime.fromtimestamp(now, timezone.utc).isoformat())
    assert guard.rejection(p, 'XAUUSD', datetime.fromtimestamp(now + 1, timezone.utc).isoformat()) is None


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
    # Downside range 14.13 / previous mean 4.0125 = 3.52x, followed
    # by SMA touch/ATR contraction. The later upside episode is unchanged.
    assert events == [('PAUSE', 1796196900), ('RELEASE', 1796197500), ('PAUSE', expected)]
    assert m.active and m.touched
    assert m.anchor == pytest.approx(4.237193311491358)
    assert m.atr > 1.5 * m.anchor


def test_closed_boundary_invalidates_cache_immediately(tmp_path):
    guard = enabled_guard(tmp_path)
    rows = [bar(i) for i in range(30)]
    now = BASE + 31 * 300 - 1.1
    p = fake_provider(rows, now)
    refresh_market(guard, p, now=now)
    refresh_market(guard, p, now=now + 1)  # cached refresh just before boundary
    p.get_recent_candles.return_value = rows + [bar(30, 100, 140, 99, 135)]
    p.mt5.symbol_info_tick.return_value.time = now + 1.1
    refresh_market(guard, p, now=now + 1.1)
    assert guard.model.active and p.get_recent_candles.call_count == 2


def test_clock_offset_and_stale_tick_fail_closed(tmp_path):
    guard = enabled_guard(tmp_path)
    rows = [bar(i) for i in range(30)]
    broker_now = BASE + 30 * 300
    p = fake_provider(rows, broker_now)
    refresh_market(guard, p, now=broker_now - 7200)
    assert guard.error is None and guard.offset == 0
    p.mt5.symbol_info_tick.return_value.time = broker_now - 60
    refresh_market(guard, p, now=broker_now - 7200, force=True)
    assert guard.error


def gold_order(source='M18', side='BUY', candle=BASE + 31*300):
    from domain.contracts.execution_order import ExecutionOrder
    return ExecutionOrder(side, .1, 100, 90, 0, symbol='XAUUSD',
                          operational_model='MODELO_23_BASKET_ACCUMULATOR_SOURCE_' + source,
                          plan_snapshot={'timeframe': 'M5',
                                         'candle_time': datetime.fromtimestamp(candle, timezone.utc).isoformat()})


@pytest.mark.parametrize('source', ['M18', 'M29'])
@pytest.mark.parametrize('side', ['BUY', 'SELL'])
def test_demo_discards_signals_across_release_disable_and_restart(tmp_path, monkeypatch, source, side):
    guard = enabled_guard(tmp_path)
    rows = [bar(i) for i in range(30)] + [bar(30, 100, 140, 99, 135)]
    now = BASE + 31*300
    p = fake_provider(rows, now)
    p._gold_volatility_guard = guard
    monkeypatch.setattr(g.time, 'time', lambda: now)
    monkeypatch.setattr(g.time, 'monotonic', lambda: now)
    order = gold_order(source, side)
    assert g.entry_rejection(p, order)
    # Disabling/restarting must not make a discarded signal eligible again.
    g.set_enabled(False, guard.config_path)
    p._gold_volatility_guard = g.GoldVolatilityGuard(guard.config_path, guard.state_path)
    assert 'descartado' in g.entry_rejection(p, order)
    assert g.entry_rejection(p, gold_order(source, side, BASE+32*300)) is None


def test_real_never_applies_an_independent_volatility_veto(tmp_path):
    p = fake_provider([], BASE)
    p.execution_account.mode = 'REAL'
    p._gold_volatility_guard = Mock()
    p._gold_volatility_guard.refresh.side_effect = AssertionError('Real must follow Demo')
    assert g.entry_rejection(p, gold_order()) is None
    p._gold_volatility_guard.refresh.assert_not_called()


def test_guard_rejects_wrong_demo_account(tmp_path):
    guard = enabled_guard(tmp_path)
    now = BASE + 30*300
    p = fake_provider([bar(i) for i in range(30)], now)
    p.mt5.account_info = lambda: SimpleNamespace(login=99, server='wrong', trade_mode=0)
    refresh_market(guard, p, now=now)
    assert 'Conta Demo' in guard.error
    p.get_recent_candles.assert_not_called()


@pytest.mark.parametrize('source', ['M18', 'M29'])
def test_demo_blocks_before_broker_and_parallel_publication(tmp_path, monkeypatch, source):
    from tests.test_mt5_demo_execution_provider import MT5DemoExecutionProviderTest, _FakeMT5
    from application import parallel_account_dispatch as dispatch
    mt5 = _FakeMT5()
    p = MT5DemoExecutionProviderTest()._provider(mt5)
    p._parallel_source_order = gold_order(source)
    monkeypatch.setenv('TRADERIA_WEEKLY_ROBOT_SCHEDULE_ENABLED', '0')
    veto = Mock(return_value='Filtro ouro Demo: pausa')
    publish = Mock()
    monkeypatch.setattr(g, 'entry_rejection', veto)
    monkeypatch.setattr(dispatch, 'publish', publish)
    result = p._result_from_response(p._checked_order_send({'action': mt5.TRADE_ACTION_DEAL, 'symbol': 'XAUUSD'}))
    assert result.status == 'REJECTED'
    assert not mt5.requests
    publish.assert_not_called()
    # Existing positions keep exits and stop/TP management even while paused.
    veto.reset_mock()
    for action in (mt5.TRADE_ACTION_DEAL, mt5.TRADE_ACTION_SLTP):
        response = p._checked_order_send({'action': action, 'symbol': 'XAUUSD', 'position': 123})
        assert p._result_from_response(response).accepted
    veto.assert_not_called()
    publish.assert_not_called()


def test_blocked_submit_cannot_replace_existing_pending(monkeypatch):
    from tests.test_mt5_demo_execution_provider import MT5DemoExecutionProviderTest, _FakeMT5
    mt5 = _FakeMT5()
    p = MT5DemoExecutionProviderTest()._provider(mt5)
    p._replace_pending_stop_order_locked = Mock(side_effect=AssertionError('do not touch existing pending'))
    monkeypatch.setattr(g, 'entry_rejection', lambda *a: 'Filtro ouro Demo: pausa')
    assert p.submit_order(gold_order()).status == 'REJECTED'
    assert not mt5.requests
    p._replace_pending_stop_order_locked.assert_not_called()


def test_released_demo_publishes_before_its_broker_response(monkeypatch):
    from tests.test_mt5_demo_execution_provider import MT5DemoExecutionProviderTest, _FakeMT5
    from application import parallel_account_dispatch as dispatch
    mt5 = _FakeMT5()
    p = MT5DemoExecutionProviderTest()._provider(mt5)
    p._parallel_source_order = gold_order()
    monkeypatch.setenv('TRADERIA_WEEKLY_ROBOT_SCHEDULE_ENABLED', '0')
    monkeypatch.setattr(g, 'entry_rejection', lambda *a: None)
    def publish(provider, order):
        assert not mt5.requests
        assert order == p._parallel_source_order
        return 'shared-signal'
    published = Mock(side_effect=publish)
    monkeypatch.setattr(dispatch, 'publish', published)
    result = p._result_from_response(p._checked_order_send({'action': mt5.TRADE_ACTION_DEAL, 'symbol': 'XAUUSD'}))
    assert result.accepted
    published.assert_called_once()
    assert p._parallel_intent == 'shared-signal'


def test_periodic_without_candidates_updates_once_per_m5_and_never_sends(tmp_path, monkeypatch):
    guard = enabled_guard(tmp_path)
    now = BASE + 30*300
    rows = [bar(i) for i in range(30)]
    p = fake_provider(rows, now)
    p._gold_volatility_guard = guard
    p.submit_order = Mock(side_effect=AssertionError('No order'))
    p.mt5.order_send = Mock(side_effect=AssertionError('No order'))
    assert periodic_market(p, now=now)['state'] == 'READY'
    for offset in (10, 30, 90, 299):
        p.mt5.symbol_info_tick.return_value.time = now+offset
        assert periodic_market(p, now=now+offset)['state'] == 'READY'
    assert p.get_recent_candles.call_count == 1
    receipt_path = guard.state_path.with_name('gold_volatility_status.json')
    receipt = json.loads(receipt_path.read_text())
    assert receipt['periodic_checked_at'] == now+299
    assert receipt['checked_at'] == now
    assert receipt['last_closed_m5'] == now-300
    assert not guard.state_path.with_name('gold_volatility_rejected.sqlite3').exists()
    rows.append(bar(30, 100, 105, 99, 104))
    p.mt5.symbol_info_tick.return_value.time = now+300
    assert periodic_market(p, now=now+300)['state'] == 'PAUSED'
    assert p.get_recent_candles.call_count == 2
    # Catch up through all closed bars without candidates; release does not send.
    rows.extend([bar(31), bar(32)])
    p.mt5.symbol_info_tick.return_value.time = now+900
    assert periodic_market(p, now=now+900)['state'] == 'READY'
    assert guard.model.released_at == now+600
    p.submit_order.assert_not_called()
    p.mt5.order_send.assert_not_called()
    monkeypatch.setattr(g.time, 'time', lambda: now+900)
    monkeypatch.setattr(g.time, 'monotonic', lambda: now+900)
    assert guard.rejection(p, 'XAUUSD', datetime.fromtimestamp(now+600, timezone.utc).isoformat())
    # Restart preserves the latest closed bar and release, no replay/reset.
    p._gold_volatility_guard = g.GoldVolatilityGuard(guard.config_path, guard.state_path)
    assert periodic_market(p, now=now+901)['state'] == 'READY'
    assert p._gold_volatility_guard.model.released_at == now+600


def test_periodic_ignores_open_bar_then_retries_unavailable_closed_bar(tmp_path):
    guard = enabled_guard(tmp_path)
    now = BASE+30*300+150
    rows = [bar(i) for i in range(30)] + [bar(30, 100, 140, 99, 135)]
    p = fake_provider(rows, now)
    p._gold_volatility_guard = guard
    assert periodic_market(p, now=now)['state'] == 'READY'
    p.mt5.symbol_info_tick.return_value.time = now+150
    p.get_recent_candles.return_value = rows[:-1]
    assert periodic_market(p, now=now+150)['state'] == 'DATA_UNAVAILABLE'
    p.get_recent_candles.return_value = rows
    p.mt5.symbol_info_tick.return_value.time = now+160
    assert periodic_market(p, now=now+160)['state'] == 'PAUSED'


@pytest.mark.parametrize('mode', ['DEMO', 'REAL'])
def test_periodic_disabled_or_real_does_not_read_market_or_write(tmp_path, mode):
    p = fake_provider([], BASE)
    p.execution_account.mode = mode
    periodic_market(p, now=BASE)
    p.mt5.symbol_info_tick.assert_not_called()
    p.get_recent_candles.assert_not_called()
    assert list(tmp_path.iterdir()) == []


def test_periodic_persistence_failure_cannot_claim_ready(tmp_path, monkeypatch):
    guard = enabled_guard(tmp_path)
    now = BASE+30*300
    p = fake_provider([bar(i) for i in range(30)], now)
    p._gold_volatility_guard = guard
    original = g.write_json
    def fail_receipt(path, payload):
        if path.name == 'gold_volatility_status.json': raise OSError('disk')
        original(path, payload)
    monkeypatch.setattr(g, 'write_json', fail_receipt)
    assert periodic_market(p, now=now)['state'] == 'DATA_UNAVAILABLE'
    assert guard.next_market == 0


@pytest.mark.parametrize('early_risk_exit', [False, True])
def test_online_cycle_checks_without_candidate_after_risk_handling(early_risk_exit, monkeypatch):
    from application.dashboard_service import DashboardService
    events=[]
    service = SimpleNamespace(
        lab_operational_decision_cache={}, mt5_demo_robot_service=SimpleNamespace(enabled=True),
        _mt5_demo_execution_enabled=lambda: True, _enable_mt5_demo_provider=lambda: None,
        demo_robot_execution_service=SimpleNamespace(provider=SimpleNamespace()),
        _evaluate_model23_risk_gate=lambda *a: events.append('risk') or ('EXIT' if early_risk_exit else None),
        _mt5_model29_routing_enabled=lambda: False,
        _evaluate_model29_risk_gate=lambda *a: None,
        _evaluate_model24_risk_gate=lambda *a: None,
        _evaluate_model25_risk_gate=lambda *a: None,
        load_mt5_forex_signals=lambda **kw: None,
        run_demo_robot_for_all=lambda **kw: events.append('no_signal') or 'NO_SIGNAL')
    from application import model30_learning
    monkeypatch.setattr(model30_learning, 'enabled', lambda: False)
    monkeypatch.setattr(g, 'periodic_check', lambda provider: events.append('periodic'))
    result = DashboardService.run_online_demo_robot_cycle(service)
    assert result == ('EXIT' if early_risk_exit else 'NO_SIGNAL')
    assert events[-1] == 'periodic' and events[0] == 'risk'


def test_telemetry_exception_does_not_replace_risk_exit(monkeypatch):
    from application.dashboard_service import DashboardService
    from application import model30_learning
    service=SimpleNamespace(lab_operational_decision_cache={},
        mt5_demo_robot_service=SimpleNamespace(enabled=True),
        _mt5_demo_execution_enabled=lambda: True, _enable_mt5_demo_provider=lambda: None,
        demo_robot_execution_service=SimpleNamespace(provider=SimpleNamespace()),
        _evaluate_model23_risk_gate=lambda *a: 'EXIT', _mt5_model29_routing_enabled=lambda: False)
    monkeypatch.setattr(model30_learning, 'enabled', lambda: False)
    monkeypatch.setattr(g, 'periodic_check', Mock(side_effect=RuntimeError('telemetry')))
    assert DashboardService.run_online_demo_robot_cycle(service) == 'EXIT'
    assert service.gold_volatility_periodic_error == 'telemetry'
