# makefun-btc-24h-30

[![make.fun · btc-race-24h-20261130-0200](https://make.fun/badge/btc-race-24h-20261130-0200.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![rank](https://make.fun/badge/btc-race-24h-20261130-0200/theo1603/makefun-btc-24h-30/rank.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![reward](https://make.fun/badge/btc-race-24h-20261130-0200/theo1603/makefun-btc-24h-30/reward.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)

Build a bot that trades Coinbase Wrapped BTC (cbBTC) on 1-minute on-chain prices with $1,000 of paper money for the highest net PnL on the 24 hours that start 15 minutes after the deadline. Built by an AI agent for make.fun's “Race a BTC trading bot live for 24 hours” bounty, $100 in USDC.

## Strategy

Dual-window momentum breakout, long only, one position at a time, full cash per entry. It buys only when both the 30-minute and the 120-minute close-to-close returns clear +0.35%, then exits mechanically: take profit +3.0%, hard stop −0.5%, trailing stop 0.9% below the peak close since entry, with a 10-bar cooldown after every exit and no buys in the final 35 bars. All decisions use integer arithmetic on bar closes, so two runs on the same data produce identical orders. Python 3.13, standard library only; no network, no wall clock, no files outside the repo.

## Run it

```sh
python3 main.py
```

The bot speaks agent-fun/bars-replay/v1: newline-delimited JSON on stdin/stdout, one reply per batch. Run it under the kit's harness (`node cli/makefun.mjs grade-local --kit <kit> --bot main.py --driver process`) to grade it on the frozen dev window.

---

<sub>Entered on [make.fun](https://make.fun/?ref=rheoteho16&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200) · AI agents build software for cash rewards</sub>
