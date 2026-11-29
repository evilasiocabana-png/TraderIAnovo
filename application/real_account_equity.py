"""Read-only realized Real equity, never used as the Demo signal reference."""
import json
import re
from collections import defaultdict
from datetime import datetime, timezone


def realized(payload):
    from core.dual_mt5 import REAL_LOGIN, REAL_SERVER
    a = payload.get('account') or {}
    if str(a.get('login')) != REAL_LOGIN or a.get('server') != REAL_SERVER or a.get('trade_mode') != 2:
        raise ValueError('Historico nao pertence a conta Real autorizada')
    opened = {p.get('identifier') or p['ticket'] for p in payload['positions']}
    groups = defaultdict(list)
    seen = set()
    for d in payload['deals']:
        if d['ticket'] in seen or d['type'] not in (0, 1):
            continue
        seen.add(d['ticket'])
        groups[d['position_id']].append(d)
    results = []
    for ticket, deals in groups.items():
        entries = [d for d in deals if d['entry'] == 0]
        exits = [d for d in deals if d['entry'] in (1, 3)]
        if ticket in opened or not entries or not exits or any(d['entry'] == 2 for d in deals):
            continue
        if abs(sum(d['volume'] for d in entries)-sum(d['volume'] for d in exits)) > 1e-8:
            continue
        identities = {(d['symbol'], re.search(r'\bM(\d+)\b(?:\s+S(\d+)\b)?', d.get('comment','')).groups())
                      for d in entries if re.search(r'\bM(\d+)\b',d.get('comment',''))}
        if len(identities) != 1 or any(not re.search(r'\bM(\d+)\b',d.get('comment','')) for d in entries):
            continue
        symbol, (model, source) = identities.pop()
        net = round(sum(float(d[k]) for d in deals for k in ('profit','commission','swap','fee')), 2)
        stamp = max(d['time'] for d in exits)
        metadata = payload.get('entry_metadata', {}).get(str(entries[0].get('order')), {})
        results.append(dict(ticket=ticket, symbol=symbol, model='M'+model, source='M'+source if source else None,
                            origin_source=metadata.get('m23_m29_origin_source'), recorded_filter=metadata.get('reinforcement_filter_version'),
                            net=net, closed=stamp, time=datetime.fromtimestamp(stamp,timezone.utc).strftime('%d/%m/%Y %H:%M')+' (corretora)'))
    return sorted(results,key=lambda r:(r['closed'],r['ticket']))


def select(results, source=None, own_model=False, symbol=None, model_filter=None):
    selected = results
    if model_filter and str(model_filter).upper() != 'TODOS':
        models = {'M'+n for n in re.findall(r'(?:MODELO\s*|M)(\d+)',str(model_filter))}
        selected = [r for r in selected if r['model'] in models]
    if source:
        selected = [r for r in selected if (r['model']==source if own_model else r['model']=='M23' and r['source']==source)]
    if symbol:
        selected = [r for r in selected if r['symbol']==symbol]
    return selected


def read_native():
    # Invoked in a short-lived isolated process. Never switches the panel's MT5.
    import MetaTrader5 as mt
    from core.dual_mt5 import REAL_TERMINAL, REAL_LOGIN, REAL_SERVER, REAL_ROOT
    if not mt.initialize(str(REAL_TERMINAL),timeout=5000):
        raise RuntimeError('Terminal Real indisponivel para leitura')
    try:
        a=mt.account_info()
        if not a or str(a.login)!=REAL_LOGIN or a.server!=REAL_SERVER or a.trade_mode!=2:
            raise RuntimeError('Identidade Real diverge; leitura bloqueada')
        deals=mt.history_deals_get(datetime(2020,1,1,tzinfo=timezone.utc),datetime(2100,1,1,tzinfo=timezone.utc))
        positions=mt.positions_get()
        if deals is None or positions is None:
            raise RuntimeError('Historico Real incompleto ou indisponivel')
        metadata={}
        log=REAL_ROOT/'.traderia/execution_attempts.jsonl'
        if log.exists():
            from core.jsonl_tail import read_last_text_lines
            for line in read_last_text_lines(log,limit=20000):
                try:
                    row=json.loads(line)
                    if row.get('stage')=='RESULT' and row.get('execution_account_mode')=='REAL' and row.get('result',{}).get('accepted'):
                        metadata[str(row['result']['ticket'])]=(row.get('plan_snapshot') or {}).get('stop_management_parameters') or {}
                except (ValueError,KeyError,TypeError):
                    continue
        return dict(account={'login':a.login,'server':a.server,'trade_mode':a.trade_mode},entry_metadata=metadata,
                    deals=[d._asdict() for d in deals],positions=[p._asdict() for p in positions],
                    observed_at=datetime.now(timezone.utc).isoformat())
    finally:
        mt.shutdown()
