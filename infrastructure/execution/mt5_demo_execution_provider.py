"""Adaptador MT5 compartilhado entre Demo e Real explicitamente configurada."""

from __future__ import annotations
from core.execution_log_storage import execution_log_path

import importlib
import json
import os
import re
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from application.operational_audit import audited_submit, append_record
from domain.contracts.execution_order import ExecutionOrder
from domain.contracts.execution_result import ExecutionResult
from application.model15_xau_m5_breakout import MODEL_15_ID
from application.model7_lab_alternative_markets import MODEL_7_ID, MODEL_7_SCOPE
from application.model16_xau_m5_price_ema_breakout import MODEL_16_ID
from application.model23_basket_accumulator import (
    MODEL_23_ID,
    is_model23,
    model23_entry_type,
    model23_entry_type_token,
    model23_order_comment,
    model23_position_entry_type_token,
    model23_position_matches,
    model23_position_source,
    model23_source_model_id,
)
from application.model29_basket_accumulator import (
    MODEL_29_ID, MODEL_29_SOURCE_NUMBERS, is_model29, model29_entry_type, model29_entry_type_token,
    model29_order_comment, model29_position_entry_type_token,
    model29_position_matches, model29_position_source, model29_source_model_id,
)
from application.model24_xau_basket import (
    MODEL_24_ID,
    is_model24,
    model24_order_comment,
)
from application.model25_multi_asset_rsi50_basket import (
    MODEL_25_ID,
    MODEL_25_SOURCE_MODEL_IDS,
    is_model25,
    model25_order_comment,
    model25_position_source,
    model25_source_model_id,
)
from application.model26_xau_m5_smart_money import (
    MODEL_26_ID,
    MODEL_26_SYMBOL,
    MODEL_26_TIMEFRAME,
    consume_model26_exhaustion_alert,
    is_model26,
)
from application.model27_mirror_m26 import (
    MODEL_27_ID,
    MODEL_27_SYMBOL,
    MODEL_27_TIMEFRAME,
    is_model27,
)
from application.model3_xau_m5_rsi50_flip import MODEL_3_ID
from application.model8_xau_m5_sma_rsi_reentry import MODEL_8_ID, MODEL_8_SYMBOL
from application.xau_m5_sma_rsi_model_family import (
    XAU_IMPROVED_REENTRY_MODEL_IDS,
    XAU_ALL_TREND_FILTER_MODEL_IDS as XAU_TREND_FILTER_MODEL_IDS,
    xau_model_requires_target,
)
from application.forex_m5_sma_rsi_model_family import FOREX_SMA_RSI_MODEL_IDS
from domain.operational_model_policy import (
    is_dynamic_exit_operational_model,
    is_retired_operational_model,
)
from domain.contracts.dynamic_exit_demo_sl import DynamicExitDemoSLExecutionResult
from core.jsonl_tail import read_last_text_lines
from core.mt5_execution_account import MT5ExecutionAccount
from core.mt5_permissions import read_permissions, permissions_allowed, permissions_label
from core.mt5_external_process_gate import (
    get_mt5_external_cache,
    mt5_external_process_slot,
    set_mt5_external_cache,
)
from core.mt5_process_probe import resolve_mt5_terminal_path, terminate_process_tree
from application.model30_learning import (
    is_model30, paired_submit, model30_comment, MODEL_30_MAGIC,
)


_MT5_ORDER_SEND_LOCK = threading.Lock()
MAX_OPERATIONAL_MODELS_PER_SYMBOL = 22
MAX_MODEL23_POSITIONS_PER_SYMBOL = 64
KNOWN_MODEL_COMMENTS = frozenset(f"M{index}" for index in range(1, 31))
INDEPENDENT_SMA_RSI_MODEL_IDS = frozenset(
    {
        MODEL_8_ID,
        *XAU_TREND_FILTER_MODEL_IDS,
        *FOREX_SMA_RSI_MODEL_IDS,
    }
)


def _is_basket_model(value: object) -> bool:
    return is_model23(value) or is_model29(value) or is_model24(value) or is_model25(value) or is_model30(value)


@dataclass(frozen=True)
class _ExecutionSendException:
    error: Exception


@dataclass
class MT5DemoExecutionProvider:
    """Ordens normalizadas; nome legado preservado para integracao existente."""

    mt5: Any | None = None
    magic: int = 260629
    deviation: int = 20
    log_path: Path = field(
        default_factory=execution_log_path
    )
    management_log_path: Path = field(
        default_factory=lambda: Path(".traderia") / "mt5_stop_management.jsonl"
    )
    operational_model_state_path: Path | None = None
    execution_account: MT5ExecutionAccount = field(default_factory=MT5ExecutionAccount.from_env)
    _environment_account: MT5ExecutionAccount = field(
        default_factory=MT5ExecutionAccount.from_env, init=False, repr=False,
    )
    external_read_cache: dict[str, tuple[float, dict[str, Any]]] = field(
        default_factory=dict,
        repr=False,
    )
    execution_log_cache: list[dict[str, Any]] | None = field(
        default=None,
        init=False,
        repr=False,
    )
    execution_log_cache_signature: tuple[int, int] | None = field(
        default=None,
        init=False,
        repr=False,
    )
    model23_legacy_entry_type_cache: dict[int, str] | None = field(
        default=None,
        init=False,
        repr=False,
    )

    def __post_init__(self) -> None:
        if self.mt5 is None:
            self.mt5 = importlib.import_module("MetaTrader5")


    def has_open_position(self, symbol: str) -> bool:
        """Consulta posicoes abertas para impedir duplicidade por simbolo."""
        if self._external_reads_enabled():
            payload = self._external_mt5_read("positions", symbol=symbol)
            return True if not bool(payload.get("ok")) else bool(payload.get("rows"))
        initialize_check = self._initialize_check()
        if initialize_check is not None:
            return True
        positions = self.mt5.positions_get(symbol=symbol)
        return bool(positions)

    def has_open_position_for_model(
        self,
        symbol: str,
        operational_model: str,
    ) -> bool:
        """Consulta posicao aberta do mesmo simbolo e modelo operacional."""
        if is_model29(operational_model):
            return self._has_open_position_for_model29(symbol, operational_model)
        global_model23_source = is_model23(operational_model)
        query_symbol = "" if global_model23_source else symbol
        if self._external_reads_enabled():
            payload = self._external_mt5_read("positions", symbol=query_symbol)
            if not bool(payload.get("ok")):
                return True
            positions = [
                SimpleNamespace(**dict(row)) for row in payload.get("rows", [])
            ]
        else:
            initialize_check = self._initialize_check()
            if initialize_check is not None:
                return True
            positions = list(
                self.mt5.positions_get()
                if global_model23_source
                else self.mt5.positions_get(symbol=symbol)
                or []
            )
        if global_model23_source:
            source_model = model23_source_model_id(operational_model)
            if source_model == "N/D":
                return True
            for position in positions:
                if not model23_position_matches(position):
                    continue
                if model23_position_source(position) == source_model:
                    return True
            return False
        if _is_basket_model(operational_model):
            if len(positions) >= MAX_MODEL23_POSITIONS_PER_SYMBOL:
                return True
            for position in positions:
                comment = str(getattr(position, "comment", "") or "").upper()
                if not (KNOWN_MODEL_COMMENTS & set(comment.split())):
                    return True
            return False
        if len(positions) >= MAX_OPERATIONAL_MODELS_PER_SYMBOL:
            return True
        expected = self._model_comment(operational_model)
        for position in positions:
            comment = str(getattr(position, "comment", "") or "").upper()
            model_tokens = KNOWN_MODEL_COMMENTS & set(comment.split())
            if expected in model_tokens:
                return True
            # Posicao manual (ou de origem nao identificada) no mesmo simbolo
            # nao pode receber uma segunda ordem automatica. Somente uma
            # posicao TraderIA claramente marcada como outro modelo pode
            # coexistir no ativo.
            if not model_tokens:
                return True
        return False

    def has_open_position_for_model_entry_type(
        self,
        order: ExecutionOrder,
    ) -> bool:
        """Gate antecipado M23 com a mesma chave atomica do envio final."""
        if is_model29(getattr(order, "operational_model", "")):
            if self._external_reads_enabled():
                return False
            return self._model29_source_position_preflight(order) is not None
        if not is_model23(getattr(order, "operational_model", "")):
            return self.has_open_position_for_model(
                order.symbol,
                getattr(order, "operational_model", ""),
            )
        return self._model23_source_position_preflight(order) is not None

    def get_open_position(self, symbol: str) -> object | None:
        """Retorna a primeira posicao aberta do simbolo em conta demo."""
        if self._external_reads_enabled():
            positions = self._external_positions(symbol)
            return positions[0] if positions else None
        initialize_check = self._initialize_check()
        if initialize_check is not None:
            return None
        positions = self.mt5.positions_get(symbol=symbol) or []
        return positions[0] if positions else None

    def get_open_position_by_ticket(self, symbol: str, ticket: int) -> object | None:
        """Retorna a posicao aberta exata pelo ticket."""
        if self._external_reads_enabled():
            return next(
                (
                    position
                    for position in self._external_positions(symbol)
                    if int(getattr(position, "ticket", 0) or 0) == int(ticket or 0)
                ),
                None,
            )
        initialize_check = self._initialize_check()
        if initialize_check is not None:
            return None
        return self._find_position(str(symbol or "").upper(), int(ticket or 0))

    def list_open_positions(self) -> list[object]:
        """Lista posicoes abertas para gestao por ticket/modelo."""
        if self._external_reads_enabled():
            return self._external_positions("")
        initialize_check = self._initialize_check()
        if initialize_check is not None:
            raise RuntimeError(
                "MT5 indisponivel para leitura das posicoes abertas: "
                f"{initialize_check.message}"
            )
        return list(self.mt5.positions_get() or [])

    def model24_reentry_target_exit_confirmed(
        self,
        *,
        symbol: str,
        side: str,
        target_price: float,
        since: str,
    ) -> bool:
        """Confirma read-only um negocio de saida M24 encerrado por TP."""
        if self._external_reads_enabled():
            payload = self._external_mt5_read(
                "history_deals",
                symbol=str(symbol or "").upper(),
                since=str(since or ""),
            )
            if not bool(payload.get("ok")):
                return False
            deals = [SimpleNamespace(**dict(row)) for row in payload.get("rows", [])]
        else:
            initialize_check = self._initialize_check()
            if initialize_check is not None:
                return False
            history_get = getattr(self.mt5, "history_deals_get", None)
            if not callable(history_get):
                return False
            start = self._iso_datetime_or_default(since)
            end = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=1)
            deals = list(history_get(start, end) or [])
        normalized_symbol = str(symbol or "").upper()
        normalized_side = str(side or "").upper()
        target = float(target_price or 0.0)
        tolerance = max(0.05, abs(target) * 0.00001)
        exit_entries = {
            value
            for value in (
                getattr(self.mt5, "DEAL_ENTRY_OUT", None),
                getattr(self.mt5, "DEAL_ENTRY_OUT_BY", None),
            )
            if value is not None
        }
        tp_reason = getattr(self.mt5, "DEAL_REASON_TP", None)
        expected_close_type = (
            getattr(self.mt5, "DEAL_TYPE_SELL", None)
            if normalized_side == "BUY"
            else getattr(self.mt5, "DEAL_TYPE_BUY", None)
        )
        reentry_position_ids = {
            int(getattr(deal, "position_id", 0) or 0)
            for deal in deals
            if {"M24", "REENTRY"}.issubset(
                set(str(getattr(deal, "comment", "") or "").upper().split())
            )
            and int(getattr(deal, "position_id", 0) or 0) > 0
        }
        for deal in reversed(deals):
            if str(getattr(deal, "symbol", "") or "").upper() != normalized_symbol:
                continue
            reason_is_tp = bool(getattr(deal, "reason_is_tp", False)) or (
                tp_reason is not None and getattr(deal, "reason", None) == tp_reason
            )
            entry_is_exit = bool(getattr(deal, "entry_is_exit", False)) or (
                bool(exit_entries) and getattr(deal, "entry", None) in exit_entries
            )
            if not reason_is_tp or not entry_is_exit:
                continue
            if (
                expected_close_type is not None
                and getattr(deal, "type", None) != expected_close_type
            ):
                continue
            try:
                deal_price = float(getattr(deal, "price", 0.0) or 0.0)
            except (TypeError, ValueError):
                continue
            if abs(deal_price - target) > tolerance:
                continue
            comment_tokens = set(
                str(getattr(deal, "comment", "") or "").upper().split()
            )
            position_id = int(getattr(deal, "position_id", 0) or 0)
            related_reentry = {"M24", "REENTRY"}.issubset(comment_tokens) or (
                position_id > 0 and position_id in reentry_position_ids
            )
            if not related_reentry:
                continue
            return True
        return False

    @staticmethod
    def _iso_datetime_or_default(value: object) -> datetime:
        text = str(value or "").strip().replace("Z", "+00:00")
        try:
            parsed = datetime.fromisoformat(text)
            if parsed.tzinfo is not None:
                parsed = parsed.astimezone().replace(tzinfo=None)
            return parsed
        except (TypeError, ValueError):
            return datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)

    def get_current_price(self, symbol: str) -> float | None:
        """Retorna preco atual read-only para validacao de SL."""
        if self._external_reads_enabled():
            payload = self._external_mt5_read("tick", symbol=symbol)
            bid = self._positive_float(payload.get("bid"))
            ask = self._positive_float(payload.get("ask"))
            if bid is not None and ask is not None:
                return (bid + ask) / 2.0
            return bid if bid is not None else ask
        initialize_check = self._initialize_check()
        if initialize_check is not None:
            return None
        tick = self.mt5.symbol_info_tick(symbol)
        if tick is None:
            return None
        bid = self._positive_float(getattr(tick, "bid", None))
        ask = self._positive_float(getattr(tick, "ask", None))
        if bid is not None and ask is not None:
            return (bid + ask) / 2.0
        return bid if bid is not None else ask

    def get_recent_candles(
        self,
        symbol: str,
        timeframe: str,
        limit: int,
    ) -> list[object]:
        """Retorna candles MT5 recentes em modo read-only."""
        if self._external_reads_enabled():
            payload = self._external_mt5_read(
                "candles",
                symbol=symbol,
                timeframe=timeframe,
                limit=max(int(limit), 1),
            )
            return [SimpleNamespace(**dict(row)) for row in payload.get("rows", [])]
        initialize_check = self._initialize_check()
        if initialize_check is not None:
            return []
        copy_rates = getattr(self.mt5, "copy_rates_from_pos", None)
        if not callable(copy_rates):
            return []
        timeframe_value = getattr(self.mt5, f"TIMEFRAME_{str(timeframe).upper()}", None)
        if timeframe_value is None:
            return []
        try:
            rates = copy_rates(symbol, timeframe_value, 0, max(int(limit), 1))
        except Exception:  # noqa: BLE001 - provider externo MT5
            return []
        if rates is None:
            return []
        return list(rates)

    def get_gold_filter_boundaries(self) -> list[object]:
        """Prior closed and current forming M5, from the existing Demo connection."""
        rates = self.mt5.copy_rates_from_pos("XAUUSD", self.mt5.TIMEFRAME_M5, 0, 2)
        if rates is None or len(rates) != 2:
            raise RuntimeError("Limites da janela M5 do MT5 indisponiveis")
        return list(rates)

    def get_gold_filter_candles(self, limit: int, *, fresh: bool = False) -> list[object]:
        """Bounded read for the filter; never promote a cached forming candle."""
        if self._external_reads_enabled():
            account = self.mt5.account_info()
            payload = self._external_mt5_read(
                "candles", symbol="XAUUSD", timeframe="M5", limit=limit,
                closed_only=True, expected_login=getattr(account, "login", None),
                expected_server=getattr(account, "server", None),
                _fresh=fresh, _timeout_seconds=2.0,
            )
            if not payload.get("ok"):
                raise RuntimeError("Leitura fechada M5 do filtro indisponivel")
            return [SimpleNamespace(**dict(row)) for row in payload.get("rows", [])]
        rates = self.mt5.copy_rates_from_pos("XAUUSD", self.mt5.TIMEFRAME_M5, 1, limit)
        if rates is None:
            raise RuntimeError("Leitura fechada M5 do filtro indisponivel")
        return list(rates)

    def _external_reads_enabled(self) -> bool:
        return (
            os.getenv("TRADERIA_MT5_EXECUTION_READ_EXTERNAL_PROCESS_ENABLED", "0")
            .strip()
            == "1"
        )

    def _external_positions(self, symbol: str) -> list[object]:
        payload = self._external_mt5_read("positions", symbol=symbol)
        if not bool(payload.get("ok")):
            raise RuntimeError(
                "Sonda MT5 nao confirmou a leitura das posicoes abertas."
            )
        return [SimpleNamespace(**dict(row)) for row in payload.get("rows", [])]

    def _external_mt5_read(self, action: str, *, _fresh: bool = False, _timeout_seconds: float | None = None, **kwargs: Any) -> dict[str, Any]:
        request = {
            "action": str(action),
            "terminal_path": resolve_mt5_terminal_path(),
            **kwargs,
        }
        cache_key = json.dumps(request, sort_keys=True, default=str)
        shared_cache_key = f"execution_read:{cache_key}"
        cached = self.external_read_cache.get(cache_key)
        ttl = max(
            float(os.getenv("TRADERIA_MT5_EXECUTION_READ_CACHE_SECONDS", "2")),
            0.0,
        )
        if not _fresh and cached and time.monotonic() - cached[0] <= ttl:
            return dict(cached[1])
        shared = None if _fresh else get_mt5_external_cache(shared_cache_key, ttl_seconds=ttl)
        if isinstance(shared, dict):
            # Keep the shared cache's original age; do not renew its lifetime
            # merely by copying it into this adapter.
            return dict(shared)
        code = r'''
import json
import sys

request = json.loads(sys.argv[1])
import MetaTrader5 as mt5

path = request.get("terminal_path")
initialize_options = {"path": path} if path else {}
if "portable" in request:
    initialize_options["portable"] = bool(request["portable"])
ok = bool(mt5.initialize(**initialize_options))
if not ok:
    print(json.dumps({"ok": False, "rows": [], "message": str(mt5.last_error())}))
    raise SystemExit(0)

if request.get("closed_only"):
    account = mt5.account_info()
    if (not account or account.login != request.get("expected_login")
            or account.server != request.get("expected_server") or account.trade_mode != 0):
        mt5.shutdown()
        print(json.dumps({"ok": False, "rows": [], "message": "Demo identity mismatch"}))
        raise SystemExit(0)
action = request.get("action")
if action == "positions":
    symbol = str(request.get("symbol") or "")
    values = mt5.positions_get(symbol=symbol) if symbol else mt5.positions_get()
    rows = [item._asdict() for item in (values or [])]
    payload = {"ok": True, "rows": rows}
elif action == "tick":
    tick = mt5.symbol_info_tick(str(request.get("symbol") or ""))
    payload = {"ok": tick is not None, **(tick._asdict() if tick else {})}
elif action == "candles":
    timeframe = getattr(mt5, "TIMEFRAME_" + str(request.get("timeframe") or "M1").upper(), None)
    rates = None if timeframe is None else mt5.copy_rates_from_pos(
        str(request.get("symbol") or ""),
        timeframe,
        1 if request.get("closed_only") else 0,
        max(int(request.get("limit") or 1), 1),
    )
    rows = []
    for rate in (list(rates) if rates is not None else []):
        rows.append({
            "time": int(rate["time"]),
            "open": float(rate["open"]),
            "high": float(rate["high"]),
            "low": float(rate["low"]),
            "close": float(rate["close"]),
            "tick_volume": int(rate["tick_volume"]),
        })
    payload = {"ok": True, "rows": rows}
elif action == "m29_sequence":
    from datetime import datetime, timezone, timedelta
    account = mt5.account_info()
    # Some terminals timestamp deals in broker time ahead of UTC. Query a
    # generous upper bound so already executed recent closures are not lost.
    # MT5 returns actual deals only; open positions remain excluded by callers.
    values = mt5.history_deals_get(datetime(2026, 7, 1, tzinfo=timezone.utc), datetime.now(timezone.utc) + timedelta(days=1))
    positions = mt5.positions_get()
    payload = {
        "ok": account is not None and values is not None and positions is not None,
        "account": (account._asdict() if account else {}),
        "rows": [item._asdict() for item in (values or [])],
        "open_positions": [item._asdict() for item in (positions or [])],
    }
elif action == "history_deals":
    from datetime import datetime, timedelta, timezone
    since_text = str(request.get("since") or "").replace("Z", "+00:00")
    try:
        start = datetime.fromisoformat(since_text)
        if start.tzinfo is not None:
            start = start.astimezone().replace(tzinfo=None)
    except (TypeError, ValueError):
        start = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)
    end = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=1)
    values = mt5.history_deals_get(start, end)
    symbol = str(request.get("symbol") or "").upper()
    rows = []
    exit_entries = {
        value for value in (
            getattr(mt5, "DEAL_ENTRY_OUT", None),
            getattr(mt5, "DEAL_ENTRY_OUT_BY", None),
        ) if value is not None
    }
    tp_reason = getattr(mt5, "DEAL_REASON_TP", None)
    for item in (values or []):
        row = item._asdict()
        if symbol and str(row.get("symbol") or "").upper() != symbol:
            continue
        row["reason_is_tp"] = tp_reason is not None and row.get("reason") == tp_reason
        row["entry_is_exit"] = bool(exit_entries) and row.get("entry") in exit_entries
        rows.append(row)
    payload = {"ok": True, "rows": rows}
else:
    payload = {"ok": False, "rows": [], "message": "unknown action"}
print(json.dumps(payload, default=str))
mt5.shutdown()
'''
        creationflags = (
            getattr(subprocess, "CREATE_NO_WINDOW", 0)
            if sys.platform.startswith("win")
            else 0
        )
        process: subprocess.Popen[str] | None = None
        timeout_seconds = max(
            float(os.getenv("TRADERIA_MT5_EXECUTION_READ_TIMEOUT_SECONDS", "5")),
            1.0,
        )
        if _timeout_seconds is not None:
            timeout_seconds = min(timeout_seconds, max(0.1, _timeout_seconds))
        # Risk reads may wait for an in-flight operational query, but queueing
        # and the new native read share one deadline. Never use stale positions.
        deadline = time.monotonic() + timeout_seconds
        slot_timeout = timeout_seconds if action == "positions" else min(timeout_seconds, 1.0)
        with mt5_external_process_slot(timeout=slot_timeout) as acquired:
            if not acquired:
                return self._external_read_unavailable(action, "MT5_READ_BUSY", cached)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return self._external_read_unavailable(action, "MT5_READ_TIMEOUT", cached)
            try:
                process = subprocess.Popen(
                    [sys.executable, "-c", code, json.dumps(request)],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    creationflags=creationflags,
                )
                stdout, _stderr = process.communicate(timeout=remaining)
            except (OSError, subprocess.TimeoutExpired) as exc:
                if process is not None:
                    terminate_process_tree(process)
                reason = "MT5_READ_TIMEOUT" if isinstance(exc, subprocess.TimeoutExpired) else "MT5_READ_FAILED"
                return self._external_read_unavailable(action, reason, cached)
        output = (stdout or "").strip().splitlines()
        if not output:
            return {"ok": False, "rows": []}
        try:
            payload = dict(json.loads(output[-1]))
        except (json.JSONDecodeError, TypeError, ValueError):
            return {"ok": False, "rows": []}
        self.external_read_cache[cache_key] = (time.monotonic(), payload)
        set_mt5_external_cache(shared_cache_key, payload)
        if action == 'm29_sequence':
            from application.supervisor_observations import publish
            publish(action, payload)
        return payload

    def _external_read_unavailable(self, action: str, reason: str, cached=None) -> dict[str, Any]:
        """Never authorize execution from a stale snapshot after a read failure."""
        import logging
        age = max(0.0, time.monotonic() - cached[0]) if cached else None
        logging.getLogger(__name__).warning(
            "MT5 read unavailable action=%s reason=%s discarded_cache_age_seconds=%s",
            action, reason, round(age, 3) if age is not None else None,
        )
        return {"ok": False, "rows": [], "reason": reason,
                "stale_cache_discarded": cached is not None,
                "discarded_cache_age_seconds": age}

    def get_atr(
        self,
        symbol: str,
        timeframe: str,
        period: int,
    ) -> float | None:
        """Calcula ATR simples a partir de candles recentes quando possivel."""
        candles = self.get_recent_candles(symbol, timeframe, max(int(period) + 1, 2))
        if len(candles) < 2:
            return None
        true_ranges: list[float] = []
        for previous, current in zip(candles, candles[1:]):
            high = self._candle_value(current, "high")
            low = self._candle_value(current, "low")
            previous_close = self._candle_value(previous, "close")
            if high is None or low is None or previous_close is None:
                return None
            true_ranges.append(
                max(
                    high - low,
                    abs(high - previous_close),
                    abs(low - previous_close),
                )
            )
        if not true_ranges:
            return None
        return sum(true_ranges[-int(period):]) / min(len(true_ranges), int(period))

    def modify_position_sl(
        self,
        symbol: str,
        ticket: int,
        new_stop: float,
    ) -> DynamicExitDemoSLExecutionResult:
        """Porta generica para alterar somente SL de posicao MT5 Demo."""
        initialize_check = self._initialize_check()
        if initialize_check is not None:
            created_at = datetime.now().astimezone().isoformat()
            return self._assisted_sl_result(
                symbol=str(symbol or "").upper(),
                ticket=ticket,
                side="N/D",
                requested_stop=new_stop,
                created_at=created_at,
                message=initialize_check.message,
                rejection_reasons=(initialize_check.message,),
            )
        position = self._find_position(str(symbol or "").upper(), int(ticket or 0))
        if position is None:
            created_at = datetime.now().astimezone().isoformat()
            return self._assisted_sl_result(
                symbol=str(symbol or "").upper(),
                ticket=ticket,
                side="N/D",
                requested_stop=new_stop,
                created_at=created_at,
                message="Posicao demo nao encontrada para modificar SL.",
                rejection_reasons=("Posicao demo nao encontrada.",),
            )
        side = self._position_side(position, {})
        return self.modify_demo_position_stop_loss(
            symbol=str(symbol or "").upper(),
            ticket=int(ticket or 0),
            side=side,
            requested_stop=float(new_stop),
            decision_key="POSITION_MANAGER",
        )

    def modify_position_tp(
        self,
        symbol: str,
        ticket: int,
        new_target: float,
    ) -> ExecutionResult:
        """Atualiza somente o TP em conta Demo, preservando o SL atual."""
        normalized_symbol = str(symbol or "").upper()
        initialize_check = self._initialize_check()
        if initialize_check is not None:
            return initialize_check
        demo_check = self._demo_account_check()
        if demo_check is not None:
            return demo_check
        symbol_check = self._ensure_symbol(normalized_symbol)
        if symbol_check is not None:
            return symbol_check
        position = self._find_position(normalized_symbol, int(ticket or 0))
        if position is None:
            return ExecutionResult(False, "REJECTED", "Posicao demo nao encontrada para modificar TP.")
        current_stop = float(getattr(position, "sl", 0.0) or 0.0)
        current_target = float(getattr(position, "tp", 0.0) or 0.0)
        requested_target = max(0.0, float(new_target or 0.0))
        request = {
            "action": self.mt5.TRADE_ACTION_SLTP,
            "position": int(ticket),
            "symbol": normalized_symbol,
            "sl": current_stop,
            "tp": requested_target,
            "magic": self.magic,
            "comment": "TraderIA PM TP",
        }
        response = self._order_send(request)
        result = self._result_from_response(response)
        self._write_management_log(
            {
                "timestamp": datetime.now().astimezone().isoformat(),
                "type": "POSITION_MANAGER_TARGET_UPDATE",
                "symbol": normalized_symbol,
                "ticket": int(ticket),
                "old_target": current_target,
                "new_target": requested_target,
                "stop_preserved": current_stop,
                "accepted": result.accepted,
                "status": result.status,
                "message": result.message,
                "error_code": result.error_code,
            }
        )
        return result

    def modify_position_sltp(
        self,
        symbol: str,
        ticket: int,
        new_stop: float,
        new_target: float,
    ) -> ExecutionResult:
        """Reposiciona SL e TP juntos em conta Demo numa unica requisicao MT5."""
        normalized_symbol = str(symbol or "").upper()
        initialize_check = self._initialize_check()
        if initialize_check is not None:
            return initialize_check
        demo_check = self._demo_account_check()
        if demo_check is not None:
            return demo_check
        symbol_check = self._ensure_symbol(normalized_symbol)
        if symbol_check is not None:
            return symbol_check
        position = self._find_position(normalized_symbol, int(ticket or 0))
        if position is None:
            return ExecutionResult(
                False,
                "REJECTED",
                "Posicao demo nao encontrada para reposicionar SL/TP.",
            )
        old_stop = float(getattr(position, "sl", 0.0) or 0.0)
        old_target = float(getattr(position, "tp", 0.0) or 0.0)
        requested_stop = max(0.0, float(new_stop or 0.0))
        requested_target = max(0.0, float(new_target or 0.0))
        request = {
            "action": self.mt5.TRADE_ACTION_SLTP,
            "position": int(ticket),
            "symbol": normalized_symbol,
            "sl": requested_stop,
            "tp": requested_target,
            "magic": self.magic,
            "comment": "TraderIA M24 range",
        }
        response = self._order_send(request)
        result = self._result_from_response(response)
        self._write_management_log(
            {
                "timestamp": datetime.now().astimezone().isoformat(),
                "type": "POSITION_MANAGER_RANGE_UPDATE",
                "symbol": normalized_symbol,
                "ticket": int(ticket),
                "old_stop": old_stop,
                "new_stop": requested_stop,
                "old_target": old_target,
                "new_target": requested_target,
                "accepted": result.accepted,
                "status": result.status,
                "message": result.message,
                "error_code": result.error_code,
            }
        )
        return result

    def close_position(
        self,
        *,
        symbol: str,
        ticket: int,
        side: str,
        volume: float,
        reason: str,
    ) -> ExecutionResult:
        """Fecha posicao existente em conta demo usando ordem oposta."""
        normalized_symbol = str(symbol or "").upper()
        normalized_side = str(side or "").upper()
        created_at = datetime.now().astimezone().isoformat()
        initialize_check = self._initialize_check()
        if initialize_check is not None:
            self._write_management_log(
                self._close_log_payload(
                    created_at,
                    normalized_symbol,
                    ticket,
                    normalized_side,
                    volume,
                    reason,
                    initialize_check,
                    submitted=False,
                )
            )
            return initialize_check
        demo_check = self._demo_account_check()
        if demo_check is not None:
            self._write_management_log(
                self._close_log_payload(
                    created_at,
                    normalized_symbol,
                    ticket,
                    normalized_side,
                    volume,
                    reason,
                    demo_check,
                    submitted=False,
                )
            )
            return demo_check
        symbol_check = self._ensure_symbol(normalized_symbol)
        if symbol_check is not None:
            self._write_management_log(
                self._close_log_payload(
                    created_at,
                    normalized_symbol,
                    ticket,
                    normalized_side,
                    volume,
                    reason,
                    symbol_check,
                    submitted=False,
                )
            )
            return symbol_check
        position = self._find_position(normalized_symbol, int(ticket or 0))
        if position is None:
            result = ExecutionResult(
                accepted=False,
                status="REJECTED",
                message="Posicao demo nao encontrada para fechamento.",
            )
            self._write_management_log(
                self._close_log_payload(
                    created_at,
                    normalized_symbol,
                    ticket,
                    normalized_side,
                    volume,
                    reason,
                    result,
                    submitted=False,
                )
            )
            return result
        position_side = self._position_side(position, {"decision": normalized_side})
        if normalized_side not in {"BUY", "SELL"} or position_side != normalized_side:
            result = ExecutionResult(
                accepted=False,
                status="REJECTED",
                message="Lado informado nao confere com posicao MT5.",
            )
            self._write_management_log(
                self._close_log_payload(
                    created_at,
                    normalized_symbol,
                    ticket,
                    normalized_side,
                    volume,
                    reason,
                    result,
                    submitted=False,
                )
            )
            return result
        close_volume = float(volume or getattr(position, "volume", 0.0) or 0.0)
        if close_volume <= 0.0:
            result = ExecutionResult(
                accepted=False,
                status="REJECTED",
                message="Volume invalido para fechamento demo.",
            )
            self._write_management_log(
                self._close_log_payload(
                    created_at,
                    normalized_symbol,
                    ticket,
                    normalized_side,
                    volume,
                    reason,
                    result,
                    submitted=False,
                )
            )
            return result
        tick = self.mt5.symbol_info_tick(normalized_symbol)
        if tick is None:
            result = ExecutionResult(
                accepted=False,
                status="REJECTED",
                message="Tick indisponivel para fechamento demo.",
            )
            self._write_management_log(
                self._close_log_payload(
                    created_at,
                    normalized_symbol,
                    ticket,
                    normalized_side,
                    close_volume,
                    reason,
                    result,
                    submitted=False,
                )
            )
            return result
        close_type = (
            self.mt5.ORDER_TYPE_SELL
            if normalized_side == "BUY"
            else self.mt5.ORDER_TYPE_BUY
        )
        price = (
            self._positive_float(getattr(tick, "bid", None))
            if normalized_side == "BUY"
            else self._positive_float(getattr(tick, "ask", None))
        )
        if price is None:
            result = ExecutionResult(
                accepted=False,
                status="REJECTED",
                message="Preco indisponivel para fechamento demo.",
            )
            self._write_management_log(
                self._close_log_payload(
                    created_at,
                    normalized_symbol,
                    ticket,
                    normalized_side,
                    close_volume,
                    reason,
                    result,
                    submitted=False,
                )
            )
            return result
        request = {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "position": int(ticket),
            "symbol": normalized_symbol,
            "volume": close_volume,
            "type": close_type,
            "price": float(price),
            "deviation": self.deviation,
            "magic": self.magic,
            "comment": "TraderIA PM EXIT",
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }
        order_check = self._order_check(request)
        if order_check is not None and not self._order_check_passed(order_check):
            result = ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=self._order_check_message(order_check),
                error_code=self._order_check_retcode(order_check),
            )
            self._write_management_log(
                self._close_log_payload(
                    created_at,
                    normalized_symbol,
                    ticket,
                    normalized_side,
                    close_volume,
                    reason,
                    result,
                    submitted=False,
                    price=float(price),
                    order_check=order_check,
                )
            )
            return result
        response = self._order_send(request)
        result = self._result_from_response(response, order_check=order_check)
        self._write_management_log(
            self._close_log_payload(
                created_at,
                normalized_symbol,
                ticket,
                normalized_side,
                close_volume,
                reason,
                result,
                submitted=True,
                price=float(price),
                order_check=order_check,
            )
        )
        return result

    @audited_submit
    @paired_submit
    def submit_order(self, order: ExecutionOrder) -> ExecutionResult:
        """Converte ExecutionOrder em request MT5 para a conta configurada."""
        from application.demo_gold_volatility import entry_rejection as gold_entry_rejection
        gold_error = gold_entry_rejection(self, order)
        if gold_error:
            return ExecutionResult(False, 'REJECTED', gold_error)
        if self.execution_account.mode == 'REAL' and os.getenv('TRADERIA_REAL_FOLLOW_DEMO') == '1':
            from application.demo_real_follower import validation_error
            error = validation_error(self, order)
            if error:
                return ExecutionResult(False, 'REJECTED', error)
        from core.real_account_sizing import volume_error
        sizing_error = volume_error(order, self.execution_account.mode)
        if sizing_error:
            result = ExecutionResult(False, "REJECTED", sizing_error)
            self._write_log(order, result)
            return result
        selection_check = self._operational_selection_preflight(order)
        if selection_check is not None:
            self._write_log(order, selection_check)
            return selection_check

        retirement_check = self._retired_model_preflight(order)
        if retirement_check is not None:
            self._write_log(order, retirement_check)
            return retirement_check

        xau_route_scope_check = self._xau_route_scope_preflight(order)
        if xau_route_scope_check is not None:
            self._write_log(order, xau_route_scope_check)
            return xau_route_scope_check

        native_indicator_check = self._native_indicator_source_preflight(order)
        if native_indicator_check is not None:
            self._write_log(order, native_indicator_check)
            return native_indicator_check

        initialize_check = self._initialize_check()
        if initialize_check is not None:
            self._write_log(order, initialize_check)
            return initialize_check

        demo_check = self._demo_account_check()
        if demo_check is not None:
            self._write_log(order, demo_check)
            return demo_check

        symbol_check = self._ensure_symbol(order.symbol)
        if symbol_check is not None:
            self._write_log(order, symbol_check)
            return symbol_check

        book_check = self._entry_book_check(order.symbol)
        if book_check is not None:
            self._write_log(order, book_check)
            return book_check

        duplicate_rejection = self._duplicate_plan_preflight(order)
        if duplicate_rejection is not None:
            self._write_log(order, duplicate_rejection)
            return duplicate_rejection
        position_rejection = self._open_position_model_limit_preflight(order)
        if position_rejection is not None:
            self._write_log(order, position_rejection)
            return position_rejection

        tick = self.mt5.symbol_info_tick(order.symbol)
        if tick is None:
            result = ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=f"Tick indisponivel para {order.symbol}.",
            )
            self._write_log(order, result)
            return result

        stop_target_rejection = self._stop_target_preflight(order, tick)
        if stop_target_rejection is not None:
            self._write_log(order, stop_target_rejection)
            return stop_target_rejection
        with _MT5_ORDER_SEND_LOCK:
            # Rele a selecao dentro do mesmo lock do order_send. Isso fecha a
            # janela em que um plano antigo poderia atravessar apos o usuario
            # trocar as caixas no Dashboard.
            if self.execution_account.mode == 'REAL' and os.getenv('TRADERIA_REAL_FOLLOW_DEMO') == '1':
                from application.demo_real_follower import validation_error
                error = validation_error(self, order)
                if error:
                    return ExecutionResult(False, 'REJECTED', error)
            account_check = self._demo_account_check()
            if account_check is not None:
                self._write_log(order, account_check)
                return account_check
            from application.source_channel_gate import order_error as reinforcement_order_error
            reinforcement_error = reinforcement_order_error(self, order)
            if reinforcement_error:
                result = ExecutionResult(False, "REJECTED", reinforcement_error)
                self._write_log(order, result)
                return result
            book_check = self._entry_book_check(order.symbol)
            if book_check is not None:
                self._write_log(order, book_check)
                return book_check
            selection_check = self._operational_selection_preflight(order)
            if selection_check is not None:
                self._write_log(order, selection_check)
                return selection_check
            duplicate_rejection = self._duplicate_plan_preflight(order)
            if duplicate_rejection is not None:
                self._write_log(order, duplicate_rejection)
                return duplicate_rejection
            position_rejection = self._open_position_model_limit_preflight(order)
            if position_rejection is not None:
                self._write_log(order, position_rejection)
                return position_rejection
            tick = self.mt5.symbol_info_tick(order.symbol)
            if tick is None:
                result = ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=f"Tick indisponivel para {order.symbol}.",
                )
                self._write_log(order, result)
                return result
            stop_target_rejection = self._stop_target_preflight(order, tick)
            if stop_target_rejection is not None:
                self._write_log(order, stop_target_rejection)
                return stop_target_rejection
            pending_transition_rejection = (
                self._model29_pending_source_preflight_locked(order)
                if is_model29(getattr(order, "operational_model", "")) else
                self._model23_pending_source_preflight_locked(order)
            )
            if pending_transition_rejection is not None:
                self._write_log(order, pending_transition_rejection)
                return pending_transition_rejection
            pending_transition_rejection = (
                self._model24_pending_transition_preflight_locked(order)
            )
            if pending_transition_rejection is not None:
                self._write_log(order, pending_transition_rejection)
                return pending_transition_rejection
            pending_transition_rejection = (
                self._model25_pending_transition_preflight_locked(order)
            )
            if pending_transition_rejection is not None:
                self._write_log(order, pending_transition_rejection)
                return pending_transition_rejection
            request = self._request(order, tick)
            from application.gold_mirror_reinforcement import protect_request
            try:
                order, request = protect_request(self, order, request)
            except Exception as exc:
                result = ExecutionResult(False, "REJECTED", "Defesa RR1 indisponivel: " + str(exc))
                self._write_log(order, result)
                return result
            if is_model30(order.operational_model):
                request["magic"] = MODEL_30_MAGIC
            from application.model23_fixed_loss_stop import protected_request as protect_m23
            from application.source_channel_gate import current_reinforcement, loss_limit
            financial_limit = loss_limit(order)
            try:
                protected_order = order
                if is_model30(order.operational_model) or current_reinforcement(order):
                    protected_order = replace(order, operational_model="MODELO_23_BASKET_ACCUMULATOR_SOURCE_M7")
                request = protect_m23(protected_order, request, self.mt5, limit_usd=financial_limit)
            except Exception as exc:
                result = ExecutionResult(accepted=False, status="REJECTED",
                    message=f"Defesa financeira M23 indisponivel: {exc}")
                self._write_log(order, result)
                return result
            if float(request["sl"]) != float(order.stop):
                from dataclasses import replace as replace_m23
                snapshot = dict(order.plan_snapshot or {})
                snapshot.update(m23_structural_stop=order.stop,
                    m23_fixed_loss_limit_usd=financial_limit, m23_applied_stop=request["sl"], stop=request["sl"])
                order = replace_m23(order, stop=float(request["sl"]), plan_snapshot=snapshot)
            from application.model29_fixed_loss_stop import protected_request
            try:
                request = protected_request(order, request, self.mt5)
            except Exception as exc:
                result = ExecutionResult(accepted=False, status="REJECTED",
                    message=f"Defesa financeira M29 indisponivel: {exc}")
                self._write_log(order, result)
                return result
            if float(request["sl"]) != float(order.stop):
                snapshot = dict(order.plan_snapshot or {})
                snapshot.update(m29_structural_stop=order.stop,
                    m29_fixed_loss_limit_usd=financial_limit, m29_applied_stop=request["sl"], stop=request["sl"])
                order = replace(order, stop=float(request["sl"]), plan_snapshot=snapshot)
            from application.real_one_tick_target import adjust_request
            original_tp = request.get("tp")
            request = adjust_request(
                self, order, request, tick,
                enabled=os.getenv("TRADERIA_REAL_TP_ONE_TICK") == "1",
            )
            if request.get("tp") != original_tp:
                snapshot = dict(order.plan_snapshot or {})
                snapshot["real_one_tick_tp"] = {"original": original_tp, "applied": request["tp"]}
                order = replace(order, plan_snapshot=snapshot)
            order_check = self._order_check(request)
            if order_check is not None and not self._order_check_passed(order_check):
                result = ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=self._order_check_message(order_check),
                    error_code=self._order_check_retcode(order_check),
                )
                self._write_log(order, result)
                return result
            gold_error = gold_entry_rejection(self, order)
            if gold_error:
                result = ExecutionResult(False, 'REJECTED', gold_error)
                self._write_log(order, result)
                return result
            pending_replacement = self._replace_pending_stop_order_locked(order)
            if pending_replacement is not None:
                self._write_log(order, pending_replacement)
                return pending_replacement
            try:
                self._m30_effective_request = dict(request)
                self._parallel_source_order = order
                self._parallel_intent = None
                response = self._checked_order_send(request)
            except Exception as exc:  # noqa: BLE001 - ponte externa MT5
                response = _ExecutionSendException(exc)
            finally:
                self._parallel_source_order = None
            result = self._result_from_response(response, order_check=order_check)
            if getattr(self, '_parallel_intent', None):
                try:
                    from application.parallel_account_dispatch import finish
                    finish(self._parallel_intent, result)
                except Exception:
                    from application.operational_audit import event
                    event('Despacho paralelo', 'PENDENTE', 'Resultado Demo nao persistido na correlacao; nao reenviar. Consultar journal e MT5.')
            self._write_log(order, result)
            if (
                result.accepted
                and is_model26(getattr(order, "operational_model", ""))
                and self._model26_order_route(order) == "EXH"
            ):
                consume_model26_exhaustion_alert(order.side)
            return result

    def _operational_selection_preflight(
        self,
        order: ExecutionOrder,
    ) -> ExecutionResult | None:
        """Bloqueia no provider qualquer modelo fora da selecao persistida."""
        if is_model30(order.operational_model):
            from application.model30_learning import enabled, risk_ready
            from application.model23_basket_accumulator import model23_entry_gate
            from application.learning_store import ROOT
            allowed, reason = model23_entry_gate((order.plan_snapshot or {}).get("candle_time"),
                                                 ROOT / ".traderia" / "model30_basket_state.json")
            if enabled() and allowed and risk_ready():
                return None
            return ExecutionResult(False, "REJECTED", "M30 desabilitado ou rodada bloqueada: " + reason)
        state_path = self.operational_model_state_path
        if state_path is None:
            return None
        try:
            payload = json.loads(state_path.read_text(encoding="utf-8"))
            raw_selections = list(dict(payload).get("selections") or [])
        except (OSError, TypeError, ValueError, json.JSONDecodeError):
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=(
                    "Envio bloqueado: selecao operacional persistida ausente "
                    "ou invalida. Aplique novamente os modelos no Dashboard."
                ),
            )

        selected_keys = {
            self._operational_selection_key(value)
            for value in raw_selections
            if str(value or "").strip()
        }
        order_model = str(getattr(order, "operational_model", "") or "").upper()
        order_key = self._operational_selection_key(order_model)
        if order_key and order_key in selected_keys:
            return None
        return ExecutionResult(
            accepted=False,
            status="REJECTED",
            message=(
                "Envio bloqueado pelo gate final de selecao: "
                f"{order_key or order_model or 'MODELO_N/D'} nao esta marcado "
                f"({', '.join(sorted(selected_keys)) or 'nenhum modelo'})."
            ),
        )

    def _operational_selection_key(self, value: object) -> str:
        normalized = str(value or "").upper()
        if is_model29(normalized):
            return "M29"
        if is_model23(normalized) or normalized == MODEL_23_ID:
            return "M23"
        if is_model24(normalized) or normalized == MODEL_24_ID:
            return "M24"
        if is_model25(normalized) or normalized == MODEL_25_ID:
            return "M25"
        return self._model_comment(normalized)

    def apply_stop_management_from_signals(
        self,
        signals: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Aplica gestao de stop em posicoes demo abertas a partir do plano do Lab."""
        initialize_check = self._initialize_check()
        if initialize_check is not None:
            return [
                {
                    "status": "REJECTED",
                    "message": initialize_check.message,
                }
            ]
        demo_check = self._demo_account_check()
        if demo_check is not None:
            return [
                {
                    "status": "REJECTED",
                    "message": demo_check.message,
                }
            ]

        signal_by_symbol = {
            str(signal.get("symbol", "")).upper(): signal
            for signal in signals
            if signal.get("symbol")
        }
        results: list[dict[str, Any]] = []
        positions = self.mt5.positions_get() or []
        for position in positions:
            symbol = str(getattr(position, "symbol", "") or "").upper()
            signal = signal_by_symbol.get(symbol)
            if signal is None:
                continue
            update = self._managed_stop_update(position, signal)
            if update is None:
                continue
            response = self._checked_order_send(update["request"])
            result = self._result_from_response(response)
            payload = {
                "timestamp": datetime.now().astimezone().isoformat(),
                "symbol": symbol,
                "ticket": update["ticket"],
                "policy": update["policy"],
                "old_stop": update["old_stop"],
                "new_stop": update["new_stop"],
                "target": update["target"],
                "accepted": result.accepted,
                "status": result.status,
                "message": result.message,
                "error_code": result.error_code,
            }
            self._write_management_log(payload)
            results.append(payload)
        return results

    def modify_demo_position_stop_loss(
        self,
        *,
        symbol: str,
        ticket: int,
        side: str,
        requested_stop: float,
        decision_key: str = "N/D",
    ) -> DynamicExitDemoSLExecutionResult:
        """Modifica somente SL de posicao existente em conta MT5 Demo."""
        created_at = datetime.now().astimezone().isoformat()
        normalized_symbol = str(symbol or "").upper()
        normalized_side = str(side or "").upper()
        initialize_check = self._initialize_check()
        if initialize_check is not None:
            return self._assisted_sl_result(
                symbol=normalized_symbol,
                ticket=ticket,
                side=normalized_side,
                requested_stop=requested_stop,
                created_at=created_at,
                message=initialize_check.message,
                rejection_reasons=(initialize_check.message,),
            )
        demo_check = self._demo_account_check()
        if demo_check is not None:
            return self._assisted_sl_result(
                symbol=normalized_symbol,
                ticket=ticket,
                side=normalized_side,
                requested_stop=requested_stop,
                created_at=created_at,
                message=demo_check.message,
                rejection_reasons=(demo_check.message,),
            )
        symbol_check = self._ensure_symbol(normalized_symbol)
        if symbol_check is not None:
            return self._assisted_sl_result(
                symbol=normalized_symbol,
                ticket=ticket,
                side=normalized_side,
                requested_stop=requested_stop,
                created_at=created_at,
                message=symbol_check.message,
                rejection_reasons=(symbol_check.message,),
            )
        position = self._find_position(normalized_symbol, int(ticket or 0))
        if position is None:
            return self._assisted_sl_result(
                symbol=normalized_symbol,
                ticket=ticket,
                side=normalized_side,
                requested_stop=requested_stop,
                created_at=created_at,
                message="Posicao demo nao encontrada para ticket informado.",
                rejection_reasons=("Posicao demo nao encontrada.",),
            )
        position_side = self._position_side(position, {"decision": normalized_side})
        if normalized_side not in {"BUY", "SELL"} or position_side != normalized_side:
            return self._assisted_sl_result(
                symbol=normalized_symbol,
                ticket=ticket,
                side=normalized_side,
                requested_stop=requested_stop,
                created_at=created_at,
                message="Lado informado nao confere com posicao MT5.",
                rejection_reasons=("Lado da posicao nao confere.",),
            )
        current_stop = self._positive_float(getattr(position, "sl", None))
        if current_stop is None:
            return self._assisted_sl_result(
                symbol=normalized_symbol,
                ticket=ticket,
                side=normalized_side,
                requested_stop=requested_stop,
                created_at=created_at,
                message="Stop atual ausente na posicao MT5.",
                rejection_reasons=("Stop atual ausente.",),
            )
        target = self._positive_float(getattr(position, "tp", None)) or 0.0
        tick = self.mt5.symbol_info_tick(normalized_symbol)
        if tick is None:
            return self._assisted_sl_result(
                symbol=normalized_symbol,
                ticket=ticket,
                side=normalized_side,
                requested_stop=requested_stop,
                previous_stop=current_stop,
                created_at=created_at,
                message="Tick indisponivel para revalidar SL assistido.",
                rejection_reasons=("Tick indisponivel.",),
            )
        current_price = (
            self._positive_float(getattr(tick, "bid", None))
            if normalized_side == "BUY"
            else self._positive_float(getattr(tick, "ask", None))
        )
        if current_price is None:
            return self._assisted_sl_result(
                symbol=normalized_symbol,
                ticket=ticket,
                side=normalized_side,
                requested_stop=requested_stop,
                previous_stop=current_stop,
                created_at=created_at,
                message="Preco atual indisponivel para revalidar SL assistido.",
                rejection_reasons=("Preco atual ausente.",),
            )
        requested = self._positive_float(requested_stop)
        if requested is None:
            return self._assisted_sl_result(
                symbol=normalized_symbol,
                ticket=ticket,
                side=normalized_side,
                requested_stop=requested_stop,
                previous_stop=current_stop,
                created_at=created_at,
                message="SL solicitado invalido.",
                rejection_reasons=("SL solicitado invalido.",),
            )
        rejection_reasons = self._assisted_sl_rejections(
            normalized_side,
            requested,
            current_stop,
            current_price,
        )
        if rejection_reasons:
            return self._assisted_sl_result(
                symbol=normalized_symbol,
                ticket=ticket,
                side=normalized_side,
                requested_stop=requested,
                previous_stop=current_stop,
                created_at=created_at,
                message="Gate final MT5 rejeitou SL assistido.",
                rejection_reasons=tuple(rejection_reasons),
            )
        request = {
            "action": self.mt5.TRADE_ACTION_SLTP,
            "position": int(ticket),
            "symbol": normalized_symbol,
            "sl": float(requested),
            "tp": float(target),
            "magic": self.magic,
            "comment": "TraderIA PM SL",
        }
        response = self._order_send(request)
        result = self._result_from_response(response)
        payload = {
            "timestamp": created_at,
            "type": "ASSISTED_DYNAMIC_EXIT_SL",
            "symbol": normalized_symbol,
            "ticket": int(ticket),
            "side": normalized_side,
            "decision_key": decision_key,
            "old_stop": current_stop,
            "new_stop": requested,
            "target_preserved": target,
            "submitted": True,
            "success": result.accepted,
            "retcode": result.error_code,
            "message": result.message,
        }
        self._write_management_log(payload)
        return DynamicExitDemoSLExecutionResult(
            symbol=normalized_symbol,
            ticket=int(ticket),
            side=normalized_side,
            requested_stop=requested,
            previous_stop=current_stop,
            new_stop=requested if result.accepted else None,
            allowed=True,
            submitted=True,
            success=result.accepted,
            retcode=str(result.error_code or "DONE"),
            message=result.message,
            rejection_reasons=(),
            created_at=created_at,
        )

    def _managed_stop_update(
        self,
        position: object,
        signal: dict[str, Any],
    ) -> dict[str, Any] | None:
        policy = str(signal.get("stop_management") or "FIXED_STOP").upper()
        if policy not in {"BREAK_EVEN", "ATR_TRAILING_STOP"}:
            return None

        side = self._position_side(position, signal)
        entry = self._positive_float(getattr(position, "price_open", None))
        if entry is None:
            entry = self._positive_float(signal.get("entry"))
        current_stop = self._positive_float(getattr(position, "sl", None))
        if entry is None or current_stop is None:
            return None

        tick = self.mt5.symbol_info_tick(str(getattr(position, "symbol", "")))
        if tick is None:
            return None
        current_price = (
            self._positive_float(getattr(tick, "bid", None))
            if side == "BUY"
            else self._positive_float(getattr(tick, "ask", None))
        )
        if current_price is None:
            return None

        candidate_stop = (
            self._break_even_stop(side, entry, current_stop, current_price, signal)
            if policy == "BREAK_EVEN"
            else self._atr_trailing_stop(side, current_stop, current_price, signal)
        )
        if candidate_stop is None:
            return None
        if not self._is_better_stop(side, candidate_stop, current_stop):
            return None
        if not self._is_stop_before_market(side, candidate_stop, current_price):
            return None

        target = self._positive_float(getattr(position, "tp", None))
        if target is None:
            target = self._positive_float(signal.get("target")) or 0.0
        ticket = int(getattr(position, "ticket", 0) or 0)
        return {
            "ticket": ticket,
            "policy": policy,
            "old_stop": current_stop,
            "new_stop": candidate_stop,
            "target": target,
            "request": {
                "action": self.mt5.TRADE_ACTION_SLTP,
                "position": ticket,
                "symbol": str(getattr(position, "symbol", "")),
                "sl": float(candidate_stop),
                "tp": float(target),
                "magic": self.magic,
                "comment": f"TraderIA {policy}",
            },
        }

    def _break_even_stop(
        self,
        side: str,
        entry: float,
        current_stop: float,
        current_price: float,
        signal: dict[str, Any],
    ) -> float | None:
        parameters = signal.get("stop_management_parameters") or {}
        trigger_rr = self._positive_float(parameters.get("break_even_trigger_rr")) or 1.0
        offset_pips = self._non_negative_float(
            parameters.get("break_even_offset_pips")
        )
        pip = self._pip_size(str(signal.get("symbol") or ""))
        initial_risk = abs(entry - current_stop)
        if initial_risk <= 0.0:
            return None
        favorable_move = current_price - entry if side == "BUY" else entry - current_price
        if favorable_move < initial_risk * trigger_rr:
            return None
        offset = offset_pips * pip
        return entry + offset if side == "BUY" else entry - offset

    def _atr_trailing_stop(
        self,
        side: str,
        current_stop: float,
        current_price: float,
        signal: dict[str, Any],
    ) -> float | None:
        indicators = signal.get("market_indicators") or {}
        atr = self._positive_float(indicators.get("atr"))
        if atr is None:
            return None
        parameters = signal.get("stop_management_parameters") or {}
        factor = self._positive_float(parameters.get("atr_trailing_factor")) or 2.0
        if side == "BUY":
            return current_price - atr * factor
        return current_price + atr * factor

    def _position_side(self, position: object, signal: dict[str, Any]) -> str:
        buy_type = getattr(self.mt5, "POSITION_TYPE_BUY", 0)
        sell_type = getattr(self.mt5, "POSITION_TYPE_SELL", 1)
        position_type = getattr(position, "type", None)
        if position_type == buy_type:
            return "BUY"
        if position_type == sell_type:
            return "SELL"
        decision = str(signal.get("decision") or "BUY").upper()
        return "SELL" if decision == "SELL" else "BUY"

    def _is_better_stop(self, side: str, candidate: float, current: float) -> bool:
        epsilon = 1e-10
        if side == "BUY":
            return candidate > current + epsilon
        return candidate < current - epsilon

    def _is_stop_before_market(
        self,
        side: str,
        candidate: float,
        current_price: float,
    ) -> bool:
        if side == "BUY":
            return candidate < current_price
        return candidate > current_price

    def _find_position(self, symbol: str, ticket: int) -> object | None:
        if ticket <= 0:
            return None
        positions = self.mt5.positions_get(symbol=symbol) or []
        for position in positions:
            if int(getattr(position, "ticket", 0) or 0) == int(ticket):
                return position
        return None

    def _assisted_sl_rejections(
        self,
        side: str,
        requested_stop: float,
        current_stop: float,
        current_price: float,
    ) -> list[str]:
        reasons: list[str] = []
        if not self._is_better_stop(side, requested_stop, current_stop):
            reasons.append("SL solicitado nao melhora o risco.")
        if not self._is_stop_before_market(side, requested_stop, current_price):
            reasons.append("SL solicitado cruza ou encosta no preco atual.")
        if abs(float(requested_stop) - float(current_stop)) < 0.00001:
            reasons.append("Diferenca de SL irrelevante.")
        return reasons

    def _assisted_sl_result(
        self,
        *,
        symbol: str,
        ticket: int | None,
        side: str,
        requested_stop: float | None,
        created_at: str,
        message: str,
        rejection_reasons: tuple[str, ...],
        previous_stop: float | None = None,
    ) -> DynamicExitDemoSLExecutionResult:
        result = DynamicExitDemoSLExecutionResult(
            symbol=symbol,
            ticket=ticket,
            side=side,
            requested_stop=requested_stop,
            previous_stop=previous_stop,
            allowed=False,
            submitted=False,
            success=False,
            retcode="REJECTED",
            message=message,
            rejection_reasons=rejection_reasons,
            created_at=created_at,
        )
        self._write_management_log(
            {
                "timestamp": created_at,
                "type": "ASSISTED_DYNAMIC_EXIT_SL",
                "symbol": symbol,
                "ticket": ticket,
                "side": side,
                "requested_stop": requested_stop,
                "submitted": False,
                "success": False,
                "message": message,
                "rejection_reasons": list(rejection_reasons),
            }
        )
        return result

    def _close_log_payload(
        self,
        timestamp: str,
        symbol: str,
        ticket: int | None,
        side: str,
        volume: float,
        reason: str,
        result: ExecutionResult,
        *,
        submitted: bool,
        price: float | None = None,
        order_check: object | None = None,
    ) -> dict[str, Any]:
        return {
            "timestamp": timestamp,
            "type": "POSITION_MANAGER_CLOSE",
            "symbol": symbol,
            "ticket": ticket,
            "side": side,
            "volume": volume,
            "reason": reason,
            "submitted": submitted,
            "success": result.accepted,
            "status": result.status,
            "message": result.message,
            "price": price,
            "error_code": result.error_code,
            "order_check_retcode": self._order_check_retcode(order_check),
            "order_check_comment": self._order_check_comment(order_check),
            "mt5_last_error": self._last_error_payload(),
        }

    def _positive_float(self, value: object) -> float | None:
        try:
            parsed = float(value)
        except (TypeError, ValueError):
            return None
        if parsed <= 0.0:
            return None
        return parsed

    def _candle_value(self, candle: object, key: str) -> float | None:
        if isinstance(candle, dict):
            return self._positive_float(candle.get(key))
        try:
            value = candle[key]  # type: ignore[index]
        except (KeyError, IndexError, TypeError):
            value = getattr(candle, key, None)
        return self._positive_float(value)

    def _non_negative_float(self, value: object) -> float:
        try:
            parsed = float(value)
        except (TypeError, ValueError):
            return 0.0
        return max(parsed, 0.0)

    def _pip_size(self, symbol: str) -> float:
        return 0.01 if str(symbol).upper().endswith("JPY") else 0.0001

    def _initialize_check(self) -> ExecutionResult | None:
        expected_path = self.execution_account.terminal_path
        if expected_path and not Path(expected_path).is_file():
            return ExecutionResult(
                accepted=False, status="REJECTED",
                message="Terminal MT5 configurado nao existe; descoberta automatica bloqueada.",
            )
        terminal_info = getattr(self.mt5, "terminal_info", None)
        account_info = getattr(self.mt5, "account_info", None)
        if callable(terminal_info) and callable(account_info):
            try:
                terminal = terminal_info()
                account = account_info()
            except (OSError, RuntimeError, ValueError, TypeError):
                terminal = None
                account = None
            if (
                terminal is not None
                and account is not None
                and getattr(terminal, "connected", None) is True
                and (
                    not expected_path or os.path.normcase(str(getattr(terminal, "path", "")))
                    == os.path.normcase(str(Path(expected_path).parent))
                )
            ):
                return None
        initialize = getattr(self.mt5, "initialize", None)
        terminal_path = expected_path or resolve_mt5_terminal_path(os.getenv("MT5_PATH"))
        arguments = {"path": terminal_path} if terminal_path else {}
        if os.getenv("MT5_PORTABLE") == "1":
            arguments["portable"] = True
        initialized = True
        if callable(initialize):
            try:
                initialized = bool(initialize(**arguments))
            except TypeError:
                initialized = False if expected_path else bool(initialize())
        if not initialized:
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message="MT5 initialize() falhou para execucao demo.",
            )
        return None

    def _demo_account_check(self) -> ExecutionResult | None:
        if MT5ExecutionAccount.from_env() != self._environment_account:
            return ExecutionResult(
                accepted=False, status="REJECTED",
                message="Configuracao da conta mudou; executor anterior desautorizado.",
            )
        try:
            account = self.mt5.account_info()
        except Exception:  # noqa: BLE001 - external account metadata
            account = None
        if account is None:
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message="Conta MT5 indisponivel. " + permissions_label(read_permissions(self.mt5)),
            )
        rejection = self.execution_account.rejection(self.mt5, account)
        if rejection is not None:
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=rejection + " " + permissions_label(read_permissions(self.mt5)),
            )
        return None

    def _entry_book_check(self, symbol: str) -> ExecutionResult | None:
        for name in ("positions_get", "orders_get"):
            reader = getattr(self.mt5, name, None)
            try:
                values = reader(symbol=symbol) if callable(reader) else None
            except Exception:  # noqa: BLE001 - external broker state
                values = None
            if values is None:
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=f"Entrada bloqueada: {name} indisponivel para {symbol}.",
                )
        return None

    def _ensure_symbol(self, symbol: str) -> ExecutionResult | None:
        info = self.mt5.symbol_info(symbol)
        if info is None:
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=f"Simbolo {symbol} indisponivel no MT5.",
            )
        if not bool(getattr(info, "visible", True)):
            if not bool(self.mt5.symbol_select(symbol, True)):
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=f"Simbolo {symbol} nao pode ser selecionado.",
                )
        return None

    def _request(self, order: ExecutionOrder, tick: object) -> dict[str, object]:
        side = order.side.upper()
        if self._is_pending_order(order) and not self._model26_stop_already_crossed(
            order, tick
        ):
            is_limit = self._is_pending_limit_order(order)
            order_type = (
                getattr(self.mt5, "ORDER_TYPE_BUY_LIMIT")
                if is_limit and side == "BUY"
                else getattr(self.mt5, "ORDER_TYPE_SELL_LIMIT")
                if is_limit
                else self.mt5.ORDER_TYPE_BUY_STOP
                if side == "BUY"
                else self.mt5.ORDER_TYPE_SELL_STOP
            )
            request: dict[str, object] = {
                "action": self.mt5.TRADE_ACTION_PENDING,
                "symbol": order.symbol,
                "volume": float(order.quantity),
                "type": order_type,
                "price": float(order.entry_price),
                "sl": float(order.stop),
                "tp": 0.0 if self._is_no_target_model(order) else float(order.target),
                "deviation": self.deviation,
                "magic": self.magic,
                "comment": self._order_comment(order),
                "type_time": self.mt5.ORDER_TIME_GTC,
                "type_filling": getattr(
                    self.mt5,
                    "ORDER_FILLING_RETURN",
                    self.mt5.ORDER_FILLING_IOC,
                ),
            }
            expiration = self._pending_stop_expiration(
                order,
                server_now=getattr(tick, "time", None),
            )
            specified = getattr(self.mt5, "ORDER_TIME_SPECIFIED", None)
            if expiration is not None and specified is not None:
                request["type_time"] = specified
                request["expiration"] = expiration
            return request
        order_type = (
            self.mt5.ORDER_TYPE_BUY if side == "BUY" else self.mt5.ORDER_TYPE_SELL
        )
        price = float(getattr(tick, "ask") if side == "BUY" else getattr(tick, "bid"))
        target = self._effective_order_target(order, price)
        return {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "symbol": order.symbol,
            "volume": float(order.quantity),
            "type": order_type,
            "price": price,
            "sl": float(order.stop),
            "tp": 0.0 if self._is_no_target_model(order) else float(target or 0.0),
            "deviation": self.deviation,
            "magic": self.magic,
            "comment": self._order_comment(order),
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }

    def _stop_target_preflight(
        self,
        order: ExecutionOrder,
        tick: object,
    ) -> ExecutionResult | None:
        """Rejeita plano stale antes do MT5 retornar Invalid stops."""
        side = str(order.side or "").upper()
        bid = self._positive_float(getattr(tick, "bid", None))
        ask = self._positive_float(getattr(tick, "ask", None))
        price = ask if side == "BUY" else bid
        stop = self._positive_float(getattr(order, "stop", None))
        target = self._effective_order_target(order, price or 0.0)
        if price is None:
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=f"Preco executavel indisponivel para {order.symbol}.",
            )
        no_target = self._is_no_target_model(order)
        if stop is None or (target is None and not no_target):
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message="Stop Loss e Take Profit invalidos para envio MT5 Demo.",
            )
        if self._is_pending_order(order) and not self._model26_stop_already_crossed(
            order, tick
        ):
            model_label = self._order_comment(order)
            is_limit = self._is_pending_limit_order(order)
            entry = self._positive_float(getattr(order, "entry_price", None))
            server_now = self._positive_float(getattr(tick, "time", None))
            expiration = self._pending_stop_expiration(
                order,
                server_now=server_now,
            )
            comparison_time = int(server_now if server_now is not None else time.time())
            if expiration is not None and expiration <= comparison_time + 1:
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=f"{model_label}: candle M5 expirou antes do envio da ordem pendente.",
                )
            if entry is None or bid is None or ask is None:
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=f"{model_label}: preco de gatilho indisponivel para ordem pendente.",
                )
            minimum_distance = self._minimum_stop_distance(order.symbol)
            valid_buy = (
                entry < ask and stop < entry and (ask - entry) >= minimum_distance
                if is_limit
                else entry > ask and stop < entry and (entry - ask) >= minimum_distance
            )
            if side == "BUY" and not valid_buy:
                order_label = "BUY LIMIT" if is_limit else "BUY STOP"
                location = "abaixo" if is_limit else "acima"
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=(
                        f"{model_label} {order_label} invalida: gatilho deve estar "
                        f"{location} do ask e o SL abaixo da entrada."
                    ),
                    executed_price=ask,
                )
            valid_sell = (
                entry > bid and entry < stop and (entry - bid) >= minimum_distance
                if is_limit
                else entry < bid and entry < stop and (bid - entry) >= minimum_distance
            )
            if side == "SELL" and not valid_sell:
                order_label = "SELL LIMIT" if is_limit else "SELL STOP"
                location = "acima" if is_limit else "abaixo"
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=(
                        f"{model_label} {order_label} invalida: gatilho deve estar "
                        f"{location} do bid e o SL acima da entrada."
                    ),
                    executed_price=bid,
                )
            if is_limit and not no_target:
                target_is_valid = (
                    float(target) > entry
                    if side == "BUY"
                    else float(target) < entry
                )
                if not target_is_valid:
                    return ExecutionResult(
                        accepted=False,
                        status="REJECTED",
                        message=(
                            f"{model_label}: TP estrutural esta do lado invalido "
                            f"para {side} LIMIT."
                        ),
                    )
            if side not in {"BUY", "SELL"}:
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=f"Direcao invalida para ordem pendente {model_label}.",
                )
            return None
        if side == "BUY" and (
            bid is None
            or ask is None
            or not (stop < bid)
            or (not no_target and not (ask < float(target)))
        ):
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=(
                    "Plano MT5 Demo stale: preco atual tornou SL/TP invalidos "
                    f"para BUY (SL {stop:.6f} < bid {bid or 0.0:.6f}; "
                    f"ask {ask or 0.0:.6f} < TP {float(target or 0.0):.6f})."
                ),
                executed_price=price,
            )
        if side == "SELL" and (
            bid is None
            or ask is None
            or not (ask < stop)
            or (not no_target and not (float(target) < bid))
        ):
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=(
                    "Plano MT5 Demo stale: preco atual tornou SL/TP invalidos "
                    f"para SELL (TP {float(target or 0.0):.6f} < bid {bid or 0.0:.6f}; "
                    f"ask {ask or 0.0:.6f} < SL {stop:.6f})."
                ),
                executed_price=price,
            )
        if side not in {"BUY", "SELL"}:
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message="Direcao invalida para envio MT5 Demo.",
            )
        minimum_distance = self._minimum_stop_distance(order.symbol)
        if minimum_distance > 0.0:
            stop_distance = abs(float(price) - float(stop))
            target_distance = (
                abs(float(target) - float(price))
                if target is not None and not no_target
                else minimum_distance
            )
            if stop_distance < minimum_distance or (
                not no_target and target_distance < minimum_distance
            ):
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=(
                        "Plano MT5 Demo rejeitado antes do envio: SL/TP abaixo da "
                        f"distancia minima do broker para {order.symbol} "
                        f"(min {minimum_distance:.6f}; "
                        f"dist SL {stop_distance:.6f}; dist TP {target_distance:.6f})."
                    ),
                    executed_price=price,
                )
        return None

    def _effective_order_target(
        self,
        order: ExecutionOrder,
        execution_price: float,
    ) -> float | None:
        """Compatibilidade com snapshots antigos de TP fixo M24."""
        target = self._positive_float(getattr(order, "target", None))
        if (
            not is_model24(getattr(order, "operational_model", ""))
            or self._is_pending_order(order)
        ):
            return target
        # O contrato V16 nao reancora INITIAL nem CONTINUATION: ambos carregam
        # o preco absoluto do plano (a CONTINUATION atual nao possui TP).
        return target

    def _is_no_target_model(self, order: ExecutionOrder) -> bool:
        snapshot = dict(getattr(order, "plan_snapshot", None) or {})
        parameters = dict(snapshot.get("stop_management_parameters") or {})
        if is_model30(order.operational_model):
            return not bool(self._positive_float(parameters.get("m30_effective_target")))
        if is_model24(getattr(order, "operational_model", "")):
            return not (
                bool(parameters.get("m24_individual_target_enabled"))
                and self._positive_float(getattr(order, "target", None)) is not None
            )
        if is_model25(getattr(order, "operational_model", "")):
            source_model = self._source_operational_model(order)
            if source_model in MODEL_25_SOURCE_MODEL_IDS:
                return self._model_uses_no_target(
                    source_model,
                    self._entry_order_type(order),
                )
            return not (
                str(parameters.get("m25_entry_role") or "").upper()
                in {"REENTRY", "STRUCTURAL_REENTRY"}
                and bool(parameters.get("m25_individual_target_enabled"))
                and self._positive_float(getattr(order, "target", None)) is not None
            )
        if (
            (is_model23(getattr(order, "operational_model", ""))
             and bool(parameters.get("m23_structural_target_enabled"))
             or is_model29(getattr(order, "operational_model", ""))
             and bool(parameters.get("m29_structural_target_enabled") or parameters.get("m29_mirrored")))
            and self._positive_float(getattr(order, "target", None)) is not None
        ):
            return False
        if is_model26(getattr(order, "operational_model", "")):
            return str(parameters.get("active_signal_kind") or "").upper() != "LATERALIZATION"
        model = self._effective_operational_model(order)
        return self._model_uses_no_target(model, self._entry_order_type(order))

    @staticmethod
    def _model_uses_no_target(model: str, entry_order_type: object) -> bool:
        if is_model26(model):
            return str(entry_order_type or "").upper() == "MARKET"
        if model in XAU_IMPROVED_REENTRY_MODEL_IDS:
            return not xau_model_requires_target(model, entry_order_type)
        return model in {
            MODEL_3_ID,
            MODEL_8_ID,
            MODEL_15_ID,
            MODEL_16_ID,
            *XAU_TREND_FILTER_MODEL_IDS,
            *FOREX_SMA_RSI_MODEL_IDS,
        }

    @staticmethod
    def _entry_order_type(order: ExecutionOrder) -> str:
        snapshot = dict(getattr(order, "plan_snapshot", None) or {})
        parameters = dict(snapshot.get("stop_management_parameters") or {})
        return str(parameters.get("active_entry_order_type") or "").upper()

    @staticmethod
    def _source_operational_model(order: ExecutionOrder) -> str:
        snapshot = dict(getattr(order, "plan_snapshot", None) or {})
        parameters = dict(snapshot.get("stop_management_parameters") or {})
        return str(parameters.get("source_operational_model") or "").upper()

    def _effective_operational_model(self, order: ExecutionOrder) -> str:
        model = str(getattr(order, "operational_model", "") or "").upper()
        if not _is_basket_model(model):
            return model
        return self._source_operational_model(order) or model

    def _is_pending_stop_order(self, order: ExecutionOrder) -> bool:
        # O M24 autonomo usa ``M24_PROPRIO`` como fonte de auditoria. Essa
        # identidade nao pertence a familia legada M8/M18-M22, mas o tipo de
        # ordem continua sendo parte do contrato canonico do proprio M24.
        # Resolva-o antes de trocar o modelo pela fonte para impedir que uma
        # REENTRY BUY_STOP/SELL_STOP seja executada indevidamente a mercado.
        if is_model24(getattr(order, "operational_model", "")):
            return self._entry_order_type(order) in {
                "BUY_STOP",
                "SELL_STOP",
            }
        model = self._effective_operational_model(order)
        if is_model26(model):
            return self._entry_order_type(order) in {"BUY_STOP", "SELL_STOP"}
        if is_model27(model):
            return self._entry_order_type(order) in {"BUY_STOP", "SELL_STOP"}
        if model in {MODEL_15_ID, MODEL_16_ID}:
            return True
        if model not in {
            MODEL_8_ID,
            *XAU_TREND_FILTER_MODEL_IDS,
            *FOREX_SMA_RSI_MODEL_IDS,
        }:
            return False
        return self._entry_order_type(order) in {
            "BUY_STOP",
            "SELL_STOP",
        }

    def _is_pending_limit_order(self, order: ExecutionOrder) -> bool:
        model = self._effective_operational_model(order)
        return (is_model26(model) or is_model27(model)) and self._entry_order_type(order) in {
            "BUY_LIMIT",
            "SELL_LIMIT",
        }

    def _is_pending_order(self, order: ExecutionOrder) -> bool:
        return self._is_pending_stop_order(order) or self._is_pending_limit_order(order)

    def _model26_stop_already_crossed(
        self,
        order: ExecutionOrder,
        tick: object,
    ) -> bool:
        """Executa a mercado quando a confirmacao M26 ja rompeu seu gatilho Stop."""
        if not is_model26(self._effective_operational_model(order)):
            return False
        order_type = self._entry_order_type(order)
        entry = self._positive_float(getattr(order, "entry_price", None))
        if entry is None:
            return False
        if order_type == "BUY_STOP":
            ask = self._positive_float(getattr(tick, "ask", None))
            return ask is not None and ask >= entry
        if order_type == "SELL_STOP":
            bid = self._positive_float(getattr(tick, "bid", None))
            return bid is not None and bid <= entry
        return False

    def _pending_stop_expiration(
        self,
        order: ExecutionOrder,
        *,
        server_now: object | None = None,
    ) -> int | None:
        # O terminal valida a expiracao no relogio do servidor da corretora.
        # O candle MT5 ja carrega esse relogio; usar o UTC da maquina produz
        # "Invalid expiration" quando o servidor opera com outro deslocamento.
        snapshot = dict(getattr(order, "plan_snapshot", None) or {})
        raw = str(snapshot.get("candle_time") or "").strip()
        if not raw or raw.upper() == "N/D":
            return None
        try:
            candle_time = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
        # ``candle_time`` e a abertura do ultimo candle fechado. Quando o plano
        # nasce, o candle seguinte ja esta em formacao; portanto, a pendencia
        # deve permanecer valida ate o fechamento desse candle corrente. Somar
        # apenas cinco minutos fazia a ordem nascer expirada no primeiro ciclo.
        # Se nao executar, o proximo plano remove a pendencia e publica o novo
        # extremo fechado com SL/TP recalculados.
        expiration = int((candle_time + timedelta(minutes=10)).timestamp())
        live_server_time = self._positive_float(server_now)
        if live_server_time is None:
            return expiration

        remaining = expiration - int(live_server_time)
        if -300 <= remaining <= 90:
            # Perto da virada M5, alguns servidores recusam ORDER_TIME_SPECIFIED
            # mesmo que ainda restem poucos segundos. O tick vivo e a autoridade:
            # mantemos a pendencia ate o fim do proximo M5 e o ciclo seguinte a
            # substitui pelo novo extremo fechado. Planos realmente antigos
            # (mais de um candle atrasados) continuam expirados e bloqueados.
            return ((int(live_server_time) // 300) + 2) * 300
        return expiration

    def _replace_pending_stop_order_locked(
        self,
        order: ExecutionOrder,
    ) -> ExecutionResult | None:
        """Substitui apenas a pendencia anterior do mesmo modelo operacional."""
        if not self._is_pending_order(order):
            return None
        orders_get = getattr(self.mt5, "orders_get", None)
        if not callable(orders_get):
            return None
        try:
            pending_orders = list(orders_get(symbol=order.symbol) or [])
        except Exception as exc:  # noqa: BLE001 - ponte externa MT5
            return ExecutionResult(
                accepted=False,
                status="ERROR",
                message=f"{self._order_comment(order)} nao conseguiu auditar ordens pendentes: {exc}",
            )
        expected_comment = self._order_comment(order).upper()
        expected_route = self._model26_order_route(order)
        legacy_comment = (
            expected_comment.rsplit(" ", 1)[0]
            if expected_route and expected_comment.endswith(f" {expected_route}")
            else ""
        )
        pending_types = {
            value
            for value in (
                getattr(self.mt5, "ORDER_TYPE_BUY_STOP", None),
                getattr(self.mt5, "ORDER_TYPE_SELL_STOP", None),
                getattr(self.mt5, "ORDER_TYPE_BUY_LIMIT", None),
                getattr(self.mt5, "ORDER_TYPE_SELL_LIMIT", None),
            )
            if value is not None
        }
        for pending in pending_orders:
            pending_comment = str(
                getattr(pending, "comment", "") or ""
            ).upper()
            same_route = pending_comment == expected_comment
            if is_model30(order.operational_model):
                from application.model30_learning import same_route as m30_same_route
                same_route = m30_same_route(order, pending)
            if (
                not same_route
                and is_model23(getattr(order, "operational_model", ""))
                and model23_position_matches(pending)
                and model23_position_source(pending)
                == model23_source_model_id(getattr(order, "operational_model", ""))
            ):
                same_route = (
                    self._model23_position_type_token(pending)
                    == model23_entry_type_token(
                        self._model23_order_entry_type(order)
                    )
                )
            if (
                not same_route
                and is_model29(getattr(order, "operational_model", ""))
                and model29_position_matches(pending)
                and model29_position_source(pending) == model29_source_model_id(order.operational_model)
            ):
                same_route = self._model29_position_type_token(pending) == model29_entry_type_token(
                    self._model29_order_entry_type(order)
                )
            if (
                not same_route
                and legacy_comment
                and pending_comment == legacy_comment
            ):
                same_route = (
                    self._legacy_model26_ticket_route(pending) == expected_route
                )
            if not same_route:
                continue
            if getattr(pending, "type", None) not in pending_types:
                continue
            ticket = int(getattr(pending, "ticket", 0) or 0)
            if ticket <= 0:
                continue
            response = self._checked_order_send(
                {
                    "action": self.mt5.TRADE_ACTION_REMOVE,
                    "order": ticket,
                    "symbol": order.symbol,
                    "comment": f"{self._order_comment(order)} replace",
                }
            )
            result = self._result_from_response(response)
            if not result.accepted:
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=(
                        f"{self._order_comment(order)} nao substituiu a ordem pendente anterior: "
                        f"{result.message}"
                    ),
                    error_code=result.error_code,
                )
        return None

    def _legacy_model26_ticket_route(self, pending: object) -> str:
        """Recupera CONT/LAT para pendencias criadas antes do contrato V7."""
        ticket = int(getattr(pending, "ticket", 0) or 0)
        if ticket <= 0:
            return ""
        for record in reversed(self._read_execution_log_records()):
            if int(record.get("ticket") or 0) != ticket:
                continue
            snapshot = dict(record.get("plan_snapshot") or {})
            parameters = dict(snapshot.get("stop_management_parameters") or {})
            route = str(parameters.get("active_signal_kind") or "").upper()
            if route == "CONTINUATION":
                return "CONT"
            if route == "LATERALIZATION":
                return "LAT"
        return ""

    def _minimum_stop_distance(self, symbol: str) -> float:
        """Distancia minima exigida pelo broker para SL/TP no preco atual."""
        try:
            info = self.mt5.symbol_info(symbol)
        except Exception:  # noqa: BLE001 - ponte externa MT5
            return 0.0
        if info is None:
            return 0.0
        point = self._positive_float(getattr(info, "point", None))
        if point is None:
            digits = getattr(info, "digits", None)
            try:
                point = 10 ** (-int(digits))
            except (TypeError, ValueError):
                point = self._pip_size(symbol)
        stops_level = self._non_negative_float(getattr(info, "trade_stops_level", 0))
        freeze_level = self._non_negative_float(getattr(info, "trade_freeze_level", 0))
        return float(max(stops_level, freeze_level) * point)

    def _duplicate_plan_preflight(
        self,
        order: ExecutionOrder,
    ) -> ExecutionResult | None:
        """Bloqueia reenvio do mesmo plano no mesmo candle/identidade do Lab."""
        current_identity = str(getattr(order, "plan_identity", "") or "").strip()
        if not current_identity or current_identity.upper() == "N/D":
            return None
        current_key = self._execution_plan_key(order)
        if current_key is None:
            return None
        current_snapshot = dict(getattr(order, "plan_snapshot", None) or {})
        current_candle = str(current_snapshot.get("candle_time") or "").strip()
        current_model = str(
            getattr(order, "operational_model", "")
            or current_snapshot.get("operational_model", "")
        ).upper()
        for record in self._read_execution_log_records():
            if not self._record_counts_as_plan_evaluation(record):
                continue
            record_identity = str(record.get("plan_identity") or "").strip()
            if self._record_plan_key(record) != current_key:
                continue
            record_snapshot = dict(record.get("plan_snapshot") or {})
            record_model = str(
                record.get("operational_model")
                or record_snapshot.get("operational_model", "")
            ).upper()
            if current_model != record_model and (
                _is_basket_model(current_model) != _is_basket_model(record_model)
            ):
                # A carteira M23 e independente da carteira do modelo-fonte.
                # Quando ambas estao selecionadas, o mesmo sinal deve gerar uma
                # ordem em cada carteira; a defesa de duplicidade continua
                # valendo dentro de cada uma delas.
                continue
            if (
                current_model != record_model
                and _is_basket_model(current_model)
                and _is_basket_model(record_model)
            ):
                # Cada fonte ativa pode contribuir uma posicao M23 por par.
                continue
            if (
                current_model != record_model
                and current_model in INDEPENDENT_SMA_RSI_MODEL_IDS
                and record_model in INDEPENDENT_SMA_RSI_MODEL_IDS
            ):
                # M8-M17 sao modelos operacionais independentes. Mesmo quando
                # compartilham candle, entrada e stop, cada modelo precisa de
                # sua propria posicao para permitir auditoria A-E separada.
                continue
            if (
                current_model != record_model
                and (
                    is_dynamic_exit_operational_model(current_model)
                    or is_dynamic_exit_operational_model(record_model)
                )
            ):
                # A familia M8-M14 e um experimento operacional independente:
                # repete a entrada da origem para comparar apenas a saida.
                continue
            record_candle = str(record_snapshot.get("candle_time") or "").strip()
            same_identity = bool(
                record_identity
                and record_identity.upper() != "N/D"
                and record_identity == current_identity
            )
            same_executable_candle = bool(
                current_candle
                and record_candle
                and current_candle == record_candle
            )
            if self._is_pending_order(order) and not same_executable_candle:
                # A identidade estrategica permanece igual durante a correcao,
                # mas cada candle fechado atualiza o gatilho da ordem pendente.
                same_identity = False
            if not same_identity and not same_executable_candle:
                continue
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=(
                    "Plano operacional duplicado bloqueado: mesmo par, direcao, "
                    "entrada, stop, alvo e candle/plano do Lab ja foram avaliados. "
                    "Aguarde novo candle ou novo plano valido do Research Lab."
                ),
            )
        return None

    def _retired_model_preflight(
        self,
        order: ExecutionOrder,
    ) -> ExecutionResult | None:
        """Defesa final para IDs historicos realmente aposentados."""
        model = getattr(order, "operational_model", "")
        if not is_retired_operational_model(model):
            return None
        return ExecutionResult(
            accepted=False,
            status="REJECTED",
            message=(
                "Modelo operacional aposentado nao pode abrir novas ordens; "
                "historico e posicoes existentes foram preservados."
            ),
        )

    @staticmethod
    def _xau_route_scope_preflight(
        order: ExecutionOrder,
    ) -> ExecutionResult | None:
        model = getattr(order, "operational_model", "")
        normalized = str(model or "").upper()
        parameters = (getattr(order, "plan_snapshot", None) or {}).get("stop_management_parameters") or {}
        m7_source = (
            normalized == MODEL_7_ID
            or (is_model23(model) and (model23_source_model_id(model) == "M7"
                or parameters.get("source_operational_model") == MODEL_7_ID))
            or (is_model29(model) and model29_source_model_id(model) == "M7")
        )
        if m7_source and str(getattr(order, "symbol", "") or "").upper() not in MODEL_7_SCOPE:
            return ExecutionResult(accepted=False, status="REJECTED",
                message="M7 permite novas entradas somente em XAUUSD; Bitcoin retirado do modelo.")
        if not (
            is_model26(model)
            or is_model27(model)
            or normalized in {MODEL_26_ID, MODEL_27_ID}
        ):
            return None
        snapshot = dict(getattr(order, "plan_snapshot", None) or {})
        timeframe = str(snapshot.get("timeframe") or "").upper()
        expected_symbol = MODEL_27_SYMBOL if is_model27(model) else MODEL_26_SYMBOL
        expected_timeframe = (
            MODEL_27_TIMEFRAME if is_model27(model) else MODEL_26_TIMEFRAME
        )
        if (
            str(getattr(order, "symbol", "") or "").upper() == expected_symbol
            and timeframe == expected_timeframe
        ):
            return None
        return ExecutionResult(
            accepted=False,
            status="REJECTED",
            message=(
                f"{('M27' if is_model27(model) else 'M26')} opera exclusivamente "
                f"{expected_symbol}/{expected_timeframe}; "
                "simbolo ou timeframe "
                "fora do contrato foi bloqueado no provider."
            ),
        )

    def _open_position_model_limit_preflight(
        self,
        order: ExecutionOrder,
    ) -> ExecutionResult | None:
        """Aplica somente o teto tecnico de posicoes e bloqueia origem desconhecida."""
        operational_model = getattr(order, "operational_model", "")
        if is_model30(operational_model):
            from application.model30_learning import preflight
            rejection = preflight(self, order)
            if rejection:
                return ExecutionResult(False, "REJECTED", rejection)
        if is_model29(operational_model):
            source_rejection = self._model29_source_position_preflight(order)
            if source_rejection is not None:
                return source_rejection
        if is_model23(operational_model):
            source_rejection = self._model23_source_position_preflight(order)
            if source_rejection is not None:
                return source_rejection
        positions = list(self.mt5.positions_get(symbol=order.symbol) or [])
        is_basket = _is_basket_model(operational_model)
        if is_model24(operational_model):
            role_rejection = self._model24_position_role_preflight(order, positions)
            if role_rejection is not None:
                return role_rejection
        if is_model25(operational_model):
            role_rejection = self._model25_position_role_preflight(order, positions)
            if role_rejection is not None:
                return role_rejection
        limit = (
            MAX_MODEL23_POSITIONS_PER_SYMBOL
            if is_basket
            else MAX_OPERATIONAL_MODELS_PER_SYMBOL
        )
        if len(positions) >= limit:
            limit_message = (
                "Limite tecnico de 64 posicoes M23 por par atingido."
                if is_basket
                else (
                    "Limite de vinte e duas posicoes por par atingido. "
                    "Permitido no maximo um por modelo operacional."
                )
            )
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=limit_message,
            )
        if is_basket:
            for position in positions:
                comment = str(getattr(position, "comment", "") or "").upper()
                if "TRADERIA" in comment and not (
                    KNOWN_MODEL_COMMENTS & set(comment.split())
                ):
                    return ExecutionResult(
                        accepted=False,
                        status="REJECTED",
                        message="Posicao TraderIA sem modelo identificado exige auditoria.",
                    )
            return None
        expected = self._model_comment(getattr(order, "operational_model", ""))
        expected_m26_route = self._model26_order_route(order)
        for position in positions:
            comment = str(getattr(position, "comment", "") or "").upper()
            if expected in comment.split():
                if is_model26(operational_model) or is_model27(operational_model):
                    position_route = next(
                        (
                            token
                            for token in comment.split()
                            if token in {"CONT", "LAT", "EXH"}
                        ),
                        "",
                    )
                    if position_route and position_route != expected_m26_route:
                        # Uma posicao por rota: CONT, LAT e EXH podem coexistir.
                        continue
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=(
                        "Ja existe uma posicao aberta para este simbolo neste "
                        + (
                            f"modelo e rota {expected_m26_route}."
                            if expected_m26_route
                            else "modelo."
                        )
                    ),
                )
            if "TRADERIA" in comment and not (
                KNOWN_MODEL_COMMENTS & set(comment.split())
            ):
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=(
                        "Posicao TraderIA legada sem modelo identificado bloqueia "
                        "nova entrada ate auditoria manual."
                    ),
                )
        return None

    def _model29_source_position_preflight(
        self,
        order: ExecutionOrder,
    ) -> ExecutionResult | None:
        """Permite uma exposicao global por modelo-fonte e tipo de entrada."""
        operational_model = getattr(order, "operational_model", "")
        if not is_model29(operational_model):
            return None
        source_model = model29_source_model_id(operational_model)
        if str(order.symbol).upper() != "XAUUSD":
            return ExecutionResult(accepted=False, status="REJECTED", message="M29 opera somente ouro (XAUUSD).")
        snapshot = dict(getattr(order, "plan_snapshot", None) or {})
        parameters = dict(snapshot.get("stop_management_parameters") or {})
        mode = str(parameters.get(f"m29_{source_model.lower()}_mode", "NORMAL")).upper()
        from application.gold_mirror_reinforcement import is_mirror
        if source_model != "M7" and not is_mirror(parameters) and (mode != "NORMAL" or parameters.get("m29_mirrored")):
            return ExecutionResult(accepted=False, status="REJECTED", message="M29: plano espelhado antigo bloqueado para esta fonte.")
        expected_volume = 0.2 if source_model in {"M7", "M8", "M10", "M18", "M20"} and mode == "ESPELHADO" else 0.1
        from application.source_channel_gate import entry_volume
        expected_volume = entry_volume(parameters, order.symbol, expected_volume)
        if abs(float(order.quantity) - expected_volume) > 1e-8:
            return ExecutionResult(accepted=False, status="REJECTED", message="M29 lote diferente do modo autorizado.")
        if source_model not in {f"M{number}" for number in MODEL_29_SOURCE_NUMBERS}:
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message="M29 com modelo-fonte nao autorizado foi bloqueado.",
            )
        entry_type = self._model29_order_entry_type(order)
        entry_type_token = model29_entry_type_token(entry_type)
        if not entry_type_token:
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=(
                    f"M29 fonte {source_model} sem tipo de entrada identificavel "
                    "foi bloqueada antes do envio."
                ),
            )
        try:
            positions = list(self.mt5.positions_get() or [])
        except Exception as exc:  # noqa: BLE001 - ponte externa MT5
            return ExecutionResult(
                accepted=False,
                status="ERROR",
                message=f"M29 nao conseguiu auditar posicoes globais: {exc}",
            )
        for position in positions:
            if not model29_position_matches(position):
                continue
            if model29_position_source(position) != source_model:
                continue
            position_type_token = self._model29_position_type_token(position)
            if position_type_token and position_type_token != entry_type_token:
                continue
            if not position_type_token:
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=(
                        f"M29 encontrou posicao legada da fonte {source_model} sem "
                        "tipo auditavel; nova exposicao foi bloqueada por seguranca."
                    ),
                )
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=(
                    f"M29 ja possui uma posicao aberta para {source_model} + "
                    f"{entry_type}; o mesmo modelo pode coexistir apenas com "
                    "tipos de entrada diferentes."
                ),
            )
        return None

    def _model29_pending_source_preflight_locked(
        self,
        order: ExecutionOrder,
    ) -> ExecutionResult | None:
        """Bloqueia pendencia repetida da mesma fonte e tipo sem impedir reposicao."""
        operational_model = getattr(order, "operational_model", "")
        if not is_model29(operational_model):
            return None
        source_model = model29_source_model_id(operational_model)
        if str(order.symbol).upper() != "XAUUSD":
            return ExecutionResult(accepted=False, status="REJECTED", message="M29 opera somente ouro (XAUUSD).")
        snapshot = dict(getattr(order, "plan_snapshot", None) or {})
        parameters = dict(snapshot.get("stop_management_parameters") or {})
        mode = str(parameters.get(f"m29_{source_model.lower()}_mode", "NORMAL")).upper()
        expected_volume = 0.2 if source_model in {"M7", "M8", "M10", "M18", "M20"} and mode == "ESPELHADO" else 0.1
        from application.source_channel_gate import entry_volume
        expected_volume = entry_volume(parameters, order.symbol, expected_volume)
        if abs(float(order.quantity) - expected_volume) > 1e-8:
            return ExecutionResult(accepted=False, status="REJECTED", message="M29 lote diferente do modo autorizado.")
        if source_model not in {f"M{number}" for number in MODEL_29_SOURCE_NUMBERS}:
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message="M29 com modelo-fonte nao autorizado foi bloqueado.",
            )
        entry_type = self._model29_order_entry_type(order)
        entry_type_token = model29_entry_type_token(entry_type)
        if not entry_type_token:
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=f"M29 fonte {source_model} sem tipo de entrada identificavel.",
            )
        orders_get = getattr(self.mt5, "orders_get", None)
        if not callable(orders_get):
            return None
        try:
            pending_orders = list(orders_get() or [])
        except Exception as exc:  # noqa: BLE001 - ponte externa MT5
            return ExecutionResult(
                accepted=False,
                status="ERROR",
                message=f"M29 nao conseguiu auditar pendencias globais: {exc}",
            )
        candidate_is_pending = self._is_pending_order(order)
        candidate_symbol = str(getattr(order, "symbol", "") or "").upper()
        for pending in pending_orders:
            if not model29_position_matches(pending):
                continue
            if model29_position_source(pending) != source_model:
                continue
            pending_type_token = self._model29_position_type_token(pending)
            if pending_type_token and pending_type_token != entry_type_token:
                continue
            if not pending_type_token:
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=(
                        f"M29 encontrou pendencia legada da fonte {source_model} "
                        "sem tipo auditavel."
                    ),
                )
            pending_symbol = str(getattr(pending, "symbol", "") or "").upper()
            if candidate_is_pending and pending_symbol == candidate_symbol:
                # O fluxo de reposicao remove a pendencia antiga deste mesmo
                # simbolo antes de publicar o extremo do candle mais recente.
                continue
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=(
                    f"M29 ja possui uma ordem pendente para {source_model} + "
                    f"{entry_type}; tipos diferentes continuam autorizados."
                ),
            )
        return None


    @staticmethod
    def _model29_order_entry_type(order: ExecutionOrder) -> str:
        snapshot = dict(getattr(order, "plan_snapshot", None) or {})
        parameters = dict(snapshot.get("stop_management_parameters") or {})
        return model29_entry_type(
            parameters,
            entry_setup=(
                snapshot.get("entry_setup")
                or getattr(order, "entry_setup", "")
            ),
            alpha_id=(snapshot.get("alpha_id") or getattr(order, "alpha_id", "")),
        )

    def _model29_position_type_token(self, position: object) -> str:
        return model29_position_entry_type_token(position)

    def _has_open_position_for_model29(
        self,
        symbol: str,
        operational_model: str,
    ) -> bool:
        """Consulta posicao aberta do mesmo simbolo e modelo operacional."""
        global_model29_source = is_model29(operational_model)
        query_symbol = "" if global_model29_source else symbol
        if self._external_reads_enabled():
            payload = self._external_mt5_read("positions", symbol=query_symbol)
            if not bool(payload.get("ok")):
                return True
            positions = [
                SimpleNamespace(**dict(row)) for row in payload.get("rows", [])
            ]
        else:
            initialize_check = self._initialize_check()
            if initialize_check is not None:
                return True
            positions = list(
                self.mt5.positions_get()
                if global_model29_source
                else self.mt5.positions_get(symbol=symbol)
                or []
            )
        if global_model29_source:
            source_model = model29_source_model_id(operational_model)
            if source_model == "N/D":
                return True
            for position in positions:
                if not model29_position_matches(position):
                    continue
                if model29_position_source(position) == source_model:
                    return True
            return False
        if _is_basket_model(operational_model):
            if len(positions) >= MAX_MODEL23_POSITIONS_PER_SYMBOL:
                return True
            for position in positions:
                comment = str(getattr(position, "comment", "") or "").upper()
                if not (KNOWN_MODEL_COMMENTS & set(comment.split())):
                    return True
            return False
        if len(positions) >= MAX_OPERATIONAL_MODELS_PER_SYMBOL:
            return True
        expected = self._model_comment(operational_model)
        for position in positions:
            comment = str(getattr(position, "comment", "") or "").upper()
            model_tokens = KNOWN_MODEL_COMMENTS & set(comment.split())
            if expected in model_tokens:
                return True
            # Posicao manual (ou de origem nao identificada) no mesmo simbolo
            # nao pode receber uma segunda ordem automatica. Somente uma
            # posicao TraderIA claramente marcada como outro modelo pode
            # coexistir no ativo.
            if not model_tokens:
                return True
        return False

    def _model23_copy_pair_preflight(self, order):
        """Recheck the accepted original immediately before copy admission."""
        parameters = (getattr(order, "plan_snapshot", None) or {}).get("stop_management_parameters") or {}
        ticket = parameters.get("m23_m29_pair_original_ticket")
        if not ticket or getattr(order, "operational_model", "") != "MODELO_23_BASKET_ACCUMULATOR_SOURCE_M29":
            return None
        try:
            positions = self.mt5.positions_get()
            if positions is None:
                raise RuntimeError("posicoes indisponiveis")
            import re
            found = any(str(ticket) in {str(getattr(p, "ticket", None)), str(getattr(p, "identifier", None))}
                        and str(getattr(p, "symbol", "")).upper() == "XAUUSD"
                        and re.search(r"\bM23\s+S" + re.escape(str(parameters.get("m23_m29_origin_source", "M7"))[1:]) + r"\b", str(getattr(p, "comment", "")))
                        for p in positions)
        except Exception:
            return ExecutionResult(False, "ERROR", "Dupla M23/M29 aguarda leitura confirmada da posicao original.")
        if not found:
            return ExecutionResult(False, "REJECTED", "Dupla M23/M29: original encerrada; copia nao sera reaberta.")
        return None

    def _model23_source_position_preflight(
        self,
        order: ExecutionOrder,
    ) -> ExecutionResult | None:
        """Permite uma exposicao global por modelo-fonte e tipo de entrada."""
        operational_model = getattr(order, "operational_model", "")
        if not is_model23(operational_model):
            return None
        from application.model23_m29_copy import copy_order_error
        copy_error = copy_order_error(order)
        if copy_error:
            return ExecutionResult(accepted=False, status="REJECTED", message=copy_error)
        pair_error = self._model23_copy_pair_preflight(order)
        if pair_error is not None:
            return pair_error
        source_model = model23_source_model_id(operational_model)
        if source_model == "N/D":
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message="M23 sem modelo-fonte identificado foi bloqueado.",
            )
        entry_type = self._model23_order_entry_type(order)
        entry_type_token = model23_entry_type_token(entry_type)
        if not entry_type_token:
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=(
                    f"M23 fonte {source_model} sem tipo de entrada identificavel "
                    "foi bloqueada antes do envio."
                ),
            )
        try:
            positions = list(self.mt5.positions_get() or [])
        except Exception as exc:  # noqa: BLE001 - ponte externa MT5
            return ExecutionResult(
                accepted=False,
                status="ERROR",
                message=f"M23 nao conseguiu auditar posicoes globais: {exc}",
            )
        for position in positions:
            if not model23_position_matches(position):
                continue
            if model23_position_source(position) != source_model:
                continue
            position_type_token = self._model23_position_type_token(position)
            if position_type_token and position_type_token != entry_type_token:
                continue
            if not position_type_token:
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=(
                        f"M23 encontrou posicao legada da fonte {source_model} sem "
                        "tipo auditavel; nova exposicao foi bloqueada por seguranca."
                    ),
                )
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=(
                    f"M23 ja possui uma posicao aberta para {source_model} + "
                    f"{entry_type}; o mesmo modelo pode coexistir apenas com "
                    "tipos de entrada diferentes."
                ),
            )
        return None

    def _model23_pending_source_preflight_locked(
        self,
        order: ExecutionOrder,
    ) -> ExecutionResult | None:
        """Bloqueia pendencia repetida da mesma fonte e tipo sem impedir reposicao."""
        operational_model = getattr(order, "operational_model", "")
        if not is_model23(operational_model):
            return None
        from application.model23_m29_copy import copy_order_error
        copy_error = copy_order_error(order)
        if copy_error:
            return ExecutionResult(accepted=False, status="REJECTED", message=copy_error)
        pair_error = self._model23_copy_pair_preflight(order)
        if pair_error is not None:
            return pair_error
        source_model = model23_source_model_id(operational_model)
        if source_model == "N/D":
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message="M23 sem modelo-fonte identificado foi bloqueado.",
            )
        entry_type = self._model23_order_entry_type(order)
        entry_type_token = model23_entry_type_token(entry_type)
        if not entry_type_token:
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=f"M23 fonte {source_model} sem tipo de entrada identificavel.",
            )
        orders_get = getattr(self.mt5, "orders_get", None)
        if not callable(orders_get):
            return None
        try:
            pending_orders = list(orders_get() or [])
        except Exception as exc:  # noqa: BLE001 - ponte externa MT5
            return ExecutionResult(
                accepted=False,
                status="ERROR",
                message=f"M23 nao conseguiu auditar pendencias globais: {exc}",
            )
        candidate_is_pending = self._is_pending_order(order)
        candidate_symbol = str(getattr(order, "symbol", "") or "").upper()
        for pending in pending_orders:
            if not model23_position_matches(pending):
                continue
            if model23_position_source(pending) != source_model:
                continue
            pending_type_token = self._model23_position_type_token(pending)
            if pending_type_token and pending_type_token != entry_type_token:
                continue
            if not pending_type_token:
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=(
                        f"M23 encontrou pendencia legada da fonte {source_model} "
                        "sem tipo auditavel."
                    ),
                )
            pending_symbol = str(getattr(pending, "symbol", "") or "").upper()
            if candidate_is_pending and pending_symbol == candidate_symbol:
                # O fluxo de reposicao remove a pendencia antiga deste mesmo
                # simbolo antes de publicar o extremo do candle mais recente.
                continue
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=(
                    f"M23 ja possui uma ordem pendente para {source_model} + "
                    f"{entry_type}; tipos diferentes continuam autorizados."
                ),
            )
        return None

    @staticmethod
    def _model23_order_entry_type(order: ExecutionOrder) -> str:
        snapshot = dict(getattr(order, "plan_snapshot", None) or {})
        parameters = dict(snapshot.get("stop_management_parameters") or {})
        return model23_entry_type(
            parameters,
            entry_setup=(
                snapshot.get("entry_setup")
                or getattr(order, "entry_setup", "")
            ),
            alpha_id=(snapshot.get("alpha_id") or getattr(order, "alpha_id", "")),
        )

    def _model23_position_type_token(self, position: object) -> str:
        token = model23_position_entry_type_token(position)
        if token:
            return token
        ticket = int(getattr(position, "ticket", 0) or 0)
        if ticket <= 0:
            return ""
        return self._model23_legacy_entry_types().get(ticket, "")

    def _model23_legacy_entry_types(self) -> dict[int, str]:
        """Indexa uma vez tickets M23 antigos cujo comentario nao gravava o tipo."""
        if self.model23_legacy_entry_type_cache is not None:
            return self.model23_legacy_entry_type_cache
        index: dict[int, str] = {}
        if self.log_path.exists():
            try:
                with self.log_path.open("r", encoding="utf-8", errors="replace") as file:
                    for line in file:
                        if "MODELO_23_BASKET_ACCUMULATOR" not in line:
                            continue
                        try:
                            record = json.loads(line)
                        except (json.JSONDecodeError, TypeError):
                            continue
                        if not bool(record.get("accepted", False)):
                            continue
                        ticket = int(record.get("ticket") or 0)
                        if ticket <= 0:
                            continue
                        snapshot = dict(record.get("plan_snapshot") or {})
                        parameters = dict(
                            snapshot.get("stop_management_parameters") or {}
                        )
                        entry_type = model23_entry_type(
                            parameters,
                            entry_setup=(
                                snapshot.get("entry_setup")
                                or record.get("entry_setup")
                            ),
                            alpha_id=(
                                snapshot.get("alpha_id")
                                or record.get("alpha_id")
                            ),
                        )
                        token = model23_entry_type_token(entry_type)
                        if token:
                            index[ticket] = token
            except OSError:
                index = {}
        self.model23_legacy_entry_type_cache = index
        return index

    def _model24_position_role_preflight(
        self,
        order: ExecutionOrder,
        positions: list[object],
    ) -> ExecutionResult | None:
        """Limita cada papel M24 e impede hedge entre papeis da mesma rodada."""
        candidate_role = self._model24_order_role(order)
        if candidate_role not in {"INITIAL", "REENTRY", "CONTINUATION"}:
            return ExecutionResult(
                accepted=False,
                status="REJECTED",
                message=(
                    "M24 sem papel INITIAL/REENTRY/CONTINUATION identificavel "
                    "foi bloqueado."
                ),
            )
        for position in positions:
            comment = str(getattr(position, "comment", "") or "").upper()
            if "M24" not in comment.split():
                continue
            open_side = self._position_side(position, {})
            if open_side in {"BUY", "SELL"} and open_side != str(order.side).upper():
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=(
                        "M24 aguarda encerrar a posicao do lado anterior antes "
                        f"de iniciar {str(order.side).upper()}; hedge M24 bloqueado."
                    ),
                )
            open_role = self._model24_position_role(position)
            if open_role in {candidate_role, "UNKNOWN"}:
                label = {
                    "INITIAL": "inicial",
                    "REENTRY": "reentrada",
                    "CONTINUATION": "continuacao",
                }[candidate_role]
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=(
                        f"M24 ja possui uma posicao {label} aberta em "
                        f"{order.symbol}; aguarde o encerramento antes de repetir."
                    ),
                )
        return None

    def _model24_pending_transition_preflight_locked(
        self,
        order: ExecutionOrder,
    ) -> ExecutionResult | None:
        """Evita hedge e mantem uma unica reentrada M24 pendente por rodada."""
        if not is_model24(getattr(order, "operational_model", "")):
            return None
        orders_get = getattr(self.mt5, "orders_get", None)
        if not callable(orders_get):
            return None
        try:
            pending_orders = list(orders_get(symbol=order.symbol) or [])
        except Exception as exc:  # noqa: BLE001 - ponte externa MT5
            return ExecutionResult(
                accepted=False,
                status="ERROR",
                message=f"M24 nao conseguiu auditar pendencias na transicao: {exc}",
            )

        candidate_role = self._model24_order_role(order)
        candidate_side = str(order.side or "").upper()
        expected_comment = self._order_comment(order).upper()
        buy_stop = getattr(self.mt5, "ORDER_TYPE_BUY_STOP", None)
        sell_stop = getattr(self.mt5, "ORDER_TYPE_SELL_STOP", None)
        pending_types = {value for value in (buy_stop, sell_stop) if value is not None}

        if candidate_role == "CONTINUATION":
            model24_pending = [
                pending
                for pending in pending_orders
                if "M24" in str(getattr(pending, "comment", "") or "").upper().split()
                and getattr(pending, "type", None) in pending_types
            ]
            if model24_pending:
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=(
                        "M24 CONTINUATION ja possui uma ordem Stop pendente ou "
                        "aguarda a remocao da reentrada pendente atual."
                    ),
                )

        for pending in pending_orders:
            comment = str(getattr(pending, "comment", "") or "").upper()
            tokens = set(comment.split())
            if "M24" not in tokens or getattr(pending, "type", None) not in pending_types:
                continue
            pending_side = (
                "BUY"
                if getattr(pending, "type", None) == buy_stop
                else "SELL"
            )
            if candidate_role == "INITIAL" and pending_side != candidate_side:
                ticket = int(getattr(pending, "ticket", 0) or 0)
                response = self._checked_order_send(
                    {
                        "action": self.mt5.TRADE_ACTION_REMOVE,
                        "order": ticket,
                        "symbol": order.symbol,
                        "comment": "TraderIA M24 reverse cleanup",
                    }
                )
                result = self._result_from_response(response)
                if not result.accepted:
                    return ExecutionResult(
                        accepted=False,
                        status="REJECTED",
                        message=(
                            "M24 nao conseguiu cancelar a reentrada pendente do "
                            "lado anterior; INITIAL preservada para o proximo ciclo."
                        ),
                        error_code=result.error_code,
                    )
                continue
            if (
                candidate_role == "REENTRY"
                and "REENTRY" in tokens
                and comment != expected_comment
            ):
                return ExecutionResult(
                    accepted=False,
                    status="REJECTED",
                    message=(
                        "M24 ja possui uma reentrada pendente global; outra fonte "
                        "deve aguardar essa ordem executar, expirar ou ser substituida."
                    ),
                )
        return None

    @staticmethod
    def _model24_order_role(order: ExecutionOrder) -> str:
        snapshot = dict(getattr(order, "plan_snapshot", None) or {})
        parameters = dict(snapshot.get("stop_management_parameters") or {})
        return str(parameters.get("m24_entry_role") or "").upper()

    def _model24_position_role(self, position: object) -> str:
        comment = str(getattr(position, "comment", "") or "").upper()
        tokens = set(comment.split())
        if "CONTINUATION" in tokens:
            return "CONTINUATION"
        if "INITIAL" in tokens:
            return "INITIAL"
        if "REENTRY" in tokens:
            return "REENTRY"
        ticket = int(getattr(position, "ticket", 0) or 0)
        if ticket > 0:
            for record in reversed(self._read_execution_log_records()):
                if int(record.get("ticket") or 0) != ticket:
                    continue
                role = str(
                    dict(record.get("plan_snapshot") or {})
                    .get("stop_management_parameters", {})
                    .get("m24_entry_role", "")
                ).upper()
                if role in {"INITIAL", "REENTRY", "CONTINUATION"}:
                    return role
        return "UNKNOWN"

    def _model25_position_role_preflight(
        self,
        order: ExecutionOrder,
        positions: list[object],
    ) -> ExecutionResult | None:
        """Permite uma INITIAL e uma REENTRY M25 para cada modelo-fonte."""
        if str(order.symbol or "").upper() != MODEL_8_SYMBOL:
            return ExecutionResult(
                False,
                "REJECTED",
                "M25 opera exclusivamente XAUUSD/M5.",
            )
        candidate_role = self._model25_order_role(order)
        if candidate_role not in {"INITIAL", "REENTRY"}:
            return ExecutionResult(False, "REJECTED", "M25 sem papel INITIAL/REENTRY identificavel.")
        candidate_source = self._model25_order_source(order)
        if candidate_source == "N/D":
            return ExecutionResult(False, "REJECTED", "M25 sem fonte M8/M10/M18-M22 identificavel.")
        for position in positions:
            comment = str(getattr(position, "comment", "") or "").upper()
            if "M25" not in comment.split():
                continue
            open_side = self._position_side(position, {})
            if open_side in {"BUY", "SELL"} and open_side != str(order.side).upper():
                return ExecutionResult(False, "REJECTED", f"M25 {order.symbol} aguarda encerrar o lado anterior antes de inverter.")
            open_source = self._model25_position_source(position)
            if (
                open_source == candidate_source
                and self._model25_position_role(position) in {candidate_role, "UNKNOWN"}
            ):
                return ExecutionResult(
                    False,
                    "REJECTED",
                    f"M25 {candidate_source} ja possui {candidate_role} aberta em {order.symbol}.",
                )
        return None

    def _model25_pending_transition_preflight_locked(
        self,
        order: ExecutionOrder,
    ) -> ExecutionResult | None:
        """Mantem no maximo uma pendencia M25 por papel, fonte e simbolo."""
        if not is_model25(getattr(order, "operational_model", "")):
            return None
        orders_get = getattr(self.mt5, "orders_get", None)
        if not callable(orders_get):
            return None
        try:
            pending_orders = list(orders_get(symbol=order.symbol) or [])
        except Exception as exc:  # noqa: BLE001
            return ExecutionResult(False, "ERROR", f"M25 nao conseguiu auditar pendencias: {exc}")
        candidate_role = self._model25_order_role(order)
        candidate_side = str(order.side or "").upper()
        candidate_source = self._model25_order_source(order)
        if candidate_source == "N/D":
            return ExecutionResult(False, "REJECTED", "M25 pendente sem fonte identificavel.")
        buy_stop = getattr(self.mt5, "ORDER_TYPE_BUY_STOP", None)
        sell_stop = getattr(self.mt5, "ORDER_TYPE_SELL_STOP", None)
        pending_types = {value for value in (buy_stop, sell_stop) if value is not None}
        for pending in pending_orders:
            comment = str(getattr(pending, "comment", "") or "").upper()
            tokens = set(comment.split())
            if "M25" not in tokens or getattr(pending, "type", None) not in pending_types:
                continue
            pending_source = self._model25_comment_source(comment)
            if pending_source != candidate_source:
                continue
            pending_side = "BUY" if getattr(pending, "type", None) == buy_stop else "SELL"
            if candidate_role == "INITIAL" and pending_side != candidate_side:
                response = self._checked_order_send(
                    {
                        "action": self.mt5.TRADE_ACTION_REMOVE,
                        "order": int(getattr(pending, "ticket", 0) or 0),
                        "symbol": order.symbol,
                        "comment": f"TraderIA M25 {candidate_source} reverse cleanup",
                    }
                )
                result = self._result_from_response(response)
                if not result.accepted:
                    return ExecutionResult(False, "REJECTED", "M25 nao conseguiu cancelar pendencia do lado anterior.", error_code=result.error_code)
                continue
            if candidate_role == "REENTRY" and "REENTRY" in tokens:
                return ExecutionResult(False, "REJECTED", f"M25 {candidate_source} ja possui reentrada pendente em {order.symbol}; sera reposicionada em outro ciclo apos expirar ou executar.")
        return None

    @staticmethod
    def _model25_order_role(order: ExecutionOrder) -> str:
        snapshot = dict(getattr(order, "plan_snapshot", None) or {})
        parameters = dict(snapshot.get("stop_management_parameters") or {})
        return str(parameters.get("m25_entry_role") or "").upper()

    def _model25_order_source(self, order: ExecutionOrder) -> str:
        source = model25_source_model_id(getattr(order, "operational_model", ""))
        if source != "N/D":
            return source
        parameters = dict(
            dict(getattr(order, "plan_snapshot", None) or {}).get(
                "stop_management_parameters"
            )
            or {}
        )
        model = str(parameters.get("source_operational_model") or "").upper()
        match = re.search(r"MODELO_(8|10|18|19|20|21|22)_", model)
        return f"M{match.group(1)}" if match is not None else "N/D"

    @staticmethod
    def _model25_comment_source(comment: object) -> str:
        match = re.search(r"\bS(8|10|18|19|20|21|22)\b", str(comment or "").upper())
        return f"M{match.group(1)}" if match is not None else "N/D"

    def _model25_position_role(self, position: object) -> str:
        tokens = set(str(getattr(position, "comment", "") or "").upper().split())
        if "INITIAL" in tokens:
            return "INITIAL"
        if "REENTRY" in tokens:
            return "REENTRY"
        ticket = int(getattr(position, "ticket", 0) or 0)
        for record in reversed(self._read_execution_log_records()):
            if int(record.get("ticket") or 0) != ticket:
                continue
            role = str(dict(record.get("plan_snapshot") or {}).get("stop_management_parameters", {}).get("m25_entry_role", "")).upper()
            if role in {"INITIAL", "REENTRY"}:
                return role
        return "UNKNOWN"

    def _model25_position_source(self, position: object) -> str:
        source = model25_position_source(position)
        if source != "N/D":
            return source
        ticket = int(getattr(position, "ticket", 0) or 0)
        for record in reversed(self._read_execution_log_records()):
            if int(record.get("ticket") or 0) != ticket:
                continue
            parameters = dict(
                dict(record.get("plan_snapshot") or {}).get(
                    "stop_management_parameters", {}
                )
                or {}
            )
            model = str(parameters.get("source_operational_model") or "").upper()
            match = re.search(r"MODELO_(8|10|18|19|20|21|22)_", model)
            if match is not None:
                return f"M{match.group(1)}"
        return "N/D"

    def _record_counts_as_plan_evaluation(self, record: dict[str, Any]) -> bool:
        """Duplicidade de plano so nasce de ordem aceita pelo MT5."""
        return bool(record.get("accepted", False))

    @staticmethod
    def _compact_execution_log_record(record: dict[str, Any]) -> dict[str, Any]:
        """Mantem no cache apenas os campos usados pela defesa de duplicidade."""
        snapshot_value = record.get("plan_snapshot")
        snapshot = snapshot_value if isinstance(snapshot_value, dict) else {}
        parameters_value = snapshot.get("stop_management_parameters")
        parameters = parameters_value if isinstance(parameters_value, dict) else {}
        return {
            "accepted": bool(record.get("accepted", False)),
            "ticket": record.get("ticket"),
            "plan_identity": record.get("plan_identity"),
            "operational_model": record.get("operational_model"),
            "symbol": record.get("symbol"),
            "side": record.get("side"),
            "entry_price": record.get("entry_price"),
            "stop": record.get("stop"),
            "target": record.get("target"),
            "entry_setup": record.get("entry_setup"),
            "plan_snapshot": {
                "candle_time": snapshot.get("candle_time"),
                "operational_model": snapshot.get("operational_model"),
                "entry_setup": snapshot.get("entry_setup"),
                "alpha_id": snapshot.get("alpha_id"),
                "stop_management_parameters": {
                    "active_entry_order_type": parameters.get(
                        "active_entry_order_type"
                    ),
                    "source_operational_model": parameters.get(
                        "source_operational_model"
                    ),
                    "m24_entry_role": parameters.get("m24_entry_role"),
                    "m25_entry_role": parameters.get("m25_entry_role"),
                    "active_signal_kind": parameters.get("active_signal_kind"),
                    "source_entry_setup": parameters.get("source_entry_setup"),
                    "source_alpha_id": parameters.get("source_alpha_id"),
                    "m23_entry_type": parameters.get("m23_entry_type"),
                },
            },
        }

    def _read_execution_log_records(self) -> list[dict[str, Any]]:
        if not self.log_path.exists():
            return []
        try:
            stat = self.log_path.stat()
            signature = (int(stat.st_mtime_ns), int(stat.st_size))
        except OSError:
            return []
        if (
            self.execution_log_cache is not None
            and self.execution_log_cache_signature == signature
        ):
            return self.execution_log_cache
        try:
            lines = read_last_text_lines(self.log_path, limit=2000)
        except OSError:
            return []
        records: list[dict[str, Any]] = []
        for line in lines:
            if not line.strip():
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(payload, dict):
                mode = payload.get("execution_account_mode", "DEMO")
                if mode != self.execution_account.mode:
                    continue
                if mode == "REAL" and (
                    payload.get("execution_account_login") != self.execution_account.login
                    or payload.get("execution_account_server") != self.execution_account.server
                ):
                    continue
                records.append(self._compact_execution_log_record(payload))
        self.execution_log_cache = records
        self.execution_log_cache_signature = signature
        return records

    def _execution_plan_key(
        self,
        order: ExecutionOrder,
    ) -> tuple[str, str, float, float, float, str] | None:
        entry = self._positive_float(getattr(order, "entry_price", None))
        stop = self._positive_float(getattr(order, "stop", None))
        target = (
            0.0
            if self._is_no_target_model(order)
            else self._positive_float(getattr(order, "target", None))
        )
        if entry is None or stop is None or target is None:
            return None
        return (
            str(order.symbol or "").upper(),
            str(order.side or "").upper(),
            round(float(entry), 6),
            round(float(stop), 6),
            round(float(target), 6),
            self._model26_order_route(order),
        )

    def _record_plan_key(
        self,
        record: dict[str, Any],
    ) -> tuple[str, str, float, float, float, str] | None:
        entry = self._positive_float(record.get("entry_price"))
        stop = self._positive_float(record.get("stop"))
        record_model = str(record.get("operational_model") or "").upper()
        record_snapshot = dict(record.get("plan_snapshot") or {})
        record_parameters = dict(
            record_snapshot.get("stop_management_parameters") or {}
        )
        effective_model = (
            str(record_parameters.get("source_operational_model") or "").upper()
            if _is_basket_model(record_model)
            else record_model
        ) or record_model
        record_uses_no_target = is_model24(record_model) or is_model25(record_model) or self._model_uses_no_target(
            effective_model,
            record_parameters.get("active_entry_order_type"),
        )
        target = (
            0.0
            if record_uses_no_target
            else self._positive_float(record.get("target"))
        )
        if entry is None or stop is None or target is None:
            return None
        return (
            str(record.get("symbol") or "").upper(),
            str(record.get("side") or "").upper(),
            round(float(entry), 6),
            round(float(stop), 6),
            round(float(target), 6),
            (
                str(record_parameters.get("active_signal_kind") or "").upper()
                if is_model26(effective_model) or is_model27(effective_model)
                else ""
            ),
        )

    def _order_send(self, request: dict[str, object]) -> object | None:
        try:
            with _MT5_ORDER_SEND_LOCK:
                return self._checked_order_send(request)
        except Exception as exc:  # noqa: BLE001 - ponte externa MT5
            return _ExecutionSendException(exc)

    def cancel_downtrend_reinforcement_pending(self):
        from application.reinforcement_pending import cancel_downtrend_pending
        with _MT5_ORDER_SEND_LOCK:
            return cancel_downtrend_pending(self)

    def cancel_weekly_pending_orders(self, *, exclude_symbols: tuple[str, ...]) -> dict[str, object]:
        """Cancel only this robot's non-exempt pending orders, with account checks."""
        rejection = self._initialize_check() or self._demo_account_check()
        if rejection is not None:
            return {"remaining": 1, "cancelled": 0, "message": rejection.message}

        def eligible():
            orders = self.mt5.orders_get()
            if orders is None:
                raise RuntimeError("Leitura de pendencias MT5 indisponivel.")
            return [o for o in orders
                    if getattr(o, "magic", None) == self.magic
                    and str(getattr(o, "symbol", "")).upper() not in exclude_symbols]

        cancelled = 0
        with _MT5_ORDER_SEND_LOCK:
            for order in eligible():
                response = self._checked_order_send({
                    "action": self.mt5.TRADE_ACTION_REMOVE,
                    "order": int(order.ticket),
                    "symbol": order.symbol,
                    "comment": "TraderIA weekly close",
                })
                if getattr(response, "retcode", None) == getattr(self.mt5, "TRADE_RETCODE_DONE", 10009):
                    cancelled += 1
                self._write_management_log({
                    "type": "WEEKLY_PENDING_CANCEL", "ticket": int(order.ticket),
                    "symbol": order.symbol, "retcode": getattr(response, "retcode", None),
                })
            remaining = len(eligible())
        return {"remaining": remaining, "cancelled": cancelled}

    def _checked_order_send(self, request: dict[str, object]) -> object | None:
        """Revalidate account and broker checks at the transport boundary."""
        request = dict(request)
        if "comment" in request:
            request["comment"] = self._compact_mt5_comment(str(request["comment"]))
        consent = self._additional_real_consent_check(request)
        if consent:
            return _ExecutionSendException(RuntimeError(consent))
        permissions = read_permissions(self.mt5)
        if not permissions_allowed(permissions):
            return _ExecutionSendException(RuntimeError(
                "Envio bloqueado pelas permissoes MT5. " + permissions_label(permissions)
            ))
        rejection = self._demo_account_check()
        if rejection is not None:
            return _ExecutionSendException(RuntimeError(rejection.message))
        check = self._order_check(request)
        if check is None or not self._order_check_passed(check):
            message = (
                "Envio bloqueado: order_check indisponivel. " + self._last_error_message()
                if check is None else self._order_check_message(check)
            )
            return _ExecutionSendException(RuntimeError(message))
        rejection = self._demo_account_check()
        if rejection is not None:
            return _ExecutionSendException(RuntimeError(rejection.message))
        permissions = read_permissions(self.mt5)
        if not permissions_allowed(permissions):
            return _ExecutionSendException(RuntimeError(
                "Envio bloqueado pelas permissoes MT5. " + permissions_label(permissions)
            ))
        consent = self._additional_real_consent_check(request)
        if consent:
            return _ExecutionSendException(RuntimeError(consent))
        from core.weekly_robot_schedule import weekly_entry_allowed
        action = request.get("action")
        entry = (
            action == getattr(self.mt5, "TRADE_ACTION_PENDING", -1)
            or (action == getattr(self.mt5, "TRADE_ACTION_DEAL", -2) and not request.get("position"))
        )
        if entry and not weekly_entry_allowed(str(request.get("symbol", ""))):
            return _ExecutionSendException(RuntimeError("Agenda semanal fechada para este ativo; somente BTCUSD liberado."))
        source_order = getattr(self, '_parallel_source_order', None)
        if entry and self.execution_account.mode == 'DEMO' and str(request.get('symbol', '')).upper() == 'XAUUSD':
            from application.demo_gold_volatility import entry_rejection as gold_entry_rejection
            candidate = source_order or SimpleNamespace(symbol='XAUUSD', side='',
                                                        operational_model='', plan_snapshot={})
            error = gold_entry_rejection(self, candidate)
            if error:
                return SimpleNamespace(retcode=10013, comment=error, order=0, deal=0)
        if entry and source_order is not None and self.execution_account.mode == 'DEMO':
            from application.parallel_account_dispatch import publish
            self._parallel_intent = publish(self, source_order)
        return self.mt5.order_send(request)

    def _additional_real_consent_check(self, request: dict[str, object]) -> str | None:
        control = os.getenv("TRADERIA_ADDITIONAL_REAL_CONTROL", "")
        if not control:
            return None
        from core.dual_mt5 import real_control_allows

        action = request.get("action")
        entry = (
            action == getattr(self.mt5, "TRADE_ACTION_PENDING", -1)
            or (action == getattr(self.mt5, "TRADE_ACTION_DEAL", -2) and not request.get("position"))
        )
        if not real_control_allows(entry=entry, path=Path(control)):
            return "Conta Real adicional desautorizada para esta acao."
        if entry:
            from core.dual_mt5 import PROJECT, read_json
            if read_json(PROJECT / ".traderia" / "mt5_demo_robot_online_state.json").get("online") is not True:
                return "Novas entradas Real suspensas: robo principal desarmado."
        return None

    def _order_check(self, request: dict[str, object]) -> object | None:
        order_check = getattr(self.mt5, "order_check", None)
        if not callable(order_check):
            return None
        try:
            return order_check(request)
        except Exception:  # noqa: BLE001 - ponte externa MT5
            return None

    def _order_check_passed(self, check: object) -> bool:
        retcode = self._order_check_retcode(check)
        if retcode is None:
            return False
        return int(retcode) == 0 or int(retcode) in self._success_retcodes()

    def _order_check_message(self, check: object) -> str:
        comment = self._order_check_comment(check)
        retcode = self._order_check_retcode(check)
        if comment:
            return f"MT5 order_check rejeitou fechamento: {comment} (retcode={retcode})."
        return f"MT5 order_check rejeitou fechamento (retcode={retcode})."

    def _order_check_retcode(self, check: object | None) -> int | None:
        if check is None:
            return None
        value = getattr(check, "retcode", None)
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    def _order_check_comment(self, check: object | None) -> str | None:
        if check is None:
            return None
        comment = str(getattr(check, "comment", "") or "").strip()
        return comment or None

    def _last_error_payload(self) -> object:
        last_error = getattr(self.mt5, "last_error", None)
        if not callable(last_error):
            return None
        try:
            return last_error()
        except Exception:  # noqa: BLE001 - ponte externa MT5
            return None

    def _last_error_message(self) -> str:
        error = self._last_error_payload()
        if error in (None, ""):
            return "last_error indisponivel"
        return str(error)

    def _last_error_code(self) -> int | None:
        error = self._last_error_payload()
        if isinstance(error, (tuple, list)) and error:
            try:
                return int(error[0])
            except (TypeError, ValueError):
                return None
        return None

    def _success_retcodes(self) -> set[int]:
        codes: set[int] = set()
        for name in ("TRADE_RETCODE_DONE", "TRADE_RETCODE_DONE_PARTIAL"):
            value = getattr(self.mt5, name, None)
            if value is None:
                continue
            try:
                codes.add(int(value))
            except (TypeError, ValueError):
                continue
        return codes

    def _result_from_response(
        self,
        response: object,
        *,
        order_check: object | None = None,
    ) -> ExecutionResult:
        if isinstance(response, _ExecutionSendException):
            return ExecutionResult(
                accepted=False,
                status="ERROR",
                message=(f"Falha ao chamar MT5 order_send: {response.error}. "
                         + permissions_label(read_permissions(self.mt5))),
                error_code=self._last_error_code(),
            )
        if response is None:
            check_comment = self._order_check_comment(order_check)
            check_retcode = self._order_check_retcode(order_check)
            check_detail = (
                f"; order_check={check_comment} retcode={check_retcode}"
                if order_check is not None
                else ""
            )
            return ExecutionResult(
                accepted=False,
                status="ERROR",
                message=(
                    "MT5 retornou resposta vazia ao enviar ordem "
                    f"({self._last_error_message()}{check_detail}). "
                    + permissions_label(read_permissions(self.mt5))
                ),
                error_code=self._last_error_code(),
            )
        retcode = int(getattr(response, "retcode", -1))
        done = retcode in self._success_retcodes()
        return ExecutionResult(
            accepted=done,
            status="ACCEPTED" if done else "REJECTED",
            message=(str(getattr(response, "comment", "")) or self._message(done))
            + ("" if done else "; " + permissions_label(read_permissions(self.mt5))),
            ticket=self._ticket(response),
            executed_price=self._executed_price(response),
            error_code=None if done else retcode,
        )

    def _native_indicator_source_preflight(
        self,
        order: ExecutionOrder,
    ) -> ExecutionResult | None:
        """M8-M17 so entram com indicadores nativos do mesmo candle M5."""
        model = str(getattr(order, "operational_model", "") or "").upper()
        snapshot = dict(getattr(order, "plan_snapshot", None) or {})
        parameters = dict(snapshot.get("stop_management_parameters") or {})
        if _is_basket_model(model):
            # M23 nao cria sinal proprio: preserva o gate nativo do modelo que
            # originou a entrada, sem copiar seu SL ou TP.
            model = str(parameters.get("source_operational_model") or "").upper()
        native_models = {
            MODEL_8_ID,
            *XAU_TREND_FILTER_MODEL_IDS,
            *FOREX_SMA_RSI_MODEL_IDS,
        }
        if model not in native_models:
            return None
        source = str(
            snapshot.get("indicator_source")
            or parameters.get("indicator_source")
            or ""
        ).upper()
        indicator_candle = str(
            snapshot.get("indicator_closed_candle_time")
            or parameters.get("indicator_closed_candle_time")
            or ""
        ).strip()
        plan_candle = str(snapshot.get("candle_time") or "").strip()
        if (
            source in {
                "MT5_NATIVE",
                "LOCAL_MT5_CLOSED_CANDLES_200",
                "LOCAL_MT5_CANDLES_52",
            }
            and indicator_candle
            and indicator_candle == plan_candle
        ):
            return None
        return ExecutionResult(
            accepted=False,
            status="REJECTED",
            message=(
                "Modelos M5 bloqueados: indicadores devem usar a janela "
                "deslizante de 200 velas fechadas (ou snapshot MT5 nativo) e "
                "pertencer ao mesmo candle M5 fechado do Trade Plan."
            ),
        )

    def _ticket(self, response: object) -> int | None:
        for name in ("order", "deal"):
            value = getattr(response, name, None)
            if value:
                return int(value)
        return None

    def _executed_price(self, response: object) -> float | None:
        value = getattr(response, "price", None)
        if value is None:
            return None
        return float(value)

    def _message(self, accepted: bool) -> str:
        if accepted:
            return "Ordem demo aceita pelo MT5."
        return "Ordem demo rejeitada pelo MT5."

    def _write_log(
        self,
        order: ExecutionOrder,
        result: ExecutionResult,
    ) -> None:
        if result.accepted and is_model23(order.operational_model):
            effective = getattr(self, "_m30_effective_request", {})
            self._m30_last_accepted = (result.ticket, replace(order,
                stop=float(effective.get("sl", order.stop)),
                target=float(effective.get("tp", order.target) or 0),
                quantity=float(effective.get("volume", order.quantity))))
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "timestamp": datetime.now().astimezone().isoformat(),
            "execution_account_mode": self.execution_account.mode,
            "execution_account_login": self.execution_account.login,
            "execution_account_server": self.execution_account.server,
            "mt5_permissions_at_log": read_permissions(self.mt5) if not result.accepted else None,
            "symbol": order.symbol,
            "side": order.side,
            "quantity": order.quantity,
            "entry_price": order.entry_price,
            "stop": order.stop,
            "target": order.target,
            "accepted": result.accepted,
            "status": result.status,
            "message": result.message,
            "ticket": result.ticket,
            "executed_price": result.executed_price,
            "error_code": result.error_code,
            "plan_identity": getattr(order, "plan_identity", "N/D"),
            "entry_setup": getattr(order, "entry_setup", "N/D"),
            "exit_setup": getattr(order, "exit_setup", "DYNAMIC_POSITION_MANAGER"),
            "exit_policy": getattr(order, "exit_policy", "DYNAMIC_POSITION_MANAGER"),
            "alpha_id": getattr(order, "alpha_id", "ALPHA001"),
            "alpha_version": getattr(order, "alpha_version", "v1"),
            "beta_id": getattr(order, "beta_id", "BETA001"),
            "beta_version": getattr(order, "beta_version", "BETA v1"),
            "beta_mode": getattr(order, "beta_mode", "PROTECT_ONLY"),
            "operational_model": getattr(
                order,
                "operational_model",
                "MODELO_1_ALPHA_ATUAL",
            ),
            "plan_snapshot": getattr(order, "plan_snapshot", None) or {},
        }
        if result.accepted:
            try:
                observed_account = self.mt5.account_info()
                payload["observed_account_login"] = getattr(observed_account, "login", None)
                payload["observed_account_server"] = getattr(observed_account, "server", None)
            except Exception:
                payload["observed_account_login"] = None
                payload["observed_account_server"] = None
        append_record(self.log_path, payload)
        if self.execution_log_cache is not None:
            self.execution_log_cache.append(
                self._compact_execution_log_record(payload)
            )
            if len(self.execution_log_cache) > 2000:
                del self.execution_log_cache[:-2000]
            try:
                stat = self.log_path.stat()
                self.execution_log_cache_signature = (
                    int(stat.st_mtime_ns),
                    int(stat.st_size),
                )
            except OSError:
                self.execution_log_cache_signature = None

    def _order_comment(self, order: ExecutionOrder) -> str:
        return self._compact_mt5_comment(self._raw_order_comment(order))

    @staticmethod
    def _compact_mt5_comment(comment: str) -> str:
        # This terminal rejects 30+ characters. Never truncate identity tokens.
        if len(comment) > 29:
            for suffix in (" reverse cleanup", " replace"):
                if comment.endswith(suffix):
                    comment = comment[:-len(suffix)]
                    break
        if len(comment) > 29 and comment.startswith("TraderIA "):
            comment = comment[len("TraderIA "):]
        if len(comment) > 29:
            raise ValueError("Comentario MT5 excede 29 caracteres; identidade preservada, envio bloqueado")
        return comment

    def _raw_order_comment(self, order: ExecutionOrder) -> str:
        from application.gold_mirror_reinforcement import is_mirror
        p = (order.plan_snapshot or {}).get("stop_management_parameters") or {}
        if is_mirror(p):
            source = int(p["reinforcement_source"])
            route = "M30" if is_model30(order.operational_model) else "M29" if is_model29(order.operational_model) else "M23 S29"
            origin = f"M{source}" if route == "M23 S29" else f"S{source}"
            return f"TraderIA {route} {origin} INV R1"
        if is_model30(order.operational_model):
            return model30_comment(order)
        if is_model25(getattr(order, "operational_model", "")):
            base = model25_order_comment(getattr(order, "operational_model", ""))
            role = self._model25_order_role(order)
            return f"{base} {role}" if role in {"INITIAL", "REENTRY"} else base
        if is_model24(getattr(order, "operational_model", "")):
            base = model24_order_comment(getattr(order, "operational_model", ""))
            role = self._model24_order_role(order)
            return (
                f"{base} {role}"
                if role in {"INITIAL", "REENTRY", "CONTINUATION"}
                else base
            )
        if is_model29(getattr(order, "operational_model", "")):
            base = model29_order_comment(getattr(order, "operational_model", ""))
            token = model29_entry_type_token(self._model29_order_entry_type(order))
            return f"{base} {token}" if token else base
        if is_model23(getattr(order, "operational_model", "")):
            base = model23_order_comment(getattr(order, "operational_model", ""))
            if str(order.operational_model).endswith("_SOURCE_M29"):
                p = dict((getattr(order,"plan_snapshot",None) or {}).get("stop_management_parameters") or {})
                if p.get("m23_m29_origin_source") in {"M7", "M8", "M10", "M18", "M20"}:
                    base += " " + p["m23_m29_origin_source"]
            entry_type_token = model23_entry_type_token(
                self._model23_order_entry_type(order)
            )
            return f"{base} {entry_type_token}" if entry_type_token else base
        if is_model26(getattr(order, "operational_model", "")) or is_model27(
            getattr(order, "operational_model", "")
        ):
            route = self._model26_order_route(order)
            base = f"TraderIA {self._model_comment(getattr(order, 'operational_model', ''))}"
            return f"{base} {route}" if route else base
        return f"TraderIA {self._model_comment(getattr(order, 'operational_model', ''))}"

    def _model26_order_route(self, order: ExecutionOrder) -> str:
        """Retorna token curto e estavel para separar as duas rotas M26."""
        if not (
            is_model26(self._effective_operational_model(order))
            or is_model27(self._effective_operational_model(order))
        ):
            return ""
        snapshot = dict(getattr(order, "plan_snapshot", None) or {})
        parameters = dict(snapshot.get("stop_management_parameters") or {})
        route = str(parameters.get("active_signal_kind") or "").upper()
        if route == "CONTINUATION":
            return "CONT"
        if route == "LATERALIZATION":
            return "LAT"
        if route == "EXHAUSTION":
            return "EXH"
        return ""

    def _model_comment(self, operational_model: object) -> str:
        model = str(operational_model or "").upper()
        match = re.search(r"(?:MODELO[_ ]?|^M)(\d{1,2})(?:_|\b)", model)
        if match is not None:
            number = int(match.group(1))
            if 1 <= number <= 30:
                return f"M{number}"
        if model in {
            "MODELO_2_ESPELHO_BETA2_RR1",
            "MODELO_2_LAB_ALPHA_SUGERIDA_1_PLUS",
        }:
            return "M2"
        if model in {
            "MODELO_3_RR3",
            "MODELO_3_LAB_ALPHA_SUGERIDA_2_PLUS",
        }:
            return "M3"
        if model in {
            "MODELO_4_ESPELHO_M1",
            "MODELO_4_LAB_CONTEXTUAL_MTF",
        }:
            return "M4"
        if model in {
            "MODELO_5_PESQUISA_CONSOLIDADO",
            "MODELO_5_PRICE_ACTION",
            "MODELO_5_LAB_CONSOLIDADO",
        }:
            return "M5"
        if model in {
            "MODELO_6_TREND_MOMENTUM_ORIGINAL",
            "MODELO_6_ESPELHO_M5",
        }:
            return "M6"
        if model == "MODELO_7_TREND_MOMENTUM_DYNAMIC":
            return "M7"
        if model == "MODELO_8_TREND_PULLBACK_H1_M5":
            return "M8"
        if model == "MODELO_9_TREND_PULLBACK_M15_M1":
            return "M9"
        if model == "MODELO_10_TREND_PULLBACK_D1_M15":
            return "M10"
        return "M1"

    def _write_management_log(self, payload: dict[str, Any]) -> None:
        if payload.get("accepted") is False or payload.get("status") in {"ERROR", "REJECTED"}:
            payload = {**payload, "mt5_permissions_at_log": read_permissions(self.mt5)}
        self.management_log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.management_log_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(payload, ensure_ascii=True) + "\n")
