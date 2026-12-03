from django.db import transaction
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .engine import DEFAULT_SYMBOLS, scan_symbol
from .models import Position, Trade
from .serializers import PositionSerializer, TradeSerializer

STARTING_CASH = 100000.0

@api_view(["GET"])
def health(request):
    return Response({"status": "ok", "application": "NSE Algo Trader",
                     "mode": "paper trading only"})

@api_view(["GET"])
def scan(request):
    symbols_param = request.query_params.get("symbols", "")
    symbols = [s.strip().upper() for s in symbols_param.split(",") if s.strip()]
    symbols = symbols[:20] if symbols else DEFAULT_SYMBOLS
    results = []
    for symbol in symbols:
        result = scan_symbol(symbol)
        if isinstance(result, tuple):
            result = result[0]
        results.append(result)
    return Response({"count": len(results), "results": results})

@api_view(["GET"])
def account(request):
    positions = Position.objects.all()
    trades = Trade.objects.all()
    used = sum(p.entry_price * p.quantity for p in positions)
    realised = sum(t.pnl for t in trades)
    cash = STARTING_CASH - used + realised
    position_data = PositionSerializer(positions, many=True).data
    trade_data = TradeSerializer(trades[:50], many=True).data
    return Response({
        "starting_cash": STARTING_CASH,
        "cash": round(cash, 2),
        "invested": round(used, 2),
        "realised_pnl": round(realised, 2),
        "positions": position_data,
        "trades": trade_data,
    })

@api_view(["GET"])
def trades(request):
    return Response(TradeSerializer(Trade.objects.all()[:100], many=True).data)

@api_view(["POST"])
def paper_run(request):
    symbols = request.data.get("symbols", DEFAULT_SYMBOLS)
    if not isinstance(symbols, list) or not symbols:
        return Response({"error": "symbols must be a non-empty list"}, status=400)
    actions = []
    for symbol in [str(s).upper() for s in symbols[:20]]:
        result = scan_symbol(symbol)
        if isinstance(result, tuple):
            summary, df = result
        else:
            summary, df = result, None
        if not summary.get("available"):
            actions.append({"symbol": symbol, "action": "SKIPPED", "detail": summary.get("error")})
            continue
        price = summary["price"]
        existing = Position.objects.filter(symbol=symbol).first()
        if existing:
            # Use current daily candle range; stop is conservatively checked first.
            candle = df.iloc[-1]
            exit_price, reason = None, None
            if float(candle["Low"]) <= existing.stop_price:
                exit_price, reason = existing.stop_price, "STOP LOSS"
            elif float(candle["High"]) >= existing.target_price:
                exit_price, reason = existing.target_price, "TARGET"
            elif summary["signal"] == "SELL":
                exit_price, reason = price, "SELL SIGNAL"
            if exit_price is not None:
                pnl = (exit_price - existing.entry_price) * existing.quantity
                with transaction.atomic():
                    Trade.objects.create(symbol=symbol, entry_price=existing.entry_price,
                        exit_price=exit_price, quantity=existing.quantity,
                        pnl=round(pnl, 2), reason=reason)
                    existing.delete()
                actions.append({"symbol": symbol, "action": "CLOSED",
                                "reason": reason, "pnl": round(pnl, 2)})
            else:
                actions.append({"symbol": symbol, "action": "HELD"})
        elif summary["signal"] == "BUY" and summary["support"] and summary["support"] < price:
            positions = Position.objects.all()
            invested = sum(p.entry_price * p.quantity for p in positions)
            realised = sum(t.pnl for t in Trade.objects.all())
            cash = STARTING_CASH - invested + realised
            risk_per_share = price - summary["support"]
            risk_qty = int((max(cash, 0) * 0.01) / risk_per_share) if risk_per_share > 0 else 0
            allocation_qty = int((max(cash, 0) * 0.20) / price) if price > 0 else 0
            qty = min(risk_qty, allocation_qty)
            if qty > 0 and qty * price <= cash:
                Position.objects.create(symbol=symbol, entry_price=price,
                    stop_price=summary["support"],
                    target_price=price + 2 * risk_per_share, quantity=qty)
                actions.append({"symbol": symbol, "action": "OPENED",
                                "quantity": qty, "entry": price})
            else:
                actions.append({"symbol": symbol, "action": "NO TRADE",
                                "detail": "Risk or allocation sizing produced zero shares."})
        else:
            actions.append({"symbol": symbol, "action": summary["signal"]})
    return Response({"message": "Paper trading scan completed. No real orders were sent.",
                     "actions": actions})


@api_view(["GET", "POST"])
def hhhl_run(request):
    """HH-HL paper simulation. POST {candles:[...], rr:2|3, start_balance, max_trades};
    GET runs on synthetic demo candles."""
    from .hhhl import Config, run, synthetic_candles
    data = request.data if request.method == "POST" else request.query_params
    try:
        cfg = Config(rr=float(data.get("rr", 2)),
                     start_balance=float(data.get("start_balance", 10000)),
                     max_trades=int(data.get("max_trades", 3)))
    except (TypeError, ValueError):
        return Response({"error": "invalid config"}, status=400)
    if cfg.rr not in (2.0, 3.0):
        return Response({"error": "rr must be 2 or 3"}, status=400)
    candles = data.get("candles") if request.method == "POST" else None
    demo = candles is None
    if demo:
        candles = synthetic_candles()
    result = run(candles, cfg)
    result["data_source"] = "synthetic demo candles" if demo else "provided candles"
    return Response(result)
