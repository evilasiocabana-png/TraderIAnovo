"""Opt-in XAUUSD entry veto. No order sending, cancellation or exit management."""
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import time

from core.dual_mt5 import REAL_ROOT, REAL_LOGIN, REAL_SERVER, write_json

VERSION = 'REAL_GOLD_CLOSED_M5_V1'
CONFIG = REAL_ROOT / 'gold_volatility_config.json'
STATE = REAL_ROOT / 'gold_volatility_state.json'


def read_config(path=None):
    path = Path(path or CONFIG)
    if not path.exists():
        return {'enabled': False}
    value = json.loads(path.read_text(encoding='utf-8'))
    if (not isinstance(value, dict) or type(value.get('enabled')) is not bool
            or value.get('version') != VERSION or value.get('login') != REAL_LOGIN
            or value.get('server') != REAL_SERVER):
        raise ValueError('Configuracao do filtro de ouro invalida')
    return value


def set_enabled(enabled, path=None):
    """Called only by the explicit UI submit; never launches a worker."""
    write_json(Path(path or CONFIG), dict(enabled=bool(enabled), version=VERSION,
               login=REAL_LOGIN, server=REAL_SERVER,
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
            shock = (baseline > 0 and bar['close'] > bar['open']
                     and bar['high'] - bar['low'] >= 3 * baseline)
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
    orders. The provider is the existing Real connection, never another login.
    """
    def __init__(self, config_path=None, state_path=None):
        self.config_path = Path(config_path or CONFIG)
        self.state_path = Path(state_path or STATE)
        self.model = None
        self.config = {'enabled': False}
        self.error = None
        self.offset = None
        self.checked = 0.0
        self.next_check = 0.0
        self.next_market = 0.0

    def _restore(self):
        if not self.state_path.exists():
            return ChannelPause()
        data = json.loads(self.state_path.read_text(encoding='utf-8'))
        if (data.get('version') != VERSION or data.get('login') != REAL_LOGIN
                or data.get('server') != REAL_SERVER):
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
        self.offset = data['offset']
        return model

    def refresh(self, provider, *, now=None, force=False):
        now = time.time() if now is None else now
        if not force and now < self.next_check:
            return
        self.next_check = now + 1
        try:
            cfg = read_config(self.config_path)
            changed = cfg != self.config
            self.config = cfg
            if not cfg['enabled']:
                self.error = None
                self.next_market = 0
                return
            if not force and not changed and now < self.next_market and not self.error:
                self.next_check = min(self.next_check, self.next_market)
                return
            tick = provider.mt5.symbol_info_tick('XAUUSD')
            stamp = float(getattr(tick, 'time', 0))
            offset = round((stamp - now) / 3600) * 3600
            if abs(offset) > 14 * 3600 or not 0 <= now + offset - stamp <= 30:
                raise ValueError('Relogio/tick XAUUSD sem confirmacao recente')
            broker_now = now + offset
            if self.offset is not None and self.offset != offset:
                raise ValueError('Relogio do broker mudou; verificar continuidade M5')
            if self.model is None:
                self.model = self._restore()
            if self.offset is not None and self.offset != offset:
                raise ValueError('Relogio persistido diverge do broker')
            last = self.model.bars[-1]['time'] if self.model.bars else None
            count = 5000 if last is None else max(30, int((broker_now - last) / 300) + 2)
            if count > 10000:
                raise ValueError('Lacuna longa no filtro; reconciliacao de historico necessaria')
            rows = provider.get_recent_candles('XAUUSD', 'M5', count)
            bars = [bar_dict(row) for row in rows]
            if any(a['time'] >= b['time'] for a, b in zip(bars, bars[1:])):
                raise ValueError('Janela M5 duplicada ou fora de ordem')
            closed = [b for b in bars if b['time'] + 300 <= broker_now]
            expected = int(broker_now // 300) * 300 - 300
            if len(closed) < 20 or closed[-1]['time'] != expected:
                raise ValueError('Janela M5 incompleta ou desatualizada')
            if last is not None:
                overlap = next((b for b in closed if b['time'] == last), None)
                if overlap != self.model.bars[-1]:
                    raise ValueError('Historico M5 mudou ou perdeu continuidade')
            # Work on a copy: failed persistence must not make an unrecorded
            # release visible to entry decisions.
            model = ChannelPause(**asdict(self.model))
            for bar in closed:
                if last is None or bar['time'] > last:
                    model.advance(bar)
            write_json(self.state_path, dict(version=VERSION, login=REAL_LOGIN,
                       server=REAL_SERVER, model=asdict(model), offset=offset,
                       updated_at=datetime.fromtimestamp(now, timezone.utc).isoformat()))
            self.model, self.offset, self.checked = model, offset, now
            self.error = None
            self.next_market = (expected + 600) - offset
            self.next_check = min(self.next_check, self.next_market)
        except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RuntimeError) as exc:
            self.error = str(exc)
            self.next_market = 0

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
        return dict(version=VERSION, enabled=self.config['enabled'],
                    state='DATA_UNAVAILABLE' if self.error else 'DISABLED' if not self.config['enabled']
                    else 'PAUSED' if self.model and self.model.active else 'READY',
                    error=self.error, atr=self.model.atr if self.model else None,
                    frozen_atr=self.model.anchor if self.model else None,
                    sma_touched=self.model.touched if self.model else False,
                    last_closed_m5=self.model.bars[-1]['time'] if self.model and self.model.bars else None)


def entry_rejection(provider, symbol, signal_time):
    guard = getattr(provider, '_gold_volatility_guard', None)
    if guard is None:
        guard = GoldVolatilityGuard()
        provider._gold_volatility_guard = guard
    return guard.rejection(provider, symbol, signal_time)
