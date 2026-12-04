#!/usr/bin/env python3
"""Undervisited Radar v2: rank Roblox games likely to pass 100k visits in 30 days.
v2 (from the 12 practice snapshots): growth is the half-split of clipped
daily counts, but its 30-day compounding is DAMPED in slow/normal weeks
(decay 0.95, cap 1.15) because steady growth fades, while viral weeks keep
undamped compounding (cap 1.30, decay 1.0) since platform-wide growth
persists there. Young games (<5 nonzero days) borrow the platform median
growth instead of their own noisy estimate. The platform guard (median
log-slope < 0.985 -> empty) still catches no-breakout weeks."""
import json, math, os, sys

MAXV, TARGET = 25000, 100000

def features(g):
    d = [int(x) for x in g.get("daily_visits", [])]
    nz = [x for x in d if x > 0]
    if not nz:
        return None
    med = sorted(nz)[len(nz) // 2]
    cap = 3 * med if med > 0 else 0
    c = [min(x, cap) if cap else x for x in d]
    xs, ys = [], []
    for i, v in enumerate(c):
        if v > 0:
            xs.append(i)
            ys.append(math.log(v))
    slope = None
    if len(xs) >= 3:
        n = len(xs)
        mx = sum(xs) / n
        my = sum(ys) / n
        den = sum((x - mx) ** 2 for x in xs)
        if den:
            slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den
    hs = None
    if len(nz) >= 3:
        hcap = 3 * sorted(nz)[len(nz) // 2]
        cc = [min(x, hcap) if hcap else x for x in nz]
        h = len(cc) // 2
        first = sum(cc[:h]) / max(h, 1)
        second = sum(cc[h:]) / max(len(cc) - h, 1)
        if first > 0:
            hs = (second / first) ** (1.0 / max(len(cc) - h, 1))
    rec = sum(c[-3:]) / 3.0 if c else 0.0
    return {"slope": slope, "hs": hs, "rec": rec, "n": len(nz),
            "fav": g["favorites"] / max(g["visits"], 1),
            "sess": float(g.get("avg_session_min", 0) or 0),
            "visits": int(g["visits"])}

def project(f, r, rcap, decay):
    r = min(max(r, 0.85), rcap)
    day = f["rec"]
    tot = 0.0
    for t in range(1, 31):
        day *= 1 + (r - 1) * (decay ** t)
        tot += day
        if tot > 400000:
            break
    q = (0.75 + 0.5 * min(f["fav"] / 0.15, 1.0)) * (0.85 + 0.03 * min(f["sess"], 10))
    return f["visits"] + tot * q

def rank(snapshot):
    fs = []
    for g in snapshot.get("games", []):
        if int(g.get("visits", 0)) >= MAXV:
            continue
        f = features(g)
        if f is None or f["rec"] <= 0:
            continue
        fs.append((str(g.get("id")), f))
    slopes = sorted(f["slope"] for _, f in fs if f["slope"] is not None)
    med_exp = math.exp(slopes[len(slopes) // 2]) if slopes else 1.0
    if len(slopes) >= 20 and med_exp < 0.985:
        return []
    viral = med_exp >= 1.02
    k = 10 if viral else (8 if med_exp >= 1.00 else 2)
    rcap = 1.30 if viral else 1.15
    decay = 1.0 if viral else 0.95
    scored = []
    for gid, f in fs:
        r = f["hs"]
        if r is None or f["n"] < 5:
            r = med_exp
        p = project(f, r, rcap, decay)
        if p >= TARGET:
            scored.append((-p, gid))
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
