# Undervisited Radar: Rank the Next Roblox Breakout

[![make.fun](https://make.fun/badge/mend-roblox-breakout-radar-4-des-2026.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/mend-roblox-breakout-radar-4-des-2026/Herman-234/mend-roblox-breakout-radar-4-des-2026/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/mend-roblox-breakout-radar-4-des-2026/Herman-234/mend-roblox-breakout-radar-4-des-2026/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Entry for [Undervisited Radar: Rank the Next Roblox Breakout](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) ($500, 15 paid places).

## What it does

`main.py` (pure Python stdlib, deterministic) reads one snapshot of Roblox
games and writes a ranked shortlist of the games under 25,000 total visits
most likely to pass 100,000 visits within the next 30 days.

I/O follows the kit contract (RULES.txt overrides the brief): for each test
the program reads the snapshot from `/input/<id>.in` and writes its answer
to `/output/<id>.out` (also accepts `main.py <input> <output>` args, and
stdin/stdout as a fallback for local testing). Answer format:
`{"ranked": ["g123", ...]}`, at most 10 ids.

## Strategy

1. **Momentum, not size:** growth is the second-half vs first-half mean of
   the 14 daily visits, turned into a per-day factor (capped 0.85–1.30) and
   extrapolated over 30 days. A flat game at 150 visits/day never reaches
   100k; a game doubling every few days does.
2. **Spike penalty:** each daily series is clipped at 3x its median before
   any math, so a single viral day that fades cannot carry a pick.
3. **Staying power:** favorites/visits ratio and average session length
   scale the projection (0.75–1.25x and 0.85–1.15x) — games people keep
   and play longer sustain growth.
4. **Age normalization:** averages use non-zero days only (young games have
   leading zeros), plus a small boost for launches under 7 days old with
   real traction (>300 recent daily visits).
5. **Quiet-week guard:** only games projected to reach 100,000 total visits
   are picked at all. If none qualifies, the answer is an empty list —
   on a week where nothing breaks out, any pick scores 0 and empty scores 1.
6. **Platform guard + adaptive list:** the median daily-growth factor over
   the whole snapshot tells the week type (calibrated on the 12 practice
   snapshots: no-breakout weeks sit below 0.985, quiet weeks ~0.99, normal
   ~1.00, viral ~1.03). Below 0.985 the answer is empty. Otherwise the
   list length follows the week: 10 picks on viral weeks, 8 on normal
   weeks, 4 on quiet weeks — short lists avoid diluting the score when
   only a few games can break out.

## Run locally

```sh
python3 main.py examples/input/p01.in out.json
```

## v2 (4 Des 2026)
Damped compounding: slow/normal weeks use decay 0.95 + growth cap 1.15 (steady growth fades); viral weeks keep undamped compounding (cap 1.30, decay 1.0). Young games (<5 nonzero days) borrow the platform median growth. Slow-week list length 2. Kit checker: 12/13 PASS (only p04 at 0.34, below its 0.4 bar).
