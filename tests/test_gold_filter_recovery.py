from dataclasses import asdict
from types import SimpleNamespace
from unittest.mock import Mock
import json
import pytest
from application import demo_gold_volatility as g
from tests.test_demo_gold_volatility import isolated_config, enabled_guard, fake_provider, bar, BASE, refresh_market, periodic_market


def fixture_guard(tmp_path):
    guard=enabled_guard(tmp_path)
    rows=[bar(i) for i in range(30)]
    rows[-1]=bar(29,100,101,99,100.8)
    now=BASE+30*300
    p=fake_provider(rows,now)
    p._gold_volatility_guard=guard
    refresh_market(guard, p,now=now)
    return guard,p,rows,now


def test_legacy_close_repaired_immediately_without_resetting_anchor_or_journal(tmp_path):
    guard,p,rows,now=fixture_guard(tmp_path)
    guard.model.anchor=1.8;guard.model.triggered_at=BASE+10*300
    guard.model.released_at=BASE+20*300;guard.model.touched=True
    guard._save(guard.model,[],0,now)
    guard=g.GoldVolatilityGuard(guard.config_path,guard.state_path)
    p._gold_volatility_guard=guard
    journal=guard.state_path.with_name('gold_volatility_rejected.sqlite3')
    journal.write_bytes(b'preserve rejected signal journal')
    rows[-1]=bar(29,100,101,99,100.4)
    rows.append(bar(30));p.mt5.symbol_info_tick.return_value.time=now+300
    reader=Mock(return_value=rows);p.get_gold_filter_candles=reader
    result=periodic_market(p,now=now+300)
    assert result['error'] is None and result['recovery']['status']=='CONFIRMED'
    assert result['recovery']['attempted_at']==now+300
    assert result['recovery']['changed_bars']==1
    assert reader.call_count==2 and reader.call_args.kwargs['fresh'] is True
    assert guard.model.anchor==1.8 and guard.model.released_at==BASE+20*300
    assert guard.model.bars[-2]['close']==100.4
    assert journal.read_bytes()==b'preserve rejected signal journal'
    assert result['last_closed_m5']==now
    history=guard.state_path.with_name('gold_volatility_recovery.jsonl').read_text().splitlines()
    assert [json.loads(line)['status'] for line in history]==['ATTEMPTED','CONFIRMED']


@pytest.mark.parametrize('old_close,new_close', [
    (100.8,99.2),(100.8,100),(99.2,100.8),(99.2,100),(100,100.8),(100,99.2)
])
def test_legacy_repair_rejects_every_direction_class_change(tmp_path, old_close, new_close):
    guard = enabled_guard(tmp_path)
    guard.config = g.read_config(guard.config_path)
    rows = [bar(i) for i in range(30)]
    rows[-1] = bar(29,100,101,99,old_close)
    model = g.ChannelPause()
    for row in rows: model.advance(row)
    model.active = True; model.anchor = 2; model.triggered_at = BASE + 10*300
    guard._save(model,[],0,BASE+30*300)
    saved = guard.state_path.read_bytes()
    before = asdict(guard.model)
    revised = rows[:-1] + [bar(29,100,101,99,new_close)]
    with pytest.raises(g.CandleDataError, match='checkpoint anterior indisponivel'):
        guard._advance_window(revised,repair=True)
    assert asdict(guard.model) == before
    assert guard.state_path.read_bytes() == saved


def test_legacy_downside_close_revision_with_same_direction_remains_repairable(tmp_path):
    guard = enabled_guard(tmp_path)
    guard.config = g.read_config(guard.config_path)
    rows = [bar(i) for i in range(30)] + [bar(30,105,105,99,100)]
    model = g.ChannelPause()
    for row in rows: model.advance(row)
    guard._save(model,[],0,BASE+31*300)
    revised = rows[:-1] + [bar(30,105,105,99,100.4)]
    repaired, _ = guard._advance_window(revised,repair=True)
    assert repaired.active and repaired.anchor == model.anchor
    assert repaired.triggered_at == model.triggered_at
    assert repaired.bars[-1]['close'] == 100.4


def test_checkpoint_replays_only_changed_tail_and_matches_causal_replay(tmp_path):
    guard,p,rows,now=fixture_guard(tmp_path)
    rows[-1]=bar(29,100,102,99,100.8)
    rows.append(bar(30));p.mt5.symbol_info_tick.return_value.time=now+300
    p.get_gold_filter_candles=Mock(return_value=rows)
    result=periodic_market(p,now=now+300)
    reference=g.ChannelPause()
    for row in rows:reference.advance(row)
    assert result['error'] is None
    assert asdict(guard.model)==asdict(reference)
    assert result['recovery']['bars_recomputed']==2
    assert len(guard.checkpoints)<=3


def test_fresh_retry_replaces_bad_cached_read_in_same_call(tmp_path):
    guard,p,rows,now=fixture_guard(tmp_path)
    good=rows+[bar(30)]
    p.mt5.symbol_info_tick.return_value.time=now+300
    p.get_gold_filter_candles=Mock(side_effect=[rows,good])
    assert periodic_market(p,now=now+300)['recovery']['status']=='CONFIRMED'
    assert guard.model.bars[-1]['time']==now


def test_failure_backoff_survives_restart_and_does_not_clear_state(tmp_path):
    guard,p,rows,now=fixture_guard(tmp_path)
    original=guard.state_path.read_bytes()
    p.mt5.symbol_info_tick.return_value.time=now+300
    p.get_gold_filter_candles=Mock(return_value=[])
    assert periodic_market(p,now=now+300)['recovery']['status']=='FAILED'
    assert guard.state_path.read_bytes()==original
    assert p.get_gold_filter_candles.call_count==2
    fresh=g.GoldVolatilityGuard(guard.config_path,guard.state_path)
    p._gold_volatility_guard=fresh
    p.mt5.symbol_info_tick.return_value.time=now+310
    assert periodic_market(p,now=now+310)['state']=='DATA_UNAVAILABLE'
    assert p.get_gold_filter_candles.call_count==3  # no immediate second repair
    p.mt5.symbol_info_tick.return_value.time=now+600
    periodic_market(p,now=now+600)
    assert p.get_gold_filter_candles.call_count==5


@pytest.mark.parametrize('problem',['old_revision','changed_anchor','wrong_account','write_failure'])
def test_unproven_repair_stays_blocked(tmp_path,monkeypatch,problem):
    guard,p,rows,now=fixture_guard(tmp_path)
    if problem=='old_revision':rows[10]=bar(10,100,110,99,100)
    elif problem=='changed_anchor':
        guard.model.anchor=9;guard.model.triggered_at=BASE+29*300
        rows[-1]=bar(29,100,102,99,100.8)
    elif problem=='wrong_account':p.mt5.account_info=lambda:SimpleNamespace(login=9,server='wrong',trade_mode=0)
    elif problem=='write_failure':
        rows[-1]=bar(29,100,102,99,100.8)
        monkeypatch.setattr(g,'write_json',Mock(side_effect=OSError('disk')))
    p.mt5.symbol_info_tick.return_value.time=now+300
    rows.append(bar(30));p.get_gold_filter_candles=Mock(return_value=rows)
    assert periodic_market(p,now=now+300)['state']=='DATA_UNAVAILABLE'
    assert guard.error
    if problem=='wrong_account':p.get_gold_filter_candles.assert_not_called()


def test_normal_update_uses_one_read_and_preserves_repair_history(tmp_path):
    guard,p,rows,now=fixture_guard(tmp_path)
    rows.append(bar(30));p.mt5.symbol_info_tick.return_value.time=now+300
    p.get_gold_filter_candles=Mock(return_value=rows)
    assert periodic_market(p,now=now+300)['state']=='READY'
    assert p.get_gold_filter_candles.call_count==1
    assert not guard.state_path.with_name('gold_volatility_recovery.json').exists()


def test_provider_closed_read_starts_after_forming_candle(monkeypatch):
    from infrastructure.execution.mt5_demo_execution_provider import MT5DemoExecutionProvider
    native=SimpleNamespace(TIMEFRAME_M5=5,copy_rates_from_pos=Mock(return_value=[bar(0)]))
    p=MT5DemoExecutionProvider(mt5=native)
    monkeypatch.setenv('TRADERIA_MT5_EXECUTION_READ_EXTERNAL_PROCESS_ENABLED','0')
    assert p.get_gold_filter_candles(30)==[bar(0)]
    native.copy_rates_from_pos.assert_called_once_with('XAUUSD',5,1,30)


def test_provider_filter_read_has_short_deadline_and_fresh_flag(monkeypatch):
    from infrastructure.execution.mt5_demo_execution_provider import MT5DemoExecutionProvider
    native=SimpleNamespace(account_info=lambda:SimpleNamespace(login=1,server='Demo'))
    p=MT5DemoExecutionProvider(mt5=native)
    monkeypatch.setenv('TRADERIA_MT5_EXECUTION_READ_EXTERNAL_PROCESS_ENABLED','1')
    read=Mock(return_value={'ok':True,'rows':[bar(0)]})
    monkeypatch.setattr(p,'_external_mt5_read',read)
    p.get_gold_filter_candles(30,fresh=True)
    assert read.call_args.kwargs['_fresh'] is True
    assert read.call_args.kwargs['closed_only'] is True
    assert read.call_args.kwargs['_timeout_seconds']==2
    assert read.call_args.kwargs['expected_login']==1


def test_transient_missing_closed_bar_recovers_on_next_valid_cycle(tmp_path):
    guard,p,rows,now=fixture_guard(tmp_path)
    p.mt5.symbol_info_tick.return_value.time=now+300
    p.get_gold_filter_candles=Mock(return_value=rows)
    assert periodic_market(p,now=now+300)['recovery']['status']=='FAILED'
    rows.append(bar(30));p.mt5.symbol_info_tick.return_value.time=now+310
    result=periodic_market(p,now=now+310)
    assert result['error'] is None and result['recovery']['status']=='CONFIRMED'
    assert result['recovery']['confirmation']=='NEXT_VALID_READ'
