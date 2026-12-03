"""Shared Demo decision control: never launches or restarts any process."""
from datetime import datetime, timezone
import streamlit as st
from application.demo_gold_volatility import VERSION, STATUS, TRIGGER_RULE, read_config, set_enabled
from core.dual_mt5 import read_json


def render_gold_volatility_controls():
    st.markdown('##### Filtro de volatilidade — ouro na Demo e na Real')
    try:
        config = read_config()
    except (OSError, ValueError) as exc:
        st.error(f'Configuracao indisponivel: {exc}')
        return
    with st.form('demo_gold_volatility_form'):
        enabled = st.checkbox('Filtrar novas entradas de XAUUSD na Demo antes de enviar para as duas contas',
                              value=config['enabled'], key='demo_gold_volatility_enabled')
        st.caption('Pausa apos M5 fechado em alta ou em baixa >= 3x a amplitude media anterior. '
                   'Retoma apos toque na SMA20 e ATR14 <= 1,5x o ATR pre-pico. '
                   'Inclui reforcos. A Real acompanha o sinal liberado, com seu TP um tick mais proximo.')
        applied = st.form_submit_button('Salvar filtro do ouro')
    if applied:
        try:
            set_enabled(enabled)
            config = read_config()
            st.success('Solicitacao salva. Isso nao inicia nem reinicia processos; aguarde a confirmacao da Demo.')
        except (OSError, ValueError, KeyError) as exc:
            st.error(f'Nao foi possivel salvar: {exc}')
    observed = read_json(STATUS)
    try:
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(observed['updated_at'])).total_seconds()
        recent = (0 <= age <= 90 and observed.get('version') == VERSION
                  and observed.get('config_updated_at') == config.get('updated_at'))
    except (KeyError, TypeError, ValueError):
        recent = False
    if recent:
        if observed.get('trigger_rule') == TRIGGER_RULE:
            st.caption('Regra em alta ou em baixa carregada pelo processo Demo.')
        else:
            st.caption('Regra em alta ou em baixa ainda sem confirmacao no processo Demo; requer recarga manual.')
        labels = {'READY': 'Liberado para novo sinal', 'PAUSED': 'Pausa por volatilidade',
                  'DISABLED': 'Desligado', 'DATA_UNAVAILABLE': 'Dados indisponiveis; ouro bloqueado'}
        st.caption('Ultima verificacao da Demo: ' + labels.get(observed.get('state'), 'Nao confirmada'))
        if observed.get('error'):
            st.warning(observed['error'])
    else:
        st.caption('Solicitado: ' + ('ligado' if config['enabled'] else 'desligado')
                   + '. Sem verificacao recente da Demo. Isso nao confirma ativacao no processo.')
