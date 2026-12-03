from dataclasses import asdict
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock
import json

import pytest

from application import demo_gold_volatility as g
from application.supervisor_gold_volatility import evaluate
from tests.test_demo_gold_volatility import isolated_config, enabled_guard, fake_provider, bar, BASE


def setup_market(tmp_path):
    guard = enabled_guard(tmp_path)
    tick = BASE + 30*300 + 2
    rows = [bar(i) for i in range(30)]
    provider = fake_provider(rows, tick)
    provider._gold_volatility_guard = guard
    provider.get_gold_filter_boundaries = Mock(return_value=[bar(29), bar(30)])
    provider.mt5.order_send = Mock(side_effect=AssertionError('No orders'))
    return guard, provider, tick, rows


def cycle(provider, wall, mono):
    return g.periodic_check(provider, now=wall, monotonic_now=mono)


def begin(provider, tick, wall=BASE):
    assert cycle(provider, wall, 100)['state'] == 'DATA_UNAVAILABLE'
    provider.mt5.symbol_info_tick.return_value.time = tick+1
    return cycle(provider, wall+1, 101)


@pytest.mark.parametrize('wall_jump', [-86400, -3600, -35, 35, 3600, 86400])
def test_wall_clock_jump_cannot_change_filter_or_close_forming_bar(tmp_path, wall_jump):
    guard, p, tick, rows = setup_market(tmp_path)
    assert begin(p, tick)['state'] == 'READY'
    before = asdict(guard.model)
    p.mt5.symbol_info_tick.return_value.time = tick+2
    result = cycle(p, BASE+wall_jump, 102)
    assert result['state'] == 'READY' and result['error'] is None
    assert asdict(guard.model) == before
    assert result['quote']['age_seconds'] == 0
    assert p.get_recent_candles.call_count == 1
    receipt = json.loads(guard.state_path.with_name('gold_volatility_status.json').read_text())
    # Audit time can also jump; supervisor uses the elapsed counter, not civil time.
    verdict = evaluate(guard.config, receipt, panel_pid=receipt['pid'],
                       now=datetime.fromtimestamp(BASE-wall_jump, timezone.utc), monotonic_now=102)
    assert verdict['status'] == 'OK'
    p.mt5.order_send.assert_not_called()


def test_start_and_restart_need_tick_progress_even_if_history_looks_current(tmp_path):
    guard,p,tick,rows = setup_market(tmp_path)
    for mono in (100, 101, 130, 200):
        result = cycle(p, BASE, mono)
        assert result['state'] == 'DATA_UNAVAILABLE'
        assert 'Aguarda avanco' in result['error']
    p.get_recent_candles.assert_not_called()
    p.mt5.symbol_info_tick.return_value.time = tick+1
    assert cycle(p, BASE, 201)['state'] == 'READY'
    saved = asdict(guard.model)
    p._gold_volatility_guard = g.GoldVolatilityGuard(guard.config_path, guard.state_path)
    assert cycle(p, BASE, 202)['state'] == 'DATA_UNAVAILABLE'
    p.mt5.symbol_info_tick.return_value.time = tick+2
    assert cycle(p, BASE, 203)['state'] == 'READY'
    assert asdict(p._gold_volatility_guard.model) == saved


def test_frozen_and_regressing_ticks_stay_blocked_without_extra_candle_reads(tmp_path):
    guard,p,tick,rows = setup_market(tmp_path)
    assert begin(p,tick)['state'] == 'READY'
    assert cycle(p, BASE-1000, 132)['error'] == 'Tick MT5 sem avanco recente'
    assert p.get_recent_candles.call_count == 1
    p.mt5.symbol_info_tick.return_value.time = tick-1
    assert 'regrediu' in cycle(p, BASE+10000, 133)['error']
    p.mt5.symbol_info_tick.return_value.time = tick+2
    assert cycle(p, BASE+10000, 134)['state'] == 'READY'


def test_session_gap_uses_real_prior_candle_without_fabricating_missing_bars(tmp_path):
    guard,p,tick,rows = setup_market(tmp_path)
    assert begin(p,tick)['state'] == 'READY'
    # Trading resumes one hour later: previous native candle is still bar 29.
    p.mt5.symbol_info_tick.return_value.time = BASE+42*300+2
    p.get_gold_filter_boundaries.return_value = [bar(29),bar(42)]
    result = cycle(p, BASE-3600, 200)
    assert result['state'] == 'READY'
    assert result['last_closed_m5'] == bar(29)['time']
    assert result['expected_closed_m5'] == bar(29)['time']
    assert len(guard.model.bars) == 20
    p.mt5.symbol_info_tick.return_value.time = BASE+43*300+1
    p.get_gold_filter_boundaries.return_value = [bar(42),bar(43)]
    rows.append(bar(42,100,107,99,106))
    assert cycle(p, BASE+6000, 300)['state'] == 'PAUSED'


def test_tick_and_native_current_bar_must_agree(tmp_path):
    guard,p,tick,rows = setup_market(tmp_path)
    assert begin(p,tick)['state'] == 'READY'
    p.mt5.symbol_info_tick.return_value.time = BASE+31*300+1
    # Native feed failed to advance its current bar.
    result = cycle(p, BASE, 110)
    assert result['state'] == 'DATA_UNAVAILABLE'
    assert 'nao correspondem' in result['error']
    assert p.get_recent_candles.call_count == 1


def test_supervisor_does_not_call_a_stalled_receipt_healthy(tmp_path):
    guard,p,tick,rows = setup_market(tmp_path)
    assert begin(p,tick)['state'] == 'READY'
    receipt = json.loads(guard.state_path.with_name('gold_volatility_status.json').read_text())
    for mono in (132, 300, 10):
        result = evaluate(guard.config,receipt,panel_pid=receipt['pid'],
                          now=datetime.fromtimestamp(BASE,timezone.utc),monotonic_now=mono)
        assert result['status'] == 'PENDING'


def test_legacy_state_migrates_without_recomputing_or_changing_frozen_episode(tmp_path):
    guard,p,tick,rows = setup_market(tmp_path)
    assert begin(p,tick)['state'] == 'READY'
    guard.model.anchor = 4.25
    guard.model.triggered_at = BASE+10*300
    guard.model.released_at = BASE+20*300
    guard.model.touched = True
    guard._save(guard.model, guard.checkpoints, 7200, BASE)
    original = asdict(guard.model)
    p._gold_volatility_guard = g.GoldVolatilityGuard(guard.config_path, guard.state_path)
    cycle(p, BASE-35, 110)
    p.mt5.symbol_info_tick.return_value.time = tick+2
    assert cycle(p, BASE-35, 111)['state'] == 'READY'
    assert asdict(p._gold_volatility_guard.model) == original
    assert p._gold_volatility_guard.offset == 0
