"""Real consumes fresh Demo-validated parallel decisions. Never replays old orders.

Reads existing passive evidence only; no additional connection to the Demo MT5.
The Real provider retains account, schedule, margin, stop and duplicate guards.
"""
import copy
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

from core.dual_mt5 import PROJECT, REAL_ROOT
from core.jsonl_tail import read_last_text_lines
from core.real_account_sizing import real_entry_volume
from domain.contracts.execution_order import ExecutionOrder
from application.operational_audit import event, fallback_path
from application.real_equity_entry_gate import evaluate as equity_permission

MAX_AGE = 120
ENTRY_POLICY = 'DEMO_PARALLEL_M29_AUTHORIZED_SOURCE_V3'
ENTRY_FILTER = 'DEMO_M29_PERMISSION_REQUIRED'


def utcnow():
    return datetime.now(timezone.utc)


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def source_record_path():
    marker = load(PROJECT / '.traderia/execution_storage.json')
    if marker.get('mode') != 'DEMO':
        raise ValueError('Destino Demo nao confirmado')
    return Path(marker['execution_log']).with_name('execution_attempts.jsonl')


def records():
    from application.parallel_account_dispatch import records as parallel_records
    return parallel_records()


def legacy_confirmed_records():
    path = source_record_path()
    rows = {}
    for p in (path, fallback_path(path)):
        for line in read_last_text_lines(p, limit=1000):
            r = json.loads(line)
            if r.get('stage') == 'RESULT' and r.get('execution_account_mode') == 'DEMO' and r.get('result', {}).get('accepted'):
                rows[r['attempt_id']] = r
    return sorted(rows.values(), key=lambda r: r['timestamp'])


def proof(record, now=None):
    if record.get('parallel'):
        from application.parallel_account_dispatch import verify
        return verify(record)
    now = now or utcnow()
    cfg = load(PROJECT / '.traderia/runtime/supervisor_config.json')
    observation = load(PROJECT / '.traderia/runtime/supervisor_observations/m29_sequence.json')
    payload = observation.get('payload') or {}
    account = payload.get('account') or {}
    if not payload.get('ok') or account.get('login') != cfg['login'] or account.get('server') != cfg['server'] or account.get('trade_mode') != 0:
        raise ValueError('Identidade da evidencia Demo nao confirmada')
    for stamp in (observation['observed_at'], record['timestamp']):
        if not 0 <= (now - datetime.fromisoformat(stamp)).total_seconds() <= MAX_AGE:
            raise ValueError('Evidencia Demo vencida; nao copiar candle antigo')
    ticket = int(record['result']['ticket'])
    source = record['order']
    if not str(source['operational_model']).startswith('MODELO_23_BASKET_ACCUMULATOR_SOURCE_'):
        raise ValueError('Executor fora do contrato de copia M23')
    positions = payload.get('open_positions') or []
    position = next((p for p in positions if ticket in (p.get('ticket'), p.get('identifier'))), None)
    entries = [d for d in payload.get('rows', []) if d.get('order') == ticket and d.get('entry') == 0]
    expected_type = {'BUY': 0, 'SELL': 1}[source['side']]
    if not position or not entries or position.get('symbol') != source['symbol'] or position.get('type') != expected_type:
        raise ValueError('Entrada Demo ainda nao confirmada ou ja encerrada')
    if abs(float(position.get('volume', 0)) - float(source['quantity'])) > 1e-8:
        raise ValueError('Posicao Demo parcialmente encerrada; copia bloqueada')
    if any(d.get('symbol') != source['symbol'] or d.get('type') != expected_type for d in entries):
        raise ValueError('Execucao Demo diverge do plano')
    if abs(sum(float(d['volume']) for d in entries) - float(source['quantity'])) > 1e-8:
        raise ValueError('Preenchimento parcial Demo; copia bloqueada')
    return position


def make_order(record, pair_ticket=None, *, permission=None):
    permission = permission if permission is not None else equity_permission(record)
    if permission.get('allowed') is not True:
        raise ValueError(permission.get('reason') or 'Real aguarda permissao M29 da fonte/ativo Demo')
    data = copy.deepcopy(record['order'])
    data['quantity'] = real_entry_volume(data['operational_model'])
    snapshot = data.get('plan_snapshot') or {}
    params = snapshot.setdefault('stop_management_parameters', {})
    params.update(execution_volume=data['quantity'], full_exit_usd=100.0,
                  real_entry_policy=ENTRY_POLICY, real_additional_equity_filter=True,
                  real_equity_gate=copy.deepcopy(permission),
                  demo_follow_attempt=record['attempt_id'], demo_follow_ticket=record['result']['ticket'])
    if params.get('m23_m29_pair_original_ticket'):
        if not pair_ticket:
            raise ValueError('Reforco aguarda a entrada original confirmada na Real')
        params['m23_m29_pair_original_ticket'] = str(pair_ticket)
    data['plan_snapshot'] = snapshot
    return ExecutionOrder(**data)


def validation_error(provider, order):
    """Not a bypass flag in a plan: requires a cycle-local verified receipt."""
    context = getattr(provider, '_demo_follow_context', None)
    if not context or context['order'] != asdict(order):
        return 'Real aguarda entrada Demo confirmada; decisao independente bloqueada.'
    try:
        proof(context['record'])
        permission = equity_permission(context['record'])
        if permission.get('allowed') is not True:
            return permission.get('reason') or 'Real aguarda permissao M29 da fonte/ativo Demo'
        params = (order.plan_snapshot or {}).get('stop_management_parameters') or {}
        recorded = params.get('real_equity_gate') or {}
        if (params.get('real_entry_policy') != ENTRY_POLICY
                or params.get('real_additional_equity_filter') is not True
                or recorded.get('allowed') is not True
                or any(recorded.get(k) != permission.get(k)
                       for k in ('version', 'source', 'symbol', 'reference'))):
            return 'Permissao patrimonial Demo mudou; ordem Real aguarda nova decisao validada.'
    except (ValueError, KeyError, OSError, TypeError) as exc:
        return 'Referencia Demo indisponivel: ' + str(exc)
    return None


class DemoRealFollower:
    def __init__(self, path=None):
        self.path = Path(path or REAL_ROOT / 'demo_follow.sqlite3')
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript('CREATE TABLE IF NOT EXISTS config (key TEXT PRIMARY KEY, value TEXT NOT NULL);'
                'CREATE TABLE IF NOT EXISTS deliveries (id TEXT PRIMARY KEY, source_ticket INTEGER, '
                'state TEXT, real_ticket INTEGER, comment TEXT, symbol TEXT, since TEXT, detail TEXT);')
            db.execute('INSERT OR IGNORE INTO config VALUES (?,?)', ('activated_at', utcnow().isoformat()))

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=1)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA synchronous=FULL')
        try:
            with db:
                yield db
        finally:
            db.close()

    def reconcile(self, db, provider):
        uncertain = db.execute("SELECT * FROM deliveries WHERE state='CLAIMED'").fetchall()
        for row in uncertain:
            mt = provider.mt5
            positions, pending = mt.positions_get(), mt.orders_get()
            orders = mt.history_orders_get(datetime.fromisoformat(row['since']) - timedelta(minutes=1), utcnow() + timedelta(days=1))
            if positions is None or pending is None or orders is None:
                return False
            matches = [p for p in [*positions, *pending, *orders] if p.comment == row['comment'] and p.symbol == row['symbol'] and p.magic == provider.magic]
            if not matches:
                # Crash before/after send is indistinguishable: never retry automatically.
                return False
            db.execute("UPDATE deliveries SET state='RECONCILED',real_ticket=?,detail=? WHERE id=?",
                       (matches[0].ticket, 'Encontrado no MT5; nao reenviado', row['id']))
            db.commit()
        return True

    def run(self, provider):
        with self.connect() as db:
            if not self.reconcile(db, provider):
                return {'status': 'FOLLOW_UNCERTAIN', 'message': 'Envio anterior inconclusivo; novos envios bloqueados ate conciliacao.'}
            activated = datetime.fromisoformat(db.execute("SELECT value FROM config WHERE key='activated_at'").fetchone()[0])
            outcomes = []
            for record in records():
                stamp = datetime.fromisoformat(record['timestamp'])
                if stamp < activated or (utcnow() - stamp).total_seconds() > MAX_AGE:
                    continue
                if db.execute('SELECT 1 FROM deliveries WHERE id=?', (record['attempt_id'],)).fetchone():
                    continue
                try:
                    proof(record)
                    permission = equity_permission(record)
                    if permission.get('allowed') is not True:
                        reason = permission.get('reason') or 'Real aguarda permissao M29 da fonte/ativo Demo'
                        db.execute('INSERT OR IGNORE INTO deliveries VALUES (?,?,?,?,?,?,?,?)',
                            (record['attempt_id'],record['result']['ticket'],'FILTERED',None,'',
                             record['order']['symbol'],utcnow().isoformat(),json.dumps(permission,ensure_ascii=False)))
                        db.commit()
                        outcomes.append(reason)
                        event('Filtro patrimonial Real', 'BLOQUEADO', reason,
                              details={'attempt_id':record['attempt_id'],**permission})
                        continue
                    params = (record['order'].get('plan_snapshot') or {}).get('stop_management_parameters') or {}
                    pair = params.get('m23_m29_pair_original_ticket')
                    if pair and record.get('parallel'):
                        from application.parallel_account_dispatch import source_id
                        mapped = db.execute("SELECT real_ticket FROM deliveries WHERE id=? AND state IN ('ACCEPTED','RECONCILED')", (source_id(pair),)).fetchone()
                    else:
                        mapped = db.execute("SELECT real_ticket FROM deliveries WHERE source_ticket=? AND state IN ('ACCEPTED','RECONCILED')", (pair,)).fetchone() if pair else None
                    order = make_order(record, mapped[0] if mapped else None, permission=permission)
                except (ValueError, KeyError, OSError, TypeError) as exc:
                    outcomes.append(str(exc))
                    if record.get('parallel') and (utcnow()-stamp).total_seconds() > 3:
                        db.execute('INSERT OR IGNORE INTO deliveries VALUES (?,?,?,?,?,?,?,?)',
                            (record['attempt_id'], 0, 'EXPIRED', None, '', record['order']['symbol'], utcnow().isoformat(), str(exc)))
                        db.commit()
                        event('Envio paralelo Real', 'PENDENTE', 'Decisao expirou sem envio; nao sera repetida.', details={'reason':str(exc),'symbol':record['order']['symbol']})
                    continue
                comment = provider._order_comment(order)
                # Persist reservation before any broker call; survives crash and restart.
                db.execute('INSERT INTO deliveries VALUES (?,?,?,?,?,?,?,?)',
                    (record['attempt_id'], record['result']['ticket'], 'CLAIMED', None, comment, order.symbol, utcnow().isoformat(), 'Reservado antes do envio'))
                db.commit()
                provider._demo_follow_context = {'record': record, 'order': asdict(order)}
                try:
                    result = provider.submit_order(order)
                    state = ('ACCEPTED' if result.accepted and result.ticket else
                             'REJECTED' if not result.accepted and result.status == 'REJECTED' else 'CLAIMED')
                    db.execute('UPDATE deliveries SET state=?,real_ticket=?,detail=? WHERE id=?',
                        (state, result.ticket, result.message, record['attempt_id']))
                    db.commit()
                    outcomes.append(result.message)
                    event('Envio paralelo Real', 'CONFIRMADO' if result.accepted else 'FALHA',
                          f'{order.symbol}: lote {order.quantity}; {result.message}',
                          details={'demo_ticket': record['result']['ticket'], 'real_ticket': result.ticket, 'accepted': result.accepted})
                    if state == 'CLAIMED':
                        return {'status': 'FOLLOW_UNCERTAIN', 'message': 'Resultado inconclusivo; aguarda conciliacao no MT5.'}
                finally:
                    provider._demo_follow_context = None
            return {'status': 'FOLLOW_RESULT' if outcomes else 'FOLLOW_WAITING_DEMO',
                    'message': '; '.join(outcomes) or 'Aguardando decisao Demo validada para despacho paralelo. Historico anterior nao e copiado.'}
