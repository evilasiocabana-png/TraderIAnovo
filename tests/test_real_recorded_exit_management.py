"""Recorded Real positions retain their source exits without new entry signals."""
from types import SimpleNamespace, MethodType
from unittest.mock import Mock

import pytest

from application.dashboard_service import DashboardService
from application.model8_xau_m5_sma_rsi_reentry import Model8ExitDecision
from tests.test_position_manager_service import _FakePositionProvider, _position


@pytest.mark.parametrize('trigger', ['RSI', 'SMA', 'HOLD'])
@pytest.mark.parametrize('assisted', [True, False])
def test_recorded_m18_without_tp_uses_source_exit(tmp_path, monkeypatch, trigger, assisted):
    monkeypatch.chdir(tmp_path)
    provider = _FakePositionProvider(
        _position('XAUUSD', 'SELL', 3632, 3638, 0, volume=.01, ticket=123), 3630)
    provider.list_open_positions = lambda: [provider.position]
    record = dict(accepted=True, ticket=123, symbol='XAUUSD', side='SELL',
                  entry_price=3632, stop=3638, target=0,
                  operational_model='MODELO_23_BASKET_ACCUMULATOR_SOURCE_M18',
                  exit_policy='M23_FULL_EXIT_1000_ONLY', plan_snapshot={
                      'timeframe': 'M5', 'status': 'PLANO_VALIDO',
                      'stop_management_parameters': {
                          'source_operational_model': 'MODELO_18_XAU_M5_SMA_RSI_REENTRY_TP75',
                          'source_stop_management': 'M18_STRUCTURAL_TARGET_RSI50_FULL_EXIT',
                          'active_entry_order_type': 'MARKET'}})
    service = SimpleNamespace(
        demo_robot_execution_service=provider,
        _mt5_demo_execution_enabled=lambda: True,
        _enable_mt5_demo_provider=lambda: None,
        _dynamic_exit_demo_sl_assisted_enabled=lambda: assisted,
        _iter_mt5_demo_execution_jsonl_reverse=lambda: iter([record]),
        _int_or_none=lambda value: int(value) if value is not None else None)
    for name in ('_position_manager_signal_from_execution_record',
                 '_position_manager_plans_from_open_execution_records'):
        setattr(service, name, MethodType(getattr(DashboardService, name), service))
    decision = Model8ExitDecision(
        action='HOLD_POSITION' if trigger == 'HOLD' else 'FULL_EXIT',
        status='M8_' + trigger, reason='source ' + trigger, extreme_armed=False,
        rsi14=35, previous_rsi14=29, sma20=3631, sma50=3630,
        closed_candle_time='2026-11-30T20:00:00+00:00')
    evaluator = Mock(return_value=decision)
    monkeypatch.setattr('application.position_manager_service.evaluate_model8_exit', evaluator)
    plans = service._position_manager_plans_from_open_execution_records()
    assert plans[0].operational_model == record['plan_snapshot']['stop_management_parameters']['source_operational_model']
    results = DashboardService.manage_mt5_open_execution_positions(service)
    assert len(results) == 1
    evaluator.assert_called_once()
    assert provider.close_calls == int(assisted and trigger != 'HOLD')
    assert provider.submit_order_calls == 0
    assert provider.target_modify_calls == 0


def test_all_recorded_plans_are_managed_not_only_m18(monkeypatch):
    plans = [object(), object(), object()]
    service = SimpleNamespace(
        _mt5_demo_execution_enabled=lambda: True,
        _enable_mt5_demo_provider=lambda: None,
        _position_manager_plans_from_open_execution_records=lambda: plans,
        _dynamic_exit_demo_sl_assisted_enabled=lambda: True,
        demo_robot_execution_service=object())
    manager = Mock()
    monkeypatch.setattr('application.dashboard_service.PositionManagerService', Mock(return_value=manager))
    DashboardService.manage_mt5_open_execution_positions(service)
    manager.manage_plans.assert_called_once_with(plans)


def test_management_failure_prevents_new_entries(monkeypatch):
    from scripts import run_additional_real as worker
    from tests.test_mt5_real_execution_account import MT5RealAccountTest
    mt5, _, _ = MT5RealAccountTest().real()
    service = Mock()
    service._evaluate_model23_risk_gate.return_value = None
    service._evaluate_model29_risk_gate.return_value = None
    service.manage_mt5_open_execution_positions.side_effect = RuntimeError('management unavailable')
    monkeypatch.setattr('core.mt5_execution_account.MT5ExecutionAccount.rejection', lambda *a: None)
    monkeypatch.setattr(worker, 'real_control_allows', lambda **k: True)
    monkeypatch.setattr(worker, 'synchronize_inputs', lambda: None)
    monkeypatch.setattr(worker, 'apply_models', lambda s: None)
    monkeypatch.setattr(worker, 'read_json', lambda p: {'online': True})
    monkeypatch.setenv('TRADERIA_WEEKLY_ROBOT_SCHEDULE_ENABLED', '0')
    with pytest.raises(RuntimeError, match='management unavailable'):
        worker.cycle(service, mt5)
    service._demo_real_follower.run.assert_not_called()


def test_real_status_reports_demo_policy_without_extra_equity_gate(monkeypatch):
    from scripts import run_additional_real as worker
    from application.demo_real_follower import ENTRY_POLICY
    from tests.test_mt5_real_execution_account import MT5RealAccountTest
    mt5, _, _ = MT5RealAccountTest().real()
    service=Mock()
    service._evaluate_model23_risk_gate.return_value=None
    service._evaluate_model29_risk_gate.return_value=None
    service._demo_real_follower.run.return_value={'status':'FOLLOW_WAITING_DEMO'}
    monkeypatch.setattr('core.mt5_execution_account.MT5ExecutionAccount.rejection',lambda *a:None)
    monkeypatch.setattr(worker,'real_control_allows',lambda **k:True)
    monkeypatch.setattr(worker,'synchronize_inputs',lambda:None)
    monkeypatch.setattr(worker,'apply_models',lambda s:None)
    monkeypatch.setattr(worker,'read_json',lambda p:{'online':True})
    monkeypatch.setenv('TRADERIA_WEEKLY_ROBOT_SCHEDULE_ENABLED','0')
    monkeypatch.setenv('TRADERIA_REAL_TP_ONE_TICK','1')
    result=worker.cycle(service,mt5)
    assert result['real_entry_policy']==ENTRY_POLICY
    assert result['real_equity_entry_filter']=='DEMO_M29_PERMISSION_REQUIRED'
    assert result['real_tp_one_tick'] is True
    assert result['source_exit_management']=='RECORDED_SOURCE_EXITS_V1'
    service.manage_mt5_open_execution_positions.assert_called_once()
