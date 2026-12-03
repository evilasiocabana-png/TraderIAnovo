"""Opt-in XAUUSD entry veto. No order sending, cancellation or exit management."""
from dataclasses import asdict, dataclass, field
import hashlib
import sqlite3
from threading import RLock
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import time

from core.dual_mt5 import PROJECT, write_json

VERSION = 'DEMO_GOLD_CLOSED_M5_V2'
ROOT = PROJECT / '.traderia/runtime'
CONFIG = ROOT / 'gold_volatility_config.json'
STATE = ROOT / 'gold_volatility_state.json'
STATUS = ROOT / 'gold_volatility_status.json'
_LOCK = RLock()
REPAIR_MAX_BARS = 200
REPAIR_RETRY_SECONDS = 300
CLOCK_SOURCE = 'MT5_SEQUENCE_MONOTONIC_V1'
TRIGGER_RULE = 'CLOSED_M5_BOTH_DIRECTIONS_3X_V1'


class CandleDataError(ValueError):
    pass


def configured_identity():
    cfg = json.loads((ROOT / 'supervisor_config.json').read_text(encoding='utf-8'))
    return str(cfg['login']), str(cfg['server'])


def read_config(path=None):
    path = Path(path or CONFIG)
    if not path.exists():
        return {'enabled': False}
    value = json.loads(path.read_text(encoding='utf-8'))
    if (not isinstance(value, dict) or type(value.get('enabled')) is not bool
            or value.get('version') != VERSION or value.get('mode') != 'DEMO'
            or not value.get('login') or not value.get('server')):
        raise ValueError('Configuracao do filtro de ouro invalida')
    return value


def set_enabled(enabled, path=None):
    """Called only by the explicit UI submit; never launches a worker."""
    login, server = configured_identity()
    write_json(Path(path or CONFIG), dict(enabled=bool(enabled), version=VERSION,
               mode='DEMO', login=login, server=server,
               updated_at=datetime.now(timezone.utc).isoformat()))


def bar_dict(row):
    def get(key):
        try:
            return row[key]
        except (TypeError, KeyError, IndexError):
            return getattr(row, key)
    bar = {key: float(get(key)) for key in ('time', 'open', 'high', 'low', 'close')}
    if (not all(math.isfinite(v) for v in bar.values()) or bar['time'] % 300
            or bar['low'] <= 0 or bar['low'] > min(bar['open'], bar['close'])
            or bar['high'] < max(bar['open'], bar['close']) or bar['low'] > bar['high']):
        raise ValueError('Candle M5 invalido')
    return bar


def signal_time(order, offset):
    """Snapshot candle_time is broker-clock OPEN of the signal's closed bar."""
    snapshot = order.plan_snapshot or {}
    timeframe = str(snapshot.get('timeframe') or '').upper()
    periods = {'M1': 60, 'M5': 300, 'M15': 900, 'M30': 1800, 'H1': 3600, 'H4': 14400, 'D1': 86400}
    if timeframe not in periods:
        raise ValueError('Timeframe do novo sinal nao confirmado')
    stamp = datetime.fromisoformat(str(snapshot.get('candle_time', '')).replace('Z', '+00:00'))
    # Naive snapshot timestamps represent the same raw MT5 broker clock.
    stamp = stamp.replace(tzinfo=timezone.utc) if stamp.tzinfo is None else stamp
    return datetime.fromtimestamp(stamp.timestamp() + periods[timeframe] - offset, timezone.utc).isoformat()


@dataclass
class ChannelPause:
    """Incremental Wilder ATR14, previous 12 ranges and previous 20 closes.

    Call only with closed M5 candles in ascending broker-clock order.
    SMA touch is remembered after the trigger candle; the trigger cannot release
    itself. Later shocks do not replace the frozen pre-trigger ATR.
    """
    bars: list = field(default_factory=list)
    seed: list = field(default_factory=list)
    atr: float | None = None
    active: bool = False
    anchor: float | None = None
    touched: bool = False
    triggered_at: float | None = None
    released_at: float | None = None

    def advance(self, row):
        bar = bar_dict(row)
        if self.bars and bar['time'] <= self.bars[-1]['time']:
            raise ValueError('Candles duplicados ou fora de ordem')
        previous_atr = self.atr
        previous_close = self.bars[-1]['close'] if self.bars else bar['open']
        tr = max(bar['high'] - bar['low'], abs(bar['high'] - previous_close),
                 abs(bar['low'] - previous_close))
        if self.atr is None:
            self.seed.append(tr)
            if len(self.seed) == 14:
                self.atr = sum(self.seed) / 14
                self.seed = []
        else:
            self.atr = (13 * self.atr + tr) / 14
        event = None
        if len(self.bars) >= 20 and previous_atr is not None:
            baseline = sum(b['high'] - b['low'] for b in self.bars[-12:]) / 12
            sma = sum(b['close'] for b in self.bars[-20:]) / 20
            shock = (
                baseline > 0
                and bar['close'] != bar['open']
                and bar['high'] - bar['low'] >= 3 * baseline
            )
            if self.active:
                self.touched = self.touched or bar['low'] <= sma <= bar['high']
                if self.touched and self.atr <= 1.5 * self.anchor and not shock:
                    self.active = False
                    self.released_at = bar['time'] + 300
                    event = 'RELEASE'
            elif shock and previous_atr > 0:
                self.active = True
                self.anchor = previous_atr
                self.touched = False
                self.triggered_at = bar['time'] + 300
                event = 'PAUSE'
        self.bars = (self.bars + [bar])[-20:]
        return event


class GoldVolatilityGuard:
    """One candle read per closed M5, persisted state across worker restarts.

    Disabled: no market reads or state writes. Enabled errors veto only new gold
    orders. The provider is the existing Demo connection, never another login.
    """
    def __init__(self, config_path=None, state_path=None):
        self.config_path = Path(config_path or CONFIG)
        self.state_path = Path(state_path or STATE)
        self.model = None
        self.config = {'enabled': False}
        self.error = None
        self.offset = None
        self.checked = 0.0
        self.periodic_checked = 0.0
        self.next_check = 0.0
        self.next_market = 0.0
        self.checkpoints = []
        self.recovery = {}
        self.quote = {}
        self.tick_seen = None
        self.tick_progress_mono = None
        self.checked_mono = 0.0
        self.periodic_mono = 0.0
        self.expected_closed = None
        self.current_m5 = None
        self.evaluated_bucket = None

    def _restore(self):
        if not self.state_path.exists():
            return ChannelPause()
        data = json.loads(self.state_path.read_text(encoding='utf-8'))
        if (data.get('version') != VERSION or data.get('login') != self.config['login']
                or data.get('server') != self.config['server']):
            raise ValueError('Estado do filtro pertence a outra versao/conta')
        model = ChannelPause(**data['model'])
        # Validate persisted evidence, never silently clear an active pause.
        if not model.bars or len(model.bars) > 20:
            raise ValueError('Historico persistido invalido')
        bars = [bar_dict(b) for b in model.bars]
        if any(a['time'] >= b['time'] for a, b in zip(bars, bars[1:])):
            raise ValueError('Historico persistido fora de ordem')
        if model.atr is None or not math.isfinite(model.atr) or model.atr <= 0:
            raise ValueError('ATR persistido invalido')
        if model.active and (not model.anchor or not math.isfinite(model.anchor) or model.anchor <= 0):
            raise ValueError('ATR pre-pico persistido invalido')
        self.offset = 0  # Signals and candles use the same raw MT5 clock; no PC offset.
        self.checkpoints = data.get('checkpoints', [])[-3:]
        recovery_path = self.state_path.with_name('gold_volatility_recovery.json')
        if recovery_path.exists():
            recovery = json.loads(recovery_path.read_text(encoding='utf-8'))
            if recovery.get('login') == self.config['login'] and recovery.get('server') == self.config['server']:
                self.recovery = recovery
        return model

    def refresh(self, provider, *, now=None, force=False, monotonic_now=None):
        # Wall time is diagnostic only. Trading freshness uses MT5 sequencing and
        # a process-independent elapsed-time counter unaffected by Set-Date/NTP.
        now = time.time() if now is None else now
        mono = time.monotonic() if monotonic_now is None else monotonic_now
        self.next_check = mono + 1
        try:
            cfg = read_config(self.config_path)
            changed = cfg != self.config
            self.config = cfg
            if not cfg['enabled']:
                self.error = None
                self.next_market = 0
                return
            account = provider.mt5.account_info()
            if (getattr(provider.execution_account, 'mode', None) != 'DEMO'
                    or str(getattr(account, 'login', '')) != self.config['login']
                    or getattr(account, 'server', None) != self.config['server']
                    or getattr(account, 'trade_mode', None) != 0):
                raise ValueError('Conta Demo do filtro nao confirmada')
            if self.model is None:
                self.model = self._restore()
                self.offset = 0
            tick = provider.mt5.symbol_info_tick('XAUUSD')
            stamp = float(getattr(tick, 'time', 0))
            millis = getattr(tick, 'time_msc', 0)
            sequence = float(millis) / 1000 if isinstance(millis, (int, float)) and millis > 0 else stamp
            if not math.isfinite(stamp) or stamp <= 0 or not math.isfinite(sequence) or abs(sequence-stamp) >= 1:
                raise ValueError('Tick MT5 invalido')
            first = self.tick_seen is None
            regression = not first and sequence < self.tick_seen
            advanced = not first and sequence > self.tick_seen
            if first:
                self.tick_seen = sequence
            elif advanced:
                self.tick_seen = sequence
                self.tick_progress_mono = mono
            age = None if self.tick_progress_mono is None else mono - self.tick_progress_mono
            self.quote = dict(checked_at=now, checked_monotonic_at=mono,
                              broker_tick_time=stamp, broker_tick_sequence=sequence,
                              progress_monotonic_at=self.tick_progress_mono,
                              age_seconds=age, max_age_seconds=30, source=CLOCK_SOURCE)
            if regression:
                raise ValueError('Tick MT5 regrediu; aguarda sequencia valida')
            if first or age is None:
                raise ValueError('Aguarda avanco do tick MT5 apos iniciar o filtro')
            if not 0 <= age <= 30:
                raise ValueError('Tick MT5 sem avanco recente')
            bucket = int(stamp // 300) * 300
            if not force and not changed and not self.error and self.evaluated_bucket == bucket:
                return
            self.current_m5 = bucket
            self.expected_closed = bucket - 300
            boundaries = getattr(provider, 'get_gold_filter_boundaries', None)
            if callable(boundaries):
                prior, current = [bar_dict(row) for row in boundaries()]
                if current['time'] != bucket or prior['time'] >= current['time']:
                    raise ValueError('Tick e janela M5 do MT5 nao correspondem')
                # Session gaps contain no synthetic candles: use the actual prior bar.
                self.expected_closed = prior['time']
            last = self.model.bars[-1]['time'] if self.model.bars else None
            count = 5000 if last is None else max(30, int((stamp - last) / 300) + 26)
            if count > 10000:
                raise ValueError('Lacuna longa no filtro; reconciliacao de historico necessaria')
            try:
                closed = self._window(provider, count, stamp)
                model, checkpoints = self._advance_window(closed)
                self._save(model, checkpoints, 0, now)
                if self.recovery.get('status') in ('ATTEMPTED', 'FAILED'):
                    self._record_recovery(status='CONFIRMED', confirmed_at=now, error=None,
                                          bars_read=len(closed), bars_recomputed=self._recomputed,
                                          confirmation='NEXT_VALID_READ')
            except CandleDataError as exc:
                self._repair(provider, count, stamp, 0, now, str(exc), monotonic_now=mono)
            self.error = None
            self.checked_mono = mono
            self.evaluated_bucket = bucket
            self.next_market = 0
        except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RuntimeError) as exc:
            self.error = str(exc)
            self.next_market = 0

    def _window(self, provider, count, broker_now, *, fresh=False):
        try:
            reader = getattr(provider, 'get_gold_filter_candles', None)
            rows = (reader(count, fresh=fresh) if callable(reader)
                    else provider.get_recent_candles('XAUUSD', 'M5', count))
            bars = [bar_dict(row) for row in rows]
            if any(a['time'] >= b['time'] for a, b in zip(bars, bars[1:])):
                raise ValueError('Janela M5 duplicada ou fora de ordem')
            closed = [b for b in bars if b['time'] + 300 <= broker_now]
            expected = self.expected_closed if self.expected_closed is not None else int(broker_now // 300) * 300 - 300
            if len(closed) < 20 or closed[-1]['time'] != expected:
                raise ValueError('Janela M5 incompleta ou desatualizada')
            return closed
        except (OSError, ValueError, TypeError, RuntimeError, AttributeError) as exc:
            raise CandleDataError(str(exc)) from exc

    def _advance_window(self, closed, *, repair=False):
        model = ChannelPause(**asdict(self.model))
        checkpoints = list(self.checkpoints)
        current = {b['time']: b for b in closed}
        differences = [b for b in model.bars if current.get(b['time']) != b]
        self._repair_changed_bars = len(differences)
        if differences:
            if not repair:
                raise CandleDataError('Historico M5 mudou ou perdeu continuidade')
            first = differences[0]['time']
            candidates = [c for c in checkpoints if c.get('bars') and c['bars'][-1]['time'] < first]
            base = next((c for c in reversed(candidates)
                         if all(current.get(b['time']) == b for b in c['bars'])), None)
            if base is not None:
                model = ChannelPause(**base)
                checkpoints = []
            elif len(differences) == 1 and differences[0] == model.bars[-1]:
                # Migration of legacy state without checkpoints: changing ONLY
                # the last close cannot change its ATR, touch, or shock if its
                # up/down/neutral classification is unchanged. Next bars use
                # the corrected previous close. Never infer an older pause state.
                old = model.bars[-1]
                new = current.get(old['time'])
                if (not new or any(new[k] != old[k] for k in ('time','open','high','low'))
                        or ((new['close'] > new['open']) - (new['close'] < new['open']))
                        != ((old['close'] > old['open']) - (old['close'] < old['open']))):
                    raise CandleDataError('Revisao exige checkpoint anterior indisponivel')
                model.bars[-1] = dict(new)
                checkpoints = []
            else:
                raise CandleDataError('Revisao fora dos checkpoints locais; requer verificacao')
        last = model.bars[-1]['time'] if model.bars else None
        self._recomputed = 0
        new_bars = [bar for bar in closed if last is None or bar['time'] > last]
        for index, bar in enumerate(new_bars):
            if index >= len(new_bars) - 3:
                checkpoints = (checkpoints + [asdict(model)])[-3:]
            model.advance(bar)
            self._recomputed += 1
        # A revised past must not silently remove/change a frozen known episode.
        if repair and self.model.anchor is not None:
            if (model.triggered_at == self.model.triggered_at and model.anchor != self.model.anchor
                    or model.triggered_at is None and self.model.triggered_at is not None):
                raise CandleDataError('Revisao alteraria referencia pre-pico; requer verificacao')
        return model, checkpoints

    def _save(self, model, checkpoints, offset, now):
        write_json(self.state_path, dict(version=VERSION, login=self.config['login'],
                   server=self.config['server'], model=asdict(model), checkpoints=checkpoints,
                   offset=offset, clock_source=CLOCK_SOURCE, updated_at=datetime.fromtimestamp(now, timezone.utc).isoformat()))
        self.model, self.checkpoints, self.offset, self.checked = model, checkpoints, offset, now

    def _record_recovery(self, **fields):
        self.recovery = dict(self.recovery, login=self.config['login'], server=self.config['server'], **fields)
        write_json(self.state_path.with_name('gold_volatility_recovery.json'), self.recovery)
        with self.state_path.with_name('gold_volatility_recovery.jsonl').open('a', encoding='utf-8') as log:
            log.write(json.dumps(self.recovery, ensure_ascii=True) + '\n')

    def _repair(self, provider, count, broker_now, offset, now, reason, *, monotonic_now=None):
        mono = time.monotonic() if monotonic_now is None else monotonic_now
        previous = self.recovery.get('attempted_monotonic_at')
        if (self.recovery.get('status') in ('ATTEMPTED', 'FAILED') and previous is not None
                and 0 <= mono - previous < REPAIR_RETRY_SECONDS):
            raise CandleDataError(reason + '; reparo local aguarda intervalo entre tentativas')
        started = time.perf_counter()
        self._record_recovery(status='ATTEMPTED', attempted_at=now, attempted_monotonic_at=mono, confirmed_at=None,
                              reason=reason, error=None, bars_read=0, bars_recomputed=0)
        try:
            if self.model is None or not self.model.bars or count > REPAIR_MAX_BARS:
                raise CandleDataError('Trecho excede limite de reparo leve; requer verificacao')
            closed = self._window(provider, count, broker_now, fresh=True)
            model, checkpoints = self._advance_window(closed, repair=True)
            self._save(model, checkpoints, offset, now)
            self._record_recovery(status='CONFIRMED', confirmed_at=now, error=None,
                                  bars_read=len(closed), changed_bars=self._repair_changed_bars,
                                  bars_recomputed=self._recomputed,
                                  elapsed_ms=round((time.perf_counter()-started)*1000, 2))
        except (OSError, ValueError, TypeError, RuntimeError, KeyError) as exc:
            self._record_recovery(status='FAILED', error=str(exc), confirmed_at=None,
                                  elapsed_ms=round((time.perf_counter()-started)*1000, 2))
            raise CandleDataError(str(exc)) from exc

    def rejection(self, provider, symbol, signal_time):
        if str(symbol).upper() != 'XAUUSD':
            return None
        self.refresh(provider)
        if self.error:
            return 'Filtro ouro: dados indisponiveis; ' + self.error
        if not self.config['enabled']:
            return None
        if self.model is None or self.offset is None:
            return 'Filtro ouro: aguardando historico M5'
        if self.model.active:
            return 'Filtro ouro: pausa apos pico; aguarda toque SMA20 e ATR14 <= 1,5x pre-pico'
        released = self.model.released_at
        try:
            signal = datetime.fromisoformat(signal_time)
            if signal.tzinfo is None:
                return 'Filtro ouro: horario do sinal sem fuso confirmado'
            if released is not None and signal.timestamp() <= released - self.offset:
                return 'Filtro ouro: liberado apenas para sinais novos apos a retomada'
        except (ValueError, TypeError):
            return 'Filtro ouro: horario do novo sinal indisponivel'
        return None

    def status(self):
        return dict(version=VERSION, clock_source=CLOCK_SOURCE, trigger_rule=TRIGGER_RULE,
                    enabled=self.config['enabled'],
                    checked_monotonic_at=self.checked_mono, periodic_monotonic_at=self.periodic_mono,
                    current_m5_open=self.current_m5, expected_closed_m5=self.expected_closed,
                    state='DATA_UNAVAILABLE' if self.error else 'DISABLED' if not self.config['enabled']
                    else 'PAUSED' if self.model and self.model.active else 'READY',
                    error=self.error, recovery=dict(self.recovery), quote=dict(self.quote), checked_at=self.checked,
                    periodic_checked_at=self.periodic_checked,
                    last_closed_m5_utc=None,  # Raw MT5 time is not mislabeled as UTC.
                    atr=self.model.atr if self.model else None,
                    frozen_atr=self.model.anchor if self.model else None,
                    sma_touched=self.model.touched if self.model else False,
                    last_closed_m5=self.model.bars[-1]['time'] if self.model and self.model.bars else None)



def periodic_check(provider, *, now=None, monotonic_now=None):
    """Read-only heartbeat from the existing Demo cycle, even without a signal.

    Same guard/lock/cache as admission: no second state writer or connection.
    Recompute only newly closed M5 bars; never publish or submit an order.
    """
    if getattr(getattr(provider, 'execution_account', None), 'mode', None) != 'DEMO':
        return None
    now = time.time() if now is None else now
    with _LOCK:
        guard = getattr(provider, '_gold_volatility_guard', None)
        if guard is None:
            guard = GoldVolatilityGuard()
            provider._gold_volatility_guard = guard
        mono = time.monotonic() if monotonic_now is None else monotonic_now
        guard.refresh(provider, now=now, monotonic_now=mono)
        guard.periodic_checked = now
        guard.periodic_mono = mono
        try:
            # Default-off remains a no-op without market/state/journal writes.
            receipt = guard.state_path.with_name('gold_volatility_status.json')
            if not guard.config.get('enabled') and not guard.error and not receipt.exists():
                return guard.status()
            signature = (guard.checked, guard.error, guard.config.get('updated_at'))
            if (mono - getattr(guard, '_periodic_reported_at', 0) >= 30
                    or signature != getattr(guard, '_periodic_signature', None)):
                write_json(receipt, dict(guard.status(), pid=__import__('os').getpid(),
                           config_updated_at=guard.config.get('updated_at'),
                           updated_at=datetime.fromtimestamp(now, timezone.utc).isoformat(),
                           evaluation_source='DEMO_CYCLE'))
                guard._periodic_reported_at = mono
                guard._periodic_signature = signature
        except (OSError, ValueError, TypeError) as exc:
            # Admission must not reuse a successful state after failed evidence.
            guard.error = 'Registro periodico indisponivel: ' + str(exc)
            guard.next_market = 0
        return guard.status()


def entry_rejection(provider, order):
    """Demo admission before publication; Real never recalculates this veto.

    A durable rejection key prevents retry of the same signal after unpausing,
    disabling the filter or restarting. No rejected signal is put in a queue.
    """
    if (getattr(provider.execution_account, 'mode', None) != 'DEMO'
            or str(order.symbol).upper() != 'XAUUSD'):
        return None
    with _LOCK:
        guard = getattr(provider, '_gold_volatility_guard', None)
        if guard is None:
            guard = GoldVolatilityGuard()
            provider._gold_volatility_guard = guard
        guard.refresh(provider)
        journal = guard.state_path.with_name('gold_volatility_rejected.sqlite3')
        if not guard.error and not guard.config['enabled'] and not journal.exists():
            return None
        snapshot = order.plan_snapshot or {}
        key = hashlib.sha256(json.dumps([order.symbol, order.side, order.operational_model,
                                        snapshot.get('timeframe'), snapshot.get('candle_time')],
                                       sort_keys=True).encode()).hexdigest()
        reason = None
        try:
            if journal.exists():
                with sqlite3.connect(journal, timeout=.1) as db:
                    found = db.execute('SELECT reason FROM rejected WHERE id=?', (key,)).fetchone()
                if found:
                    return 'Sinal de ouro ja descartado pelo filtro; aguarda novo sinal.'
            if guard.error:
                reason = 'Filtro ouro Demo: ' + guard.error
            elif guard.config['enabled']:
                stamp = signal_time(order, guard.offset or 0)
                reason = guard.rejection(provider, order.symbol, stamp)
            if reason:
                journal.parent.mkdir(parents=True, exist_ok=True)
                with sqlite3.connect(journal, timeout=.1) as db:
                    db.execute('CREATE TABLE IF NOT EXISTS rejected (id TEXT PRIMARY KEY, reason TEXT NOT NULL)')
                    db.execute('INSERT OR IGNORE INTO rejected VALUES (?,?)', (key, reason))
            now = time.time()
            if now - getattr(guard, '_reported_at', 0) >= 1:
                write_json(guard.state_path.with_name('gold_volatility_status.json'),
                           dict(guard.status(), last_rejection=reason, pid=__import__('os').getpid(),
                                config_updated_at=guard.config.get('updated_at'),
                                updated_at=datetime.fromtimestamp(now, timezone.utc).isoformat()))
                guard._reported_at = now
        except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
            return 'Filtro ouro Demo: evidencia/journal indisponivel; ' + str(exc)
        return reason
