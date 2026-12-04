#!/usr/bin/env python3
"""Undervisited Radar: rank Roblox games likely to pass 100k visits in 30 days.
Strategy: extrapolate daily-visit growth (second-half vs first-half mean),
clip one-day spikes, weight by favorites rate + session length, normalize
for age; pick only games projected past 100k, else answer []."""
import json, os, sys

MAXV, TARGET, PICKS = 25000, 100000, 10

def rate(g):
    d = [int(x) for x in g.get("daily_visits", [])]
    nz = [x for x in d if x > 0]
    if len(nz) < 3:
        return None, 0.0
    med = sorted(nz)[len(nz) // 2]
    cap = 3 * med if med > 0 else 0
    c = [min(x, cap) if cap else x for x in nz]
    h = len(c) // 2
    first = sum(c[:h]) / max(h, 1)
    second = sum(c[h:]) / max(len(c) - h, 1)
    if first <= 0:
        return None, 0.0
    growth = second / first
    r = min(max(growth ** (1.0 / max(len(c) - h, 1)), 0.85), 1.30)
    return r, sum(c[-3:]) / 3.0

def project(g):
    r, recent = rate(g)
    if r is None or recent <= 0:
        return 0.0
    fav = g.get("favorites", 0) / max(g.get("visits", 1), 1)
    quality = 0.75 + 0.5 * min(fav / 0.15, 1.0)
    sess = 0.85 + 0.03 * min(float(g.get("avg_session_min", 0) or 0), 10)
    age = int(g.get("days_since_release", 14) or 14)
    boost = 1.1 if age < 7 and recent > 300 else 1.0
    total = 0.0
    day = recent
    for _ in range(30):
        day *= r
        total += day
        if total > 400000:
            break
    return g.get("visits", 0) + total * quality * sess * boost

def rank(snapshot):
    games = snapshot.get("games", [])
    rs = sorted(r for r, _ in (rate(g) for g in games) if r is not None)
    med = rs[len(rs) // 2] if rs else 1.0
    if med < 0.985:
        return []
    k = PICKS if med >= 1.02 else (8 if med >= 1.00 else 4)
    scored = []
    for g in games:
        try:
            visits = int(g.get("visits", 0))
        except Exception:
            continue
        if visits >= MAXV:
            continue
        p = project(g)
        if p >= TARGET:
            scored.append((-p, str(g.get("id"))))
    scored.sort()
    return [gid for _, gid in scored[:k]]


def run(inp, outp):
    with open(inp, "r", encoding="utf-8") as f:
        snap = json.load(f)
    text = json.dumps({"ranked": rank(snap)}, separators=(",", ":")) + "\n"
    with open(outp, "w", encoding="utf-8") as f:
        f.write(text)

def out_dir():
    for cand in (os.environ.get("MAKEFUN_OUTPUT_DIR"), "/output", "./output"):
        if not cand:
            continue
        try:
            os.makedirs(cand, exist_ok=True)
            probe = os.path.join(cand, ".probe")
            with open(probe, "w") as f:
                f.write("x")
            os.remove(probe)
            return cand
        except Exception:
            continue
    return "./output"

def main():
    if len(sys.argv) >= 3:
        run(sys.argv[1], sys.argv[2])
        return
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    if os.path.isdir(in_dir):
        ins = sorted(fn for fn in os.listdir(in_dir) if fn.endswith(".in"))
        if ins:
            od = out_dir()
            for fn in ins:
                run(os.path.join(in_dir, fn), os.path.join(od, fn[:-3] + ".out"))
            return
    data = sys.stdin.read()
    snap = json.loads(data) if data.strip() else {"games": []}
    sys.stdout.write(json.dumps({"ranked": rank(snap)}, separators=(",", ":")) + "\n")

if __name__ == "__main__":
    main()
