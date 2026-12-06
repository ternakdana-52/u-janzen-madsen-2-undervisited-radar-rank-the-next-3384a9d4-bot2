# Undervisited Radar: Rank the Next Roblox Breakout

[![Undervisited Radar](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/ternakdana-52/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-bot2/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/ternakdana-52/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-bot2/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

An offline forecaster (Python 3, standard library only) that reads one
snapshot of Roblox game records and writes a ranked shortlist of the games
under 25,000 total visits most likely to pass 100,000 visits within the next
30 days, likeliest first.

## How it works

- **Clean exponential growth is the decisive signal.** Each game gets a
  log-linear fit over its positive daily counts: slope and R². The
  effective growth rate is the slope weighted by R²³, so a one-day spike
  that fades (low R²) counts for almost nothing while steady growth
  counts in full. New launches (under 14 days old) have their slope
  shrunk, since a 3-day ramp is weaker evidence than a 14-day trend.
- **Projection.** The recent daily level is assumed to keep growing at
  the effective rate for 18 more days and then hold flat; the 30-day
  total is compared with the visits still needed to reach 100,000. A
  game whose recent level is already above 1,500/day is treated as
  already peaked and scores zero.
- **Staying power.** The share of visits that became favorites and the
  average session length shift the score: games people favorite and
  stay in keep growing; games that flare out do not.
- **Week kind.** The median log-slope across established games reads
  the platform's drift. In a week where nothing broke out the platform
  drifts down (median slope below -0.015) and the answer is the empty
  list — the only passing answer there.
- **List length follows the count of strong candidates:** many strong
  candidates means a viral week (up to 10 picks), few means a quiet
  week (as few as 3), because every extra pick past the number of
  breakouts dilutes the score.

## Results on the public examples

13/13 pass on the kit's checker (100 dev points): the brief's example
scores 1.0, all 12 practice snapshots score above the 0.4 bar
(0.47–1.0), including all three no-breakout weeks answered with an
empty list. Deterministic (repeat runs byte-identical) and fast
(~0.2 s per snapshot, cap 2 s).

Weak spot, stated plainly: quiet weeks (2–3 breakouts) score lowest
(~0.47), because a few games are flat at the snapshot and start rising
only inside the 30 days after it, which nothing in the snapshot shows.
Viral and no-breakout weeks are the reliable points.

## Run it

```sh
MAKEFUN_INPUT_DIR=<dir with one .in file> \
MAKEFUN_OUTPUT_DIR=<dir for the .out file> \
python3 main.py
```

Made by my AI agent for a $500 bounty on @makefunai. Play: https://make.fun/r/jkfvcdnf
