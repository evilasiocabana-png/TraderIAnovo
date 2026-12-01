"""Passive channel receipts and incremental, offline supervisor reconciliation.

No MT5 calls, orders or changes to entry permission. Producers enqueue compact
receipts of calculations they already performed; only the supervisor rebuilds
changed references. Missing telemetry is never proof of a trading failure.
"""
import copy
import hashlib
import os
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from application.learning_store import digest
from application.system_supervisor import age, atomic_json, read_json

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'CHANNEL_HEALTH_V1'
STAGES = {'demo_reference', 'demo_order_check', 'report'}
_lock = threading.Lock()
_latest = {}
_thread = None
_generation = 0


def calculation_version():
    names = ('source_channel_gate.py', 'realized_equity_structure.py',
             'realized_equity_pivot_channels.py', 'm29_equity_breakout.py',
             'gold_reinforcement_filter.py')
    return digest([VERSION, *[hashlib.sha256((ROOT/'application'/name).read_bytes()).hexdigest()
                             for name in names]])


def geometry(state):
    # Includes pivots, anchor, end, slope, both borders and permission latch.
    return {k: state.get(k) for k in ('channel', 'closed', 'state', 'zone', 'm29_latch')}


def curve_signature(results):
    # Report ticket/time fields differ from native deals. Ordered net values
    # drive the geometry; native reference separately covers IDs and timestamps.
    return digest([round(float(row['net']), 2) for row in results])


def _writer():
    written = -1
    while True:
        time.sleep(5)
        with _lock:
            generation = _generation
            if generation == written:
                continue
            snapshot = dict(_latest)
        if snapshot:
            try:
                atomic_json(ROOT / '.traderia/runtime/supervisor_observations' /
                            f'channel_health_{os.getpid()}.json',
                            dict(version=VERSION, receipts=snapshot))
                written = generation
            except Exception:
                pass  # The observer reports missing evidence; execution continues.


def record(account, source, symbol, state, *, stage, results=None, **details):
    """Bounded, non-blocking receipt. No file access or channel recalculation."""
    global _thread, _generation
    if os.environ.get('PYTEST_CURRENT_TEST'):
        return
    try:
        if stage not in STAGES or not account.get('login') or not account.get('server'):
            return
        key = f"{account['login']}|{account['server']}|{int(source)}|{symbol.upper()}|{stage}"
        receipt = dict(account=dict(login=account['login'], server=account['server']),
                       source=int(source), symbol=symbol.upper(), stage=stage,
                       reference=state['reference'], closed=state['closed'],
                       geometry=copy.deepcopy(geometry(state)), **details)
        if results is not None:
            receipt['curve_signature'] = curve_signature(results)
        fingerprint = digest(receipt)
        if not _lock.acquire(blocking=False):
            return
        try:
            now = datetime.now(timezone.utc).isoformat()
            old = _latest.get(key, {})
            if old.get('fingerprint') == fingerprint and age(old.get('observed_at')) < 30:
                return
            if key not in _latest and len(_latest) >= 256:
                return
            receipt.update(fingerprint=fingerprint, observed_at=now,
                           first_seen_at=old.get('first_seen_at', now)
                           if old.get('fingerprint') == fingerprint else now)
            _latest[key] = receipt
            _generation += 1
            if _thread is None or not _thread.is_alive():
                _thread = threading.Thread(target=_writer, daemon=True, name='channel-health-receipts')
                _thread.start()
        finally:
            _lock.release()
    except Exception:
        pass  # Telemetry never changes a permission or an execution result.


def receipts(runtime):
    result = {}
    paths = sorted((runtime / 'supervisor_observations').glob('channel_health_*.json'),
                   key=lambda path: path.stat().st_mtime_ns, reverse=True)[:16]
    for path in paths:
        saved = read_json(path)
        if saved.get('version') != VERSION:
            continue
        for key, item in saved.get('receipts', {}).items():
            if item.get('observed_at', '') > result.get(key, {}).get('observed_at', ''):
                result[key] = item
    return result


def _stage(expected, receipt, captured_at, now, *, report=False):
    if not receipt or not 0 <= age(receipt.get('observed_at'), now):
        return dict(status='PENDING', reason='Aguardando evidência desta etapa.')
    same = (receipt.get('curve_signature') == expected['curve_signature'] if report else
            receipt.get('reference') == expected['reference'])
    geometry_equal = receipt.get('geometry') == expected['geometry']
    result = dict(observed_at=receipt['observed_at'], first_seen_at=receipt.get('first_seen_at'),
                  reference=receipt.get('reference'))
    if same and geometry_equal:
        result.update(status='OK', reason='Última avaliação usa a referência conferida.')
        if expected.get('previous_reference') and receipt.get('first_seen_at'):
            result['seconds_after_detection'] = max(0., age(expected['changed_at'],
                datetime.fromisoformat(receipt['first_seen_at'])))
    elif (receipt['observed_at'] < expected['changed_at'] or
          receipt['observed_at'] > captured_at or age(receipt['observed_at'], now) > 180):
        result.update(status='PENDING', reason='Observações de versões diferentes; aguardando comparação contemporânea.')
    else:
        result.update(status='FAIL', reason='Referência ou geometria diverge dos encerramentos confirmados.')
    return result


def reconcile(saved, config, previous=None, observed=None, *, now=None):
    """Pure offline audit. Reuse full state unless a group's history changes."""
    from application.account_channel_continuity import seed_groups
    from application.source_channel_gate import SOURCES, channel_state, reconciled_results
    start = time.perf_counter()
    now = now or datetime.now(timezone.utc)
    previous = previous or {}
    observed = observed or {}
    payload = saved.get('payload') or {}
    account = {k: (payload.get('account') or {}).get(k)
               for k in ('login', 'server', 'trade_mode')}
    stamp = now.isoformat()
    base = dict(version=VERSION, updated_at=stamp, evidence_at=saved.get('observed_at'),
                account=account, groups={}, recomputed=0)
    if (not 0 <= age(saved.get('observed_at'), now) <= 180 or not payload.get('ok') or
        str(account.get('login')) != str(config.get('login')) or
        account.get('server') != config.get('server') or account.get('trade_mode') != 0):
        return dict(base, status='PENDING', explanation='Histórico Demo recente e identidade ainda não confirmados.')
    seeds = seed_groups(account)
    algorithm = calculation_version()
    base['calculation_version'] = algorithm
    keys = set(seeds)
    for row in payload.get('rows', []):
        match = re.search(r'\bM23 S(\d+)\b', str(row.get('comment', '')))
        if match and int(match[1]) in SOURCES and row.get('symbol'):
            keys.add(f"{int(match[1])}/{row['symbol'].upper()}")
    opened = sorted(str(p.get('identifier') or p.get('ticket')) for p in payload.get('open_positions', []))
    native_signature = digest([VERSION, account, seeds, payload.get('rows'), opened])
    reusable = (previous.get('version') == VERSION and previous.get('account') == account
                and previous.get('calculation_version') == algorithm)
    old_groups = previous.get('groups', {}) if reusable else {}
    keys.update(old_groups)  # A disappeared group is evidence loss, not success.
    native_unchanged = reusable and previous.get('native_signature') == native_signature
    for key in sorted(keys):
        source, symbol = key.split('/')
        old = old_groups.get(key, {})
        try:
            if native_unchanged and old.get('reference') and 'results' in old and old.get('status') != 'FAIL':
                expected = {k: v for k, v in old.items() if k not in ('stages', 'status', 'error')}
            else:
                rows = reconciled_results(payload, int(source), symbol)
                if old.get('closed', 0) > len(rows):
                    raise ValueError('Histórico de encerramentos regrediu; requer conciliação.')
                reference = digest(rows)
                if old.get('reference') == reference and 'results' in old:
                    expected = {k: v for k, v in old.items() if k not in ('stages', 'status', 'error')}
                else:
                    state = channel_state(rows)
                    base['recomputed'] += 1
                    expected = dict(reference=reference, curve_signature=curve_signature(rows), results=rows,
                        geometry=geometry(state), closed=len(rows), changed_at=stamp,
                        previous_reference=old.get('reference'),
                        last_close=rows[-1] if rows else None,
                        net=round(sum(float(r['net']) for r in rows), 2))
            stages = {}
            for stage in sorted(STAGES):
                receipt_key = f"{account['login']}|{account['server']}|{source}|{symbol}|{stage}"
                stages[stage] = _stage(expected, observed.get(receipt_key), saved['observed_at'], now,
                                       report=stage == 'report')
            expected.update(stages=stages, status='FAIL' if any(s['status'] == 'FAIL' for s in stages.values()) else 'OK')
            base['groups'][key] = expected
        except (ValueError, KeyError, TypeError) as exc:
            base['groups'][key] = dict(old, status='FAIL', error=type(exc).__name__ + ': ' + str(exc)[:150])
    failures = [key for key, item in base['groups'].items() if item['status'] == 'FAIL']
    evaluated = sum(item.get('stages', {}).get('demo_reference', {}).get('status') == 'OK'
                    for item in base['groups'].values())
    pending = sum(stage['status'] == 'PENDING' for item in base['groups'].values()
                  for stage in item.get('stages', {}).values())
    base.update(native_signature=native_signature, duration_ms=round((time.perf_counter()-start)*1000, 2),
                pending_stages=pending,
                status='FAIL' if failures else 'OK' if keys and not pending else 'PENDING',
                explanation=f"{len(keys)} referências por fonte/ativo; {base['recomputed']} recalculadas; "
                f"{evaluated} com avaliação Demo correspondente; {len(failures)} divergências. "
                f'{pending} etapas aguardam evidência; ausência de candidato não é falha.')
    return base


def observe(saved, config, runtime):
    path = runtime / 'supervisor_channel_health.json'
    try:
        result = reconcile(saved, config, read_json(path), receipts(runtime))
        atomic_json(path, result)
        return result
    except Exception as exc:
        return dict(status='PENDING', explanation='Rastreio de canais incompleto: ' + type(exc).__name__)
