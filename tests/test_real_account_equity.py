import copy
import pytest
from application.real_account_equity import realized,select
from core.dual_mt5 import REAL_LOGIN,REAL_SERVER


def payload():
    entry=dict(ticket=1,position_id=10,type=0,entry=0,volume=.01,symbol='USDJPY',comment='TraderIA M23 S5 Txx',time=100,profit=0,commission=-.1,swap=0,fee=0)
    close=dict(entry,ticket=2,entry=1,time=200,profit=5,commission=-.1,swap=-.2,fee=-.05)
    return dict(account=dict(login=int(REAL_LOGIN),server=REAL_SERVER,trade_mode=2),deals=[entry,close],positions=[])


def test_net_includes_costs_once_and_deduplicates():
    p=payload();p['deals']+=copy.deepcopy(p['deals']);r=realized(p)
    assert len(r)==1 and r[0]['net']==4.55 and r[0]['source']=='M5'


def test_open_and_partial_not_realized():
    p=payload();p['positions']=[dict(ticket=10,identifier=10)];assert realized(p)==[]
    p['positions']=[];p['deals'][1]['volume']=.005;assert realized(p)==[]


def test_demo_never_accepted():
    p=payload();p['account']['trade_mode']=0
    with pytest.raises(ValueError):realized(p)


def test_sources_and_assets_isolated():
    rows=realized(payload())
    assert select(rows,'M5',False,'USDJPY')==rows
    assert select(rows,'M5',True)==[]
    assert select(rows,'M5',False,'EURJPY')==[]
    assert select(rows,model_filter='M23 + M29')==rows
    assert select(rows,model_filter='MODELO 2')==[]


def test_real_empty_is_explicit_in_ui():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_string("""
from unittest.mock import patch
from dashboard.real_equity import render_real_equity
with patch('dashboard.real_equity.real_history',return_value=([], 'hoje')):
    render_real_equity(source='M5',symbol='USDJPY')
""").run()
    assert not app.exception
    assert any('Ainda nao ha operacoes encerradas' in x.value for x in app.info)


def test_real_unavailable_not_shown_as_zero():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_string("""
from unittest.mock import patch
from dashboard.real_equity import render_real_equity
with patch('dashboard.real_equity.real_history',side_effect=RuntimeError('offline')):
    render_real_equity(model_filter='TODOS')
""").run()
    assert not app.exception
    assert any('nao significa resultado zero' in x.value for x in app.warning)


def test_populated_chart_renders():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_string("""
from unittest.mock import patch
from dashboard.real_equity import render_real_equity
rows=[dict(model='M23',source='M5',symbol='USDJPY',net=4.55,time='hoje')]
with patch('dashboard.real_equity.real_history',return_value=(rows,'hoje')):
    render_real_equity(source='M5',symbol='USDJPY')
""").run()
    assert not app.exception
    assert app.metric[0].value=='US$ +4.55'
