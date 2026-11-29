"""Durable shared decision published immediately before Demo broker submission.

Real consumes independently; neither broker response is a prerequisite for the
other. This reduces dispatch skew, not broker latency or execution price skew.
"""
import hashlib
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from core.dual_mt5 import PROJECT, real_control_allows

DB = PROJECT / '.traderia/runtime/parallel_entries.sqlite3'
CONFIG = PROJECT / '.traderia/runtime/parallel_entries.json'
TTL = 3.0


def now():
    return datetime.now(timezone.utc)


@contextmanager
def connect():
    db = sqlite3.connect(DB, timeout=.05)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA synchronous=FULL')
    try:
        with db:
            yield db
    finally:
        db.close()


def install():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.execute('CREATE TABLE IF NOT EXISTS intents (id TEXT PRIMARY KEY, created TEXT NOT NULL, account INTEGER, server TEXT, payload TEXT NOT NULL, demo_ticket INTEGER, demo_result TEXT)')
        db.execute('CREATE INDEX IF NOT EXISTS intents_created ON intents(created)')


def enabled():
    try:
        return json.loads(CONFIG.read_text(encoding='utf-8')).get('enabled') is True
    except (OSError, ValueError):
        return False


def publish(provider, order):
    if provider.execution_account.mode != 'DEMO' or not enabled() or not real_control_allows(entry=True):
        return None
    if not order.operational_model.startswith('MODELO_23_BASKET_ACCUMULATOR_SOURCE_'):
        return None
    cfg = json.loads((PROJECT / '.traderia/runtime/supervisor_config.json').read_text(encoding='utf-8'))
    a = provider.mt5.account_info()
    if not a or a.login != cfg['login'] or a.server != cfg['server'] or a.trade_mode != 0:
        raise ValueError('Decisao paralela sem identidade Demo autorizada')
    payload = json.dumps(asdict(order), sort_keys=True, separators=(',', ':'))
    key = hashlib.sha256((str(a.login) + a.server + payload).encode()).hexdigest()
    with connect() as db:
        # A repeated intent must not lead to another Demo send either.
        db.execute('INSERT INTO intents VALUES (?,?,?,?,?,?,?)', (key, now().isoformat(), a.login, a.server, payload, None, None))
    return key


def finish(key, result):
    if not key:
        return
    with connect() as db:
        db.execute('UPDATE intents SET demo_ticket=?,demo_result=? WHERE id=?',
                   (result.ticket, json.dumps(asdict(result)), key))


def records():
    if not enabled():
        return []
    with connect() as db:
        rows = db.execute('SELECT * FROM intents WHERE created>=? ORDER BY created', ((now()-timedelta(seconds=120)).isoformat(),)).fetchall()
    return [dict(attempt_id=r['id'], timestamp=r['created'], order=json.loads(r['payload']),
                 parallel=True, result={'ticket': r['demo_ticket'] or 0}, account=r['account'], server=r['server']) for r in rows]


def verify(record):
    if not enabled() or not 0 <= (now()-datetime.fromisoformat(record['timestamp'])).total_seconds() <= TTL:
        raise ValueError('Decisao paralela vencida ou desabilitada')
    cfg = json.loads((PROJECT / '.traderia/runtime/supervisor_config.json').read_text(encoding='utf-8'))
    with connect() as db:
        row = db.execute('SELECT * FROM intents WHERE id=?', (record['attempt_id'],)).fetchone()
    if not row or row['account'] != cfg['login'] or row['server'] != cfg['server'] or json.loads(row['payload']) != record['order']:
        raise ValueError('Decisao paralela nao corresponde a fonte Demo autorizada')
    # Deliberately does not require Demo acceptance: user authorized parallel sends.
    return {}


def source_id(ticket):
    with connect() as db:
        row = db.execute('SELECT id FROM intents WHERE demo_ticket=?', (ticket,)).fetchone()
    return row['id'] if row else None
