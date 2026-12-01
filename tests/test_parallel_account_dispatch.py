import json,sqlite3,threading,time
from dataclasses import asdict
from datetime import timedelta
from types import SimpleNamespace
import pytest
from application import parallel_account_dispatch as p
from application import demo_real_follower as f
from tests.test_demo_real_follower import record,provider


@pytest.fixture
def bus(tmp_path,monkeypatch):
    monkeypatch.setattr(p,'DB',tmp_path/'bus.sqlite')
    monkeypatch.setattr(p,'CONFIG',tmp_path/'config.json')
    monkeypatch.setattr(p,'PROJECT',tmp_path)
    (tmp_path/'.traderia/runtime').mkdir(parents=True)
    (tmp_path/'.traderia/runtime/supervisor_config.json').write_text(json.dumps({'login':1,'server':'Demo'}))
    p.CONFIG.write_text('{"enabled":true}')
    monkeypatch.setattr(p,'real_control_allows',lambda **k:True)
    p.install()
    demo=SimpleNamespace(execution_account=SimpleNamespace(mode='DEMO'),mt5=SimpleNamespace(account_info=lambda:SimpleNamespace(login=1,server='Demo',trade_mode=0)))
    return demo


def test_decision_available_before_demo_acceptance(bus):
    from domain.contracts.execution_order import ExecutionOrder
    key=p.publish(bus,ExecutionOrder(**record()['order']))
    rows=p.records();assert rows[0]['attempt_id']==key
    assert rows[0]['result']['ticket']==0
    assert p.verify(rows[0])=={}


def test_parallel_does_not_wait_for_demo_response(bus,tmp_path):
    from domain.contracts.execution_order import ExecutionOrder
    follower=f.DemoRealFollower(tmp_path/'real.sqlite')
    real=provider();demo_finished=threading.Event();sent=threading.Event()
    def send(order):
        assert not demo_finished.is_set()
        sent.set()
        return SimpleNamespace(accepted=True,status='ACCEPTED',ticket=9,message='ok')
    real.submit_order=send
    p.publish(bus,ExecutionOrder(**record()['order']))
    follower.run(real)
    assert sent.is_set()
    demo_finished.set()


@pytest.mark.parametrize('source', ['M1','M2','M5','M7','M8','M10','M18','M20','M29'])
def test_demo_validated_decision_has_no_second_real_equity_veto(bus,tmp_path,monkeypatch,source):
    from application import real_equity_entry_gate as legacy
    from domain.contracts.execution_order import ExecutionOrder
    def forbidden(_):
        raise AssertionError('Real must not recompute an extra equity permission')
    monkeypatch.setattr(legacy,'evaluate',forbidden)
    follower=f.DemoRealFollower(tmp_path/'real.sqlite')
    real=provider()
    r=record('MODELO_23_BASKET_ACCUMULATOR_SOURCE_'+source)
    r['order']['plan_snapshot']['stop_management_parameters'].update(
        m23_m29_origin_source='M18', real_equity_gate={'allowed':False},
        source_exit_model='SOURCE_EXIT', source_initial_stop=90, source_target=120)
    p.publish(bus,ExecutionOrder(**r['order']))
    follower.run(real)
    real.submit_order.assert_called_once()
    order=real.submit_order.call_args.args[0]
    params=order.plan_snapshot['stop_management_parameters']
    assert (order.side,order.stop,order.target)==('BUY',90,120)
    assert order.quantity==(.02 if source=='M29' else .01)
    assert params['real_entry_policy']==f.ENTRY_POLICY and params['real_additional_equity_filter'] is False
    assert 'real_equity_gate' not in params and params['source_exit_model']=='SOURCE_EXIT'
    real._demo_follow_context={'record':p.records()[0],'order':asdict(order)}
    assert f.validation_error(real,order) is None


def test_duplicate_decision_cannot_republish(bus):
    from domain.contracts.execution_order import ExecutionOrder
    order=ExecutionOrder(**record()['order']);p.publish(bus,order)
    with pytest.raises(sqlite3.IntegrityError):p.publish(bus,order)


def test_wrong_demo_identity_blocks(bus):
    from domain.contracts.execution_order import ExecutionOrder
    bus.mt5.account_info=lambda:SimpleNamespace(login=2,server='Demo',trade_mode=0)
    with pytest.raises(ValueError):p.publish(bus,ExecutionOrder(**record()['order']))


def test_expired_decision_is_not_sent(bus,tmp_path,monkeypatch):
    from domain.contracts.execution_order import ExecutionOrder
    follower=f.DemoRealFollower(tmp_path/'real.sqlite');real=provider()
    p.publish(bus,ExecutionOrder(**record()['order']))
    future=p.now()+timedelta(seconds=4)
    monkeypatch.setattr(p,'now',lambda:future)
    monkeypatch.setattr(f,'utcnow',lambda:future)
    follower.run(real);real.submit_order.assert_not_called()
    with follower.connect() as db:assert db.execute('SELECT state FROM deliveries').fetchone()[0]=='EXPIRED'


def test_tampered_order_rejected(bus):
    from domain.contracts.execution_order import ExecutionOrder
    p.publish(bus,ExecutionOrder(**record()['order']));r=p.records()[0];r['order']['stop']=1
    with pytest.raises(ValueError):p.verify(r)


def test_disabled_real_does_not_publish(bus,monkeypatch):
    from domain.contracts.execution_order import ExecutionOrder
    monkeypatch.setattr(p,'real_control_allows',lambda **k:False)
    assert p.publish(bus,ExecutionOrder(**record()['order'])) is None
    assert p.records()==[]
