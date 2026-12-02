import json
from dataclasses import asdict
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from application import demo_real_follower as f
from domain.contracts.execution_order import ExecutionOrder
from domain.contracts.execution_result import ExecutionResult


@pytest.fixture(autouse=True)
def permitted_demo_source(monkeypatch):
    monkeypatch.setattr(f, 'equity_permission', lambda r: dict(
        allowed=True,version='test',source='M5',symbol=r['order']['symbol'],
        reference='demo-curve',reason='Demo M29 allowed'))


def record(model="MODELO_23_BASKET_ACCUMULATOR_SOURCE_M5"):
    order=ExecutionOrder("BUY",.1,100,90,120,symbol="USDJPY",operational_model=model,plan_identity="fresh",plan_snapshot={"stop_management_parameters":{"reinforcement_reference":"demo-curve"}})
    return dict(attempt_id="one",timestamp=f.utcnow().isoformat(),order=asdict(order),result=dict(accepted=True,ticket=10))


def provider():
    return SimpleNamespace(magic=1,_order_comment=lambda o:"TraderIA M23 S5 Tunique",submit_order=Mock(return_value=ExecutionResult(True,"ACCEPTED","ok",ticket=20)),mt5=SimpleNamespace(positions_get=lambda:[],orders_get=lambda:[],history_orders_get=lambda *a:[]))


def setup(tmp_path,monkeypatch):
    follower=f.DemoRealFollower(tmp_path/"state.sqlite")
    r=record();monkeypatch.setattr(f,"records",lambda:[r]);monkeypatch.setattr(f,"proof",lambda *a: {})
    return follower,r,provider()


def test_sizes_and_immutable_source():
    r=record();o=f.make_order(r)
    assert o.quantity==.01 and o.plan_snapshot['stop_management_parameters']['full_exit_usd']==100
    assert r['order']['quantity']==.1
    r=record("MODELO_23_BASKET_ACCUMULATOR_SOURCE_M29")
    assert f.make_order(r).quantity==.02
    assert f.make_order(r).plan_snapshot['stop_management_parameters']['reinforcement_reference']=='demo-curve'


def test_no_replay_on_restart(tmp_path,monkeypatch):
    x,r,p=setup(tmp_path,monkeypatch);x.run(p);f.DemoRealFollower(x.path).run(p)
    assert p.submit_order.call_count==1


def test_previously_filtered_entries_are_not_replayed_after_removing_gate(tmp_path, monkeypatch):
    x, r, p = setup(tmp_path, monkeypatch)
    with x.connect() as db:
        db.execute('INSERT INTO deliveries VALUES (?,?,?,?,?,?,?,?)',
                   (r['attempt_id'],10,'FILTERED',None,'','USDJPY',f.utcnow().isoformat(),'old equity denial'))
    f.DemoRealFollower(x.path).run(p)
    p.submit_order.assert_not_called()
    with x.connect() as db:
        assert db.execute('SELECT state FROM deliveries').fetchone()[0] == 'FILTERED'


def test_provider_rechecks_decision_proof_before_equity_permission(monkeypatch):
    p=provider();r=record();o=f.make_order(r)
    p._demo_follow_context={'record':r,'order':asdict(o)}
    def expired(_): raise ValueError('Decisao paralela vencida')
    monkeypatch.setattr(f,'proof',expired)
    assert 'Decisao paralela vencida' in f.validation_error(p,o)


def test_old_entries_not_copied(tmp_path,monkeypatch):
    x,r,p=setup(tmp_path,monkeypatch);r['timestamp']=(f.utcnow()-timedelta(hours=1)).isoformat();x.run(p)
    p.submit_order.assert_not_called()


def test_uncertain_blocks_new_attempts(tmp_path,monkeypatch):
    x,r,p=setup(tmp_path,monkeypatch);p.submit_order.side_effect=RuntimeError('lost response')
    with pytest.raises(RuntimeError):x.run(p)
    r['attempt_id']='two'
    assert f.DemoRealFollower(x.path).run(p)['status']=='FOLLOW_UNCERTAIN'
    assert p.submit_order.call_count==1


def test_uncertain_reconciles_without_resending(tmp_path,monkeypatch):
    x,r,p=setup(tmp_path,monkeypatch);p.submit_order.side_effect=RuntimeError('lost response')
    with pytest.raises(RuntimeError):x.run(p)
    p.mt5.positions_get=lambda:[SimpleNamespace(comment='TraderIA M23 S5 Tunique',symbol='USDJPY',magic=1,ticket=20)]
    x.run(p);assert p.submit_order.call_count==1


def test_known_rejection_not_retried(tmp_path,monkeypatch):
    x,r,p=setup(tmp_path,monkeypatch);p.submit_order.return_value=ExecutionResult(False,'REJECTED','margin')
    x.run(p);x.run(p);assert p.submit_order.call_count==1


def test_missing_evidence_no_send(tmp_path,monkeypatch):
    x,r,p=setup(tmp_path,monkeypatch)
    def missing(*a):raise ValueError('no source position')
    monkeypatch.setattr(f,'proof',missing);x.run(p);p.submit_order.assert_not_called()


def test_pair_mapping():
    r=record();r['order']['plan_snapshot']['stop_management_parameters']['m23_m29_pair_original_ticket']='10'
    with pytest.raises(ValueError):f.make_order(r)
    assert f.make_order(r,20).plan_snapshot['stop_management_parameters']['m23_m29_pair_original_ticket']=='20'


def test_context_cannot_be_forged_by_plan(monkeypatch):
    p=provider();r=record();o=f.make_order(r)
    assert f.validation_error(p,o)
    p._demo_follow_context={'record':r,'order':asdict(o)}
    monkeypatch.setattr(f,'proof',lambda r: {})
    assert f.validation_error(p,o) is None
    assert f.validation_error(p,ExecutionOrder('SELL',.01,100,90,120))


@pytest.mark.parametrize('failure',['identity','stale','closed','partial'])
def test_source_proof_fail_closed(monkeypatch,failure):
    r=record();snapshot={'observed_at':f.utcnow().isoformat(),'payload':{'ok':True,'account':{'login':1,'server':'Demo','trade_mode':0},'open_positions':[{'ticket':10,'symbol':'USDJPY','type':0,'volume':.1}],'rows':[{'order':10,'entry':0,'symbol':'USDJPY','type':0,'volume':.1}]}}
    if failure=='identity':snapshot['payload']['account']['login']=2
    if failure=='stale':snapshot['observed_at']=(f.utcnow()-timedelta(minutes=5)).isoformat()
    if failure=='closed':snapshot['payload']['open_positions']=[]
    if failure=='partial':snapshot['payload']['rows'][0]['volume']=.05
    monkeypatch.setattr(f,'load',lambda p: {'login':1,'server':'Demo'} if 'config' in str(p) else snapshot)
    with pytest.raises(ValueError):f.proof(r)


def test_source_proof_confirmed(monkeypatch):
    r=record();s={'observed_at':f.utcnow().isoformat(),'payload':{'ok':True,'account':{'login':1,'server':'Demo','trade_mode':0},'open_positions':[{'ticket':10,'symbol':'USDJPY','type':0,'volume':.1}],'rows':[{'order':10,'entry':0,'symbol':'USDJPY','type':0,'volume':.1}]}}
    monkeypatch.setattr(f,'load',lambda p:{'login':1,'server':'Demo'} if 'config' in str(p) else s)
    assert f.proof(r)['ticket']==10


def test_real_m29_uses_demo_receipt_not_real_equity(monkeypatch):
    from application import source_channel_gate as gate
    monkeypatch.setenv('TRADERIA_EXECUTION_ACCOUNT_MODE','REAL')
    r=record('MODELO_23_BASKET_ACCUMULATOR_SOURCE_M29')
    r['order']['plan_snapshot']['stop_management_parameters'].update(reinforcement_policy=gate.POLICY,reinforcement_filter_version=gate.M29_VERSION,reinforcement_source=5,m23_m29_origin_source='M5',reinforcement_original_direction='BUY')
    o=f.make_order(r);p=provider();p.execution_account=SimpleNamespace(mode='REAL')
    assert gate.order_error(p,o)
    p._demo_follow_context={'record':r,'order':asdict(o)}
    monkeypatch.setattr(f,'proof',lambda r:{})
    def forbidden(*a,**kw):raise AssertionError('Real must not calculate its own equity channel')
    monkeypatch.setattr(gate,'reference_state',forbidden)
    assert gate.order_error(p,o) is None


def test_inconclusive_result_stops_batch(tmp_path,monkeypatch):
    x,r,p=setup(tmp_path,monkeypatch)
    p.submit_order.return_value=ExecutionResult(False,'ERROR','unknown')
    assert x.run(p)['status']=='FOLLOW_UNCERTAIN'
    assert x.run(p)['status']=='FOLLOW_UNCERTAIN'
    assert p.submit_order.call_count==1


@pytest.mark.parametrize('source',['M8','M29'])
def test_denied_permission_filters_original_and_reinforcement_without_replay(tmp_path,monkeypatch,source):
    x,r,p=setup(tmp_path,monkeypatch)
    r['order']['operational_model']='MODELO_23_BASKET_ACCUMULATOR_SOURCE_'+source
    monkeypatch.setattr(f,'equity_permission',lambda r:dict(allowed=False,reason='M8 blocked'))
    x.run(p);p.submit_order.assert_not_called()
    with x.connect() as db:assert db.execute('SELECT state FROM deliveries').fetchone()[0]=='FILTERED'
    monkeypatch.setattr(f,'equity_permission',lambda r:dict(allowed=True,reference='new'))
    x.run(p);p.submit_order.assert_not_called()


@pytest.mark.parametrize('change',['denied','reference','source','symbol'])
def test_provider_rechecks_permission_at_submission(monkeypatch,change):
    r=record();p=provider();o=f.make_order(r)
    p._demo_follow_context={'record':r,'order':asdict(o)}
    monkeypatch.setattr(f,'proof',lambda r:{})
    gate=dict(o.plan_snapshot['stop_management_parameters']['real_equity_gate'])
    if change=='denied':gate.update(allowed=False,reason='lower break')
    else:gate[change]='different'
    monkeypatch.setattr(f,'equity_permission',lambda r:gate)
    assert f.validation_error(p,o)
