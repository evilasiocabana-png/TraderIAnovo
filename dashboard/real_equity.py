"""Companion Real charts: read-only, cached, clearly distinct from Demo curves."""
import json
import subprocess
import sys
import streamlit as st
from application.real_account_equity import realized, select
from core.dual_mt5 import PROJECT


@st.cache_data(ttl=60, show_spinner=False)
def real_history():
    code='import json; from application.real_account_equity import read_native; print(json.dumps(read_native()))'
    p=subprocess.run([sys.executable,'-c',code],cwd=PROJECT,capture_output=True,text=True,encoding='utf-8',
                     timeout=15,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if p.returncode:
        raise RuntimeError('Nao foi possivel consultar o historico Real agora')
    payload=json.loads(p.stdout.strip().splitlines()[-1])
    return realized(payload),payload['observed_at']


def render_real_equity(*, source=None, own_model=False, symbol=None, model_filter=None, scope=None):
    st.markdown('##### Conta Real — curva patrimonial realizada')
    st.caption('Historico completo da conta Real, separado da Demo. Resultado liquido acumulado em USD, base zero, com comissao, swap e taxas. Posicoes abertas e depositos nao entram nesta curva; ela nao altera o filtro de entrada.')
    try:
        rows,observed=real_history()
        rows=select(rows,source,own_model,symbol,model_filter)
        if scope=='M7':
            rows=[r for r in rows if r.get('origin_source')=='M7']
            st.caption('Contribuicao M7 identificada no registro original Real; metadados ausentes nao sao inferidos.')
        elif scope=='Recuperado - filtro nao registrado':
            rows=[r for r in rows if not r.get('recorded_filter')]
    except (RuntimeError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired,OSError):
        st.warning('Historico Real indisponivel nesta consulta. Isso nao significa resultado zero; a curva Demo permanece separada.')
        return
    st.caption('Leitura Real: '+observed+' | Atualizacao da consulta: ate 60 segundos.')
    if not rows:
        st.info('Ainda nao ha operacoes encerradas na conta Real para este modelo/ativo. O grafico aparecera apos o primeiro encerramento confirmado.')
        return
    points=[];total=0
    for i,r in enumerate(rows,1):
        total=round(total+r['net'],2)
        points.append({'Operacao':i,'Patrimonio realizado':total,'Resultado':r['net'],'Encerramento':r['time'],'Ativo':r['symbol']})
    cols=st.columns(2);cols[0].metric('Resultado liquido Real',f'US$ {total:+.2f}');cols[1].metric('Encerramentos Real',len(rows))
    st.vega_lite_chart(points,{'mark':{'type':'line','point':True,'color':'#8b5cf6'},'encoding':{
        'x':{'field':'Operacao','type':'quantitative','axis':{'tickMinStep':1}},
        'y':{'field':'Patrimonio realizado','type':'quantitative','title':'Resultado liquido Real (USD)'},
        'tooltip':[{'field':k} for k in ['Encerramento','Ativo','Resultado','Patrimonio realizado']]}},use_container_width=True,height=240)
