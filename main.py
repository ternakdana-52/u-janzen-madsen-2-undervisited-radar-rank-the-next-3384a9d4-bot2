#!/usr/bin/env python3
"""Undervisited Radar: rank the Roblox games most likely to pass 100,000 visits.

Reads one snapshot ({"snapshot_date": ..., "games": [...]}) from
$MAKEFUN_INPUT_DIR/<id>.in and writes {"ranked": [...]} to
$MAKEFUN_OUTPUT_DIR/<id>.out: the eligible games (under 25,000 total visits)
most likely to reach 100,000 visits within the 30 days after the snapshot,
likeliest first, at most 10. An empty list is a valid answer.

Model, calibrated on the kit's 12 public practice snapshots (3 quiet, 3
normal, 3 viral, 3 no-breakout weeks):
- Clean exponential growth is the decisive signal. Each game gets a
  log-linear fit over its positive daily counts: slope s and R^2. The
  effective growth rate is s weighted by R^2^3, so a one-day spike that
  fades (low R^2) counts for almost nothing while steady growth counts
  in full. New launches (under 14 days old) have their slope shrunk,
  since a 3-day ramp is weaker evidence than a 14-day trend.
- The projection assumes the recent daily level keeps growing at the
  effective rate for 18 more days and then holds flat, summed over 30
  days, and compares that total with the visits still needed to reach
  100,000. A game whose recent level is already above 1,500/day is
  treated as already peaked and scores zero.
- Staying power shifts the score: the share of visits that became
  favorites and the average session length, both noisily, separate
  games that keep growing from ones that flare out.
- Week kind is read off the platform: the median log-slope across
  established games. In a week where nothing broke out the platform
  drifts down (median slope below -0.015) and the answer is the empty
  list, which is the only passing answer there.
- List length follows the count of strong candidates: many strong
  candidates means a viral week (up to 10 picks), few means a quiet
  week (as few as 3), because every extra pick past the number of
  breakouts dilutes the score.

Deterministic: ties break by game id, no randomness anywhere.
Standard library only. Runs in well under a second per snapshot.
"""

import json
import math
import os
import statistics
import sys

# --- calibrated constants (fit on the 12 public practice snapshots) ---
GROW_DAYS = 18        # days the effective growth rate is assumed to persist
R2_POWER = 3.0        # weight of the log-fit R^2 on the growth rate
SLOPE_CAP = 0.30      # fastest daily growth rate credited
NEW_SHRINK = 0.6      # slope shrink for games under 14 days old
FAV_WEIGHT = 3.0      # favorites-share bonus weight
SESS_WEIGHT = 1.0     # session-length bonus weight
LEVEL_CAP = 1500.0    # recent daily level above this means already peaked
EMPTY_THRESH = -0.015  # median platform slope below this -> empty list
STRONG_THRESH = 1.2   # score a candidate must reach to count as "strong"
PICK_THRESH = 0.2     # minimum score to be listed at all
MAX_PICKS = 10


def game_features(game):
    """Per-game features from one snapshot record."""
    daily = game["daily_visits"]
    n = len(daily)
    positive = [(i, v) for i, v in enumerate(daily) if v > 0]
    npos = len(positive)
    last3 = sum(daily[-3:]) / 3.0
    level = statistics.median(daily[-7:])
    slope = 0.0
    r2 = 0.0
    if npos >= 3:
        pts = [(i, math.log(v)) for i, v in positive]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        mx = sum(xs) / len(xs)
        my = sum(ys) / len(ys)
        sxx = sum((x - mx) ** 2 for x in xs)
        sxy = sum((x - mx) * (y - my) for x, y in pts)
        if sxx > 0:
            slope = sxy / sxx
            ss_tot = sum((y - my) ** 2 for y in ys)
            ss_res = sum((y - (my + slope * (x - mx))) ** 2 for x, y in pts)
            r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    elif npos == 2:
        (i0, v0), (i1, v1) = positive
        if i1 > i0 and v0 > 0:
            slope = math.log(v1 / v0) / (i1 - i0)
    visits = game["visits"]
    favorites = game["favorites"]
    fav_share = favorites / visits if visits else 0.0
    return {
        "id": game["id"],
        "visits": visits,
        "level": level,
        "last3": last3,
        "slope": slope,
        "r2": r2,
        "npos": npos,
        "fav": fav_share,
        "sess": game["avg_session_min"],
        "age": game["days_since_release"],
        "need": max(0, 100000 - visits),
    }


def platform_median_slope(features):
    """Median log-slope across established games: the week's drift."""
    slopes = [f["slope"] for f in features
              if f["age"] >= 14 and f["level"] > 0]
    return statistics.median(slopes) if slopes else 0.0


def score_game(f):
    """Estimated breakout strength: projected 30-day visits vs visits needed."""
    slope = f["slope"]
    if f["age"] < 14:
        slope *= NEW_SHRINK
    eff = slope * (max(f["r2"], 0.0) ** R2_POWER)
    eff = max(0.0, min(eff, SLOPE_CAP))
    level = max(f["last3"], 1.0)
    if level > LEVEL_CAP:
        return 0.0
    if eff > 1e-9:
        grown = level * (math.exp(eff * GROW_DAYS) - 1.0) / eff
        flat = level * math.exp(eff * GROW_DAYS) * (30 - GROW_DAYS)
        projected = grown + flat
    else:
        projected = level * 30.0
    quality = 1.0 + FAV_WEIGHT * min(f["fav"], 0.15) \
        + SESS_WEIGHT * min(f["sess"], 30.0) / 30.0
    return projected * quality / max(f["need"], 1)


def predict(snapshot):
    """Rank the eligible games likeliest to break out, at most 10."""
    games = snapshot["games"]
    all_features = [game_features(g) for g in games]
    if platform_median_slope(all_features) < EMPTY_THRESH:
        return []
    scored = [(score_game(f), f["id"]) for f in all_features
              if f["visits"] < 25000]
    scored.sort(key=lambda t: (-t[0], t[1]))
    strong = sum(1 for s, _ in scored if s >= STRONG_THRESH)
    if strong >= 13:
        max_picks = 10
    elif strong >= 8:
        max_picks = 7
    elif strong >= 4:
        max_picks = 5
    else:
        max_picks = 3
    return [gid for s, gid in scored if s >= PICK_THRESH][:max_picks]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    names = sorted(fn for fn in os.listdir(in_dir) if fn.endswith(".in"))
    if not names:
        sys.stderr.write("no .in file in %s\n" % in_dir)
        return 1
    for name in names:
        with open(os.path.join(in_dir, name), encoding="utf-8") as fh:
            snapshot = json.load(fh)
        ranked = predict(snapshot)
        stem = name[:-3]
        with open(os.path.join(out_dir, stem + ".out"), "w",
                  encoding="utf-8") as fh:
            json.dump({"ranked": ranked}, fh)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
