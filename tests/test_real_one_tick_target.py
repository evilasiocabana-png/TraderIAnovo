from types import SimpleNamespace as NS
import unittest
from application.real_one_tick_target import adjust_request

class RealTickTest(unittest.TestCase):
    def check(self, *, side="BUY", target=110, source=None, mode="REAL",
              parallel=True, enabled=True, action=1, position=0, price=100,
              bid=99.75, ask=100, step=.25, point=.01, stops=100, freeze=0,
              expected=None):
        info = NS(trade_tick_size=step, point=point,
                  trade_stops_level=stops, trade_freeze_level=freeze)
        order = NS(symbol="FAKE", side=side)
        record = {"parallel": parallel, "order": {
            "symbol": order.symbol, "side": side,
            "target": target if source is None else source}}
        mt5 = NS(TRADE_ACTION_DEAL=1, TRADE_ACTION_PENDING=5,
                 symbol_info=lambda _: info)
        provider = NS(execution_account=NS(mode=mode), mt5=mt5,
                      _demo_follow_context={"record": record})
        request = {"action": action, "position": position, "price": price,
                   "symbol": order.symbol, "sl": 95 if side == "BUY" else 105,
                   "tp": target, "volume": .02}
        self.assertEqual(adjust_request(provider, order, request, NS(bid=bid, ask=ask),
                                       enabled=enabled),
                         dict(request, tp=target if expected is None else expected))
        self.assertEqual(request["tp"], target)

    def test_buy(self): self.check(expected=109.75)
    def test_sell(self): self.check(side="SELL", target=90, expected=90.25)
    def test_demo(self): self.check(mode="DEMO")
    def test_no_tp(self): self.check(target=0)
    def test_off(self): self.check(enabled=False)
    def test_nonparallel(self): self.check(parallel=False)
    def test_position(self): self.check(position=123)
    def test_modify(self): self.check(action=7)
    def test_different_source_tp(self): self.check(source=111)
    def test_off_grid(self): self.check(target=110.1)
    def test_invalid_tick(self): self.check(step=0)
    def test_bid_ask_inverted(self): self.check(bid=101)
    def test_market_minimum(self): self.check(target=100.5)
    def test_pending_minimum(self): self.check(action=5, price=109, bid=108, ask=108.25)
    def test_pending_valid(self): self.check(action=5, price=105, expected=109.75)
    def test_freeze_level(self): self.check(freeze=2000)
    def test_crosses_entry(self): self.check(target=100.25)
    def test_market_sell_minimum(self): self.check(side="SELL", target=99.5)

if __name__ == "__main__":
    unittest.main()
