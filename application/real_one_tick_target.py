"""Opt-in price-only adjustment for fresh Real entries mirrored from Demo."""
from decimal import Decimal, DecimalException


def _number(value):
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError("Non-finite price")
    return result


def adjust_request(provider, order, request, quote, *, enabled):
    """Return unchanged request when the one-tick adjustment cannot be validated."""
    if not enabled or provider.execution_account.mode != "REAL":
        return request
    context = getattr(provider, "_demo_follow_context", None) or {}
    record = context.get("record") or {}
    action = request.get("action")
    if (
        not record.get("parallel")
        or request.get("position")
        or request.get("position_by")
        or action not in (provider.mt5.TRADE_ACTION_DEAL, provider.mt5.TRADE_ACTION_PENDING)
    ):
        return request
    try:
        target = _number(request.get("tp") or 0)
        if target <= 0 or target != _number(record["order"]["target"]):
            return request
        if request["symbol"] != record["order"]["symbol"] or order.symbol != request["symbol"]:
            return request
        side = str(order.side).upper()
        if side not in ("BUY", "SELL") or side != str(record["order"]["side"]).upper():
            return request
        info = provider.mt5.symbol_info(order.symbol)
        tick = _number(info.trade_tick_size)
        point = _number(info.point)
        stops = _number(info.trade_stops_level)
        freeze = _number(info.trade_freeze_level)
        entry = _number(request["price"])
        bid, ask = _number(quote.bid), _number(quote.ask)
        if min(tick, point, entry, bid, ask) <= 0 or stops < 0 or freeze < 0 or ask < bid:
            return request
        if target % tick:
            return request
        minimum = max(stops, freeze) * point
        adjusted = target - tick if side == "BUY" else target + tick
        entry_gap = adjusted - entry if side == "BUY" else entry - adjusted
        if adjusted <= 0 or entry_gap <= 0:
            return request
        reference = entry if action == provider.mt5.TRADE_ACTION_PENDING else (bid if side == "BUY" else ask)
        gap = adjusted - reference if side == "BUY" else reference - adjusted
        if gap <= 0 or gap < minimum or adjusted % point:
            return request
        return {**request, "tp": float(adjusted)}
    except (AttributeError, DecimalException, KeyError, OSError, RuntimeError, TypeError, ValueError):
        return request
