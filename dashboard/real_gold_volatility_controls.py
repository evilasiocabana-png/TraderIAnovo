"""Explicit opt-in only; rendering never starts/restarts trading processes."""
import streamlit as st
from application.real_gold_volatility import VERSION, read_config, set_enabled


def render_gold_volatility_controls(state, recent):
    st.markdown('##### Filtro de volatilidade — ouro na Real')
    try:
        config = read_config()
    except (OSError, ValueError) as exc:
        st.error(f'Configuracao indisponivel: {exc}')
        return
    observed = state.get('gold_volatility_filter') or {}
    loaded = recent and observed.get('version') == VERSION
    with st.form('real_gold_volatility_form'):
        enabled = st.checkbox('Pausar novas entradas de XAUUSD apos pico de alta',
                              value=config['enabled'], key='real_gold_volatility_enabled')
        st.caption('M5 fechado em alta com amplitude >= 3x a media dos 12 anteriores. '
                   'Retoma apos toque na SMA20 e ATR14 fechado <= 1,5x o ATR pre-pico. '
                   'Inclui reforcos. Posicoes e pendencias existentes continuam sob sua gestao normal.')
        applied = st.form_submit_button('Salvar filtro do ouro')
    if applied:
        if enabled and not loaded:
            st.warning('O executor ainda nao confirmou esta versao do filtro. Carregue a versao '
                       'atualizada antes de ativar. Nenhum processo foi iniciado ou reiniciado.')
        else:
            try:
                set_enabled(enabled)
                st.success('Solicitacao salva. Aguarde a confirmacao do executor abaixo.')
            except OSError as exc:
                st.error(f'Nao foi possivel salvar: {exc}')
    if loaded:
        st.caption('Estado confirmado pelo executor: ' + str(observed.get('state')))
        if observed.get('error'):
            st.warning(observed['error'])
    else:
        st.caption('Filtro ainda nao confirmado no executor atual. Desligado por padrao; '
                   'salvar esta opcao nao reinicia a Real.')
