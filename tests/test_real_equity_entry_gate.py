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
            evidence['observed_at']=(datetime.now(timezone.utc)+timedelta(seconds=100 if kind=='future' else -181)).isoformat()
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
