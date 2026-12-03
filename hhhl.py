"""HH-HL paper-trading strategy (pure Python, deterministic, no broker calls).

Rules (from the user's strategy):
  1. A red candle followed by a green candle forms a swing low.
  2. If that swing low is HIGHER than the previous swing low -> Higher Low (HL).
  3. Entry = open of the NEXT candle after that green candle (long / CE).
  4. Stop loss = low of the green candle.
  5. Target = entry + RR * risk, RR is 2 or 3.
  6. If stop and target are both touched in one candle, stop is assumed first.
Candle = dict(time, open, high, low, close). Runs on the underlying (Nifty)
as a proxy; option-premium simulation needs an option feed.
"""
from dataclasses import dataclass, asdict


@dataclass
class Config:
    rr: float = 2.0                 # 2 or 3
    start_balance: float = 10000.0
    risk_pct: float = 2.0           # % of balance risked per trade
    max_trades: int = 3             # stop after N trades (0 = unlimited)


def _red(c):
    return c["close"] < c["open"]


def _green(c):
    return c["close"] > c["open"]


def run(candles, cfg=None):
    cfg = cfg or Config()
    balance = cfg.start_balance
    trades, pos = [], None
    last_swing_low = None
    entries_by_day = {}

    for i in range(1, len(candles)):
        c = candles[i]

        # manage open position first
        if pos:
            reason = exit_px = None
            if c["low"] <= pos["sl"]:
                reason, exit_px = "STOP LOSS", pos["sl"]
            elif c["high"] >= pos["target"]:
                reason, exit_px = "TARGET", pos["target"]
            if reason:
                pnl = round((exit_px - pos["entry"]) * pos["qty"], 2)
                balance += pnl
                trades.append({**pos, "exit": exit_px, "exit_time": c["time"],
                               "reason": reason, "pnl": pnl,
                               "balance": round(balance, 2)})
                pos = None
                if cfg.max_trades and len(trades) >= cfg.max_trades:
                    break
            else:
                continue

        # signal: previous candle green, the one before it red
        if i < 2 or pos:
            continue
        red, green = candles[i - 2], candles[i - 1]
        if not (_red(red) and _green(green)):
            continue
        swing_low = min(red["low"], green["low"])
        is_hl = last_swing_low is not None and swing_low > last_swing_low
        last_swing_low = swing_low
        if not is_hl:
            continue

        entry, sl = c["open"], green["low"]
        risk = entry - sl
        if risk <= 0:
            continue
        qty = (balance * cfg.risk_pct / 100) / risk
        day = str(c["time"])[:10]
        entries_by_day[day] = entries_by_day.get(day, 0) + 1
        pos = {"entry_time": c["time"], "entry": entry, "sl": sl,
               "target": round(entry + cfg.rr * risk, 2),
               "qty": round(qty, 4), "rr": cfg.rr}
        # the entry candle itself can hit SL/target
        if c["low"] <= sl or c["high"] >= pos["target"]:
            hit_sl = c["low"] <= sl
            exit_px = sl if hit_sl else pos["target"]
            pnl = round((exit_px - entry) * pos["qty"], 2)
            balance += pnl
            trades.append({**pos, "exit": exit_px, "exit_time": c["time"],
                           "reason": "STOP LOSS" if hit_sl else "TARGET",
                           "pnl": pnl, "balance": round(balance, 2)})
            pos = None
            if cfg.max_trades and len(trades) >= cfg.max_trades:
                break

    wins = sum(1 for t in trades if t["pnl"] > 0)
    return {
        "config": asdict(cfg),
        "trades": trades,
        "open_position": pos,
        "entries_by_day": entries_by_day,
        "total_entries": sum(entries_by_day.values()),
        "wins": wins,
        "losses": len(trades) - wins,
        "end_balance": round(balance, 2),
        "net_pnl": round(balance - cfg.start_balance, 2),
    }


def synthetic_candles(n=375, start=24500.0, seed=7):
    """Random-walk 1-min candles for demo/testing (NOT real market data)."""
    import random
    rnd = random.Random(seed)
    out, px = [], start
    for k in range(n):
        o = px
        c = o + rnd.gauss(0, 6)
        h = max(o, c) + abs(rnd.gauss(0, 3))
        l = min(o, c) - abs(rnd.gauss(0, 3))
        out.append({"time": f"2026-12-02T{9 + (15 + k) // 60:02d}:{(15 + k) % 60:02d}",
                    "open": round(o, 2), "high": round(h, 2),
                    "low": round(l, 2), "close": round(c, 2)})
        px = c
    return out
