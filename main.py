"""Dual-window momentum breakout bot for agent-fun/bars-replay/v1 (cbBTC, 1m bars).

Strategy, in plain terms
------------------------
Long only, one position at a time, full cash on each entry. A buy is taken
only when the market is already moving up on two horizons at once: the
30-minute close-to-close return and the 120-minute return both clear
+0.35%. That double confirmation filters out one-minute noise and the
many flat bars in this pool, where the price often does not move at all,
and the higher bar keeps the bot out of weak breakouts that then range
sideways for hours.

Once in, the exit is mechanical and needs no further prediction:
  * take profit at +3.0% above the entry close,
  * hard stop at -0.5% below the entry close,
  * trailing stop 0.9% below the highest close seen since entry.
After an exit the bot sits out for 10 bars so it cannot immediately
re-enter the same whipsaw. No buys are taken in the final 35 bars, so a
position is never opened just to be flattened at the window end.

Why these numbers: a full-size round trip costs roughly 0.4% here
(4 bps fee + 2 bps slippage + price impact against a ~$600k pool depth,
each way), so a trade must catch a move well above that. The wide
trailing stop lets a real trend run instead of chopping the position
out on the pool's ordinary 0.5% wiggles; the exits, not the entries,
do most of the work. The parameters were tuned on the kit's frozen
24h dev window and cleared the dev gate with margin there.

Protocol
--------
Newline-delimited JSON on stdin/stdout, one reply per batch echoing its
seq. All decisions use integer arithmetic on the bar closes (ratios are
compared by cross-multiplication), so two runs on the same data produce
the same orders byte for byte. No network, no wall clock, no files, no
randomness, no environment reads: the only inputs are hello and the
batches the harness sends.
"""

import json
import sys

SYMBOL = "CBBTC"

# Entry: both windows must clear +35 bps (0.35%).
ENTRY_BPS = 35
SHORT_WINDOW = 30
LONG_WINDOW = 120
# Exits, in bps against the entry close / the peak close since entry.
TAKE_PROFIT_BPS = 300
HARD_STOP_BPS = 50
TRAIL_BPS = 90
# Bars to sit out after an exit decision.
COOLDOWN_BARS = 10
# Do not open a position this close to the end of the window.
NO_BUY_TAIL_BARS = 35
# Last bar index is 1439 on a 1440-bar window; derived from seqs seen.
WINDOW_BARS = 1440
# Generous enough that a normal one-bar gap from latest close to the
# next open never rejects the fill, tight enough to refuse a wild jump.
MAX_SLIPPAGE_BPS = 150

BPS = 10000


def _above(price, ref, bps):
    """True when price is more than bps above ref (integer math)."""
    return price * BPS > ref * (BPS + bps)


def _below(price, ref, bps):
    """True when price is more than bps below ref (integer math)."""
    return price * BPS < ref * (BPS - bps)


def main():
    closes = []          # close price (int) of every bar seen, in order
    entry_close = None   # close at which the current position was entered
    peak_close = None    # highest close seen while holding
    cooldown_until = -1  # seq before which no new buy is allowed
    order_no = 0
    cash = 0
    holding_qty = 0

    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        kind = msg.get("type")
        if kind == "hello":
            cash = int(msg["capital"]["quote_units"])
            continue
        if kind == "done":
            break
        if kind != "batch":
            raise ValueError("unknown message type: %r" % (kind,))
        seq = msg["seq"]
        account = msg.get("account") or {}
        cash = int(account.get("cash_quote_units", cash))
        positions = account.get("positions") or []
        holding_qty = 0
        for pos in positions:
            if pos.get("symbol") == SYMBOL:
                holding_qty = int(pos["qty"])
        for bar in msg.get("bars") or []:
            if bar.get("symbol") == SYMBOL:
                closes.append(int(bar["c"]))

        orders = []
        if closes:
            close = closes[-1]
            if holding_qty > 0:
                if entry_close is None:
                    # Position appeared this batch; anchor on the first
                    # close seen while holding (the fill bar's close,
                    # one minute after the fill at its open).
                    entry_close = close
                    peak_close = close
                if close > peak_close:
                    peak_close = close
                exit_now = (
                    _above(close, entry_close, TAKE_PROFIT_BPS)
                    or _below(close, entry_close, HARD_STOP_BPS)
                    or _below(close, peak_close, TRAIL_BPS)
                )
                if exit_now:
                    order_no += 1
                    orders.append({
                        "side": "sell",
                        "client_id": "o%d" % order_no,
                        "symbol": SYMBOL,
                        "qty": str(holding_qty),
                        "max_slippage_bps": MAX_SLIPPAGE_BPS,
                    })
                    cooldown_until = seq + COOLDOWN_BARS
                    entry_close = None
                    peak_close = None
            else:
                entry_close = None
                peak_close = None
                if (
                    seq >= cooldown_until
                    and len(closes) > LONG_WINDOW
                    and seq < WINDOW_BARS - NO_BUY_TAIL_BARS
                    and cash >= 1000000
                ):
                    r60_ok = _above(close, closes[-1 - SHORT_WINDOW], ENTRY_BPS)
                    r120_ok = _above(close, closes[-1 - LONG_WINDOW], ENTRY_BPS)
                    if r60_ok and r120_ok:
                        order_no += 1
                        orders.append({
                            "side": "buy",
                            "client_id": "o%d" % order_no,
                            "symbol": SYMBOL,
                            "notional_quote_units": str(cash),
                            "max_slippage_bps": MAX_SLIPPAGE_BPS,
                        })
        out.write(json.dumps(
            {"type": "reply", "seq": seq, "orders": orders},
            separators=(",", ":"), ensure_ascii=False) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
