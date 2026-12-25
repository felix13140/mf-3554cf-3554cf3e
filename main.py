import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

LOOKBACK = 8
history = {}


def on_batch(state, batch):
    for symbol in state.symbols:
        close = state.close(symbol)
        if close is None:
            continue
        history.setdefault(symbol, []).append(close)
    if state.warming_up:
        return []

    ranked = []
    for symbol, closes in history.items():
        if len(closes) <= LOOKBACK or closes[-1 - LOOKBACK] <= 0:
            continue
        ranked.append((closes[-1] / closes[-1 - LOOKBACK], symbol))
    ranked.sort(reverse=True)
    target = ranked[0][1] if ranked and ranked[0][0] > 1.0 else None

    orders = []
    for symbol, holding in list(state.positions.items()):
        if symbol != target and holding.qty > 0:
            orders.append({
                "side": "sell",
                "symbol": symbol,
                "qty": holding.qty,
                "max_slippage_bps": 10_000,
            })
    if target and target not in state.positions and state.close(target) is not None:
        room = state.weight_room(target)
        spend = min(state.cash, room)
        minimum = int(state.hello["fees"]["min_notional_quote_units"])
        if spend >= minimum:
            orders.append({
                "side": "buy",
                "symbol": target,
                "notional_quote_units": spend,
                "max_slippage_bps": 10_000,
            })
    limit = state.hello["caps"]["max_orders_per_bar"]
    return orders[:limit]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
