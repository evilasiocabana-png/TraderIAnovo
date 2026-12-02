import json
from datetime import datetime, timezone, timedelta
import pytest
from application import real_equity_entry_gate as g
from tests.test_demo_real_follower import record


@pytest.fixture
def evidence(tmp_path, monkeypatch):
    monkeypatch.setattr(g,'OBSERVATION',tmp_path/'observation.json')
    monkeypatch.setattr(g,'CONFIG',tmp_path/'config.json')
    g._cache.clear()
    g.CONFIG.write_text(json.dumps({'login':1,'server':'Demo'}))
    data={'observed_at':datetime.now(timezone.utc).isoformat(),
          'payload':{'ok':True,'account':{'login':1,'server':'Demo','trade_mode':0},'rows':[],'open_positions':[]}}
    g.OBSERVATION.write_text(json.dumps(data))
    return data


def test_empty_channel_blocks(evidence):
    assert not g.evaluate(record())['allowed']


@pytest.mark.parametrize('kind',['missing','expired','future','wrong_account','bad_json','failed'])
def test_invalid_evidence_blocks(evidence,kind):
    if kind=='missing':g.OBSERVATION.unlink()
    elif kind=='bad_json':g.OBSERVATION.write_text('oops')
    else:
        if kind in ('expired','future'):
            evidence['observed_at']=(datetime.now(timezone.utc)+timedelta(seconds=100 if kind=='future' else -61)).isoformat()
        if kind=='wrong_account':evidence['payload']['account']['login']=2
        if kind=='failed':evidence['payload']['ok']=False
        g.OBSERVATION.write_text(json.dumps(evidence))
    assert not g.evaluate(record())['allowed']


@pytest.mark.parametrize('enabled',[True,False])
def test_uses_latched_m29_permission_and_source(evidence,monkeypatch,enabled):
    seen=[]
    monkeypatch.setattr(g,'reconciled_results',lambda payload,source,symbol: seen.append((source,symbol)) or [])
    monkeypatch.setattr(g,'channel_state',lambda rows:dict(m29_latch={'enabled':enabled},reference='hash',closed=10))
    r=record('MODELO_23_BASKET_ACCUMULATOR_SOURCE_M29')
    r['order']['plan_snapshot']['stop_management_parameters']['m23_m29_origin_source']='M18'
    assert g.evaluate(r)['allowed']==enabled
    assert seen==[(18,'USDJPY')]
    g.evaluate(r)
    assert len(seen)==1


def test_reinforcement_missing_origin_blocks(evidence):
    assert not g.evaluate(record('MODELO_23_BASKET_ACCUMULATOR_SOURCE_M29'))['allowed']


@pytest.mark.parametrize('source',[1,2,5,7,8,10,18,20])
def test_original_and_m29_share_the_same_source_permission(evidence,monkeypatch,source):
    seen=[]
    monkeypatch.setattr(g,'reconciled_results',lambda payload,origin,symbol:seen.append((origin,symbol)) or [])
    monkeypatch.setattr(g,'channel_state',lambda rows:dict(m29_latch={'enabled':True},reference='source-reference',closed=3))
    original=record(f'MODELO_23_BASKET_ACCUMULATOR_SOURCE_M{source}')
    reinforcement=record('MODELO_23_BASKET_ACCUMULATOR_SOURCE_M29')
    reinforcement['order']['plan_snapshot']['stop_management_parameters']['m23_m29_origin_source']=f'M{source}'
    assert g.evaluate(original)==g.evaluate(reinforcement)
    assert seen==[(source,'USDJPY')]


def test_permission_does_not_leak_across_source_or_symbol(evidence,monkeypatch):
    monkeypatch.setattr(g,'reconciled_results',lambda payload,source,symbol:(source,symbol))
    monkeypatch.setattr(g,'channel_state',lambda key:dict(m29_latch={'enabled':key==(8,'XAUUSD')},reference=str(key),closed=3))
    r=record('MODELO_23_BASKET_ACCUMULATOR_SOURCE_M8');r['order']['symbol']='XAUUSD'
    assert g.evaluate(r)['allowed']
    r['order']['symbol']='EURUSD';assert not g.evaluate(r)['allowed']
    r['order'].update(symbol='XAUUSD',operational_model='MODELO_23_BASKET_ACCUMULATOR_SOURCE_M10')
    assert not g.evaluate(r)['allowed']


def test_cached_permission_changes_after_new_demo_observation(evidence,monkeypatch):
    monkeypatch.setattr(g,'reconciled_results',lambda payload,source,symbol:payload['rows'])
    monkeypatch.setattr(g,'channel_state',lambda rows:dict(m29_latch={'enabled':not rows},reference=str(rows),closed=len(rows)))
    assert g.evaluate(record())['allowed']
    evidence['payload']['rows']=[{'lower_break':True}]
    g.OBSERVATION.write_text(json.dumps(evidence))
    assert not g.evaluate(record())['allowed']


def test_follower_enforces_actual_source_specific_gate(evidence,monkeypatch,tmp_path):
    from application import demo_real_follower as f
    from tests.test_demo_real_follower import provider
    follower=f.DemoRealFollower(tmp_path/'real.sqlite')
    records=[]
    for source in (8,10):
        for kind in ('original','reinforcement'):
            r=record(f'MODELO_23_BASKET_ACCUMULATOR_SOURCE_M{source if kind=="original" else 29}')
            r['attempt_id']=f'{source}-{kind}';r['order']['symbol']='XAUUSD'
            r['order']['plan_snapshot']['stop_management_parameters']['m23_m29_origin_source']=f'M{source}'
            records.append(r)
    monkeypatch.setattr(g,'reconciled_results',lambda payload,source,symbol:(source,symbol))
    monkeypatch.setattr(g,'channel_state',lambda key:dict(m29_latch={'enabled':key==(8,'XAUUSD')},reference=str(key),closed=3))
    monkeypatch.setattr(f,'equity_permission',g.evaluate)
    monkeypatch.setattr(f,'proof',lambda r:{})
    monkeypatch.setattr(f,'records',lambda:records)
    p=provider();follower.run(p)
    assert p.submit_order.call_count==2
    sent=[c.args[0] for c in p.submit_order.call_args_list]
    assert [o.quantity for o in sent]==[.01,.02]
    assert all(o.plan_snapshot['stop_management_parameters']['real_equity_gate']['source']=='M8' for o in sent)
    with follower.connect() as db:
        assert dict(db.execute('SELECT id,state FROM deliveries'))=={'8-original':'ACCEPTED','8-reinforcement':'ACCEPTED','10-original':'FILTERED','10-reinforcement':'FILTERED'}
