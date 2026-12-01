"""Legacy extra Real equity gate; not used by the active parallel follower.

No MT5 connection, no mutation of Demo decisions or positions. Reuse calculations
within the same observation; missing evidence always blocks new Real entries.
"""
import json
import re
from datetime import datetime, timezone
from core.dual_mt5 import PROJECT
from application.source_channel_gate import SOURCES, reconciled_results, channel_state

VERSION = 'REAL_DEMO_M29_PERMISSION_V1'
MAX_AGE = 180
OBSERVATION = PROJECT / '.traderia/runtime/supervisor_observations/m29_sequence.json'
CONFIG = PROJECT / '.traderia/runtime/supervisor_config.json'
_cache = {}


def evaluate(record):
    try:
        order = record['order']
        match = re.fullmatch(r'MODELO_23_BASKET_ACCUMULATOR_SOURCE_M(\d+)', order['operational_model'])
        if not match:
            raise ValueError('Fonte Real fora do contrato M23')
        source = int(match[1])
        if source == 29:
            params = (order.get('plan_snapshot') or {}).get('stop_management_parameters') or {}
            origin = re.fullmatch(r'M(\d+)', str(params.get('m23_m29_origin_source', '')))
            if not origin:
                raise ValueError('Reforco sem fonte original identificada')
            source = int(origin[1])
        if source not in SOURCES:
            raise ValueError('Fonte patrimonial nao autorizada')
        cfg = json.loads(CONFIG.read_text(encoding='utf-8-sig'))
        signature = (str(OBSERVATION), OBSERVATION.stat().st_mtime_ns,
                     cfg['login'], cfg['server'])
        if _cache.get('signature') != signature:
            observation = json.loads(OBSERVATION.read_text(encoding='utf-8-sig'))
            _cache.clear()
            _cache.update(signature=signature, observation=observation, states={})
        observation = _cache['observation']
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(observation['observed_at'])).total_seconds()
        if not 0 <= age <= MAX_AGE:
            raise ValueError('Referencia patrimonial Demo vencida')
        payload = observation['payload']
        account = payload.get('account') or {}
        if (not payload.get('ok') or account.get('login') != cfg['login']
                or account.get('server') != cfg['server'] or account.get('trade_mode') != 0):
            raise ValueError('Identidade/historico Demo indisponivel')
        key = (source, order['symbol'])
        if key not in _cache['states']:
            rows = reconciled_results(payload, *key)
            _cache['states'][key] = channel_state(rows)
        state = _cache['states'][key]
        allowed = state['m29_latch']['enabled'] is True
        return dict(allowed=allowed, version=VERSION, source=f'M{source}', symbol=key[1],
                    observed_at=observation['observed_at'], reference=state['reference'],
                    closed=state['closed'], latch=state['m29_latch'],
                    reason='Permissao patrimonial Demo liberada' if allowed else
                    'Real bloqueada: curva Demo sem permissao de reforco M29')
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return dict(allowed=False, version=VERSION, reason=f'Real bloqueada: {exc}')
