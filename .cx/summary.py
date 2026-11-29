#!/usr/bin/env python3
"""summary.py rows.jsonl: medians of per-run p50 per arm, paired per-round deltas and wins, per kind x condition."""
import json, statistics, sys
from collections import defaultdict

rows = [json.loads(l) for l in open(sys.argv[1])]
KEEP = {"notes": ["full-redraw", "page-scroll", "light-source", "switch-to-first-paint", "switch-draw"],
        "editor": ["hover", "follow", "tick", "tick-zoomed-out", "clean", "caption-download", "tick-fields"]}
by = defaultdict(dict)
act = defaultdict(list)
for r in rows:
    act[(r["kind"], r["arm"], r["cond"])].append(r["activations"])
    for lab, m in r["metrics"].items():
        by[(r["kind"], r["cond"], lab, r["arm"])][r["round"]] = m["p50"]
out = ["## Accessibility activated lines per run (min..max)", "",
       "| kind | arm | cond | runs | activations |", "|---|---|---|---:|---|"]
for k in sorted(act):
    v = act[k]
    out.append(f"| {k[0]} | {k[1]} | {k[2]} | {len(v)} | {min(v)}..{max(v)} |")


def pair(a, b):
    rs = sorted(set(a) & set(b))
    d = [b[x] / a[x] - 1 for x in rs if a[x] > 0]
    if not d:
        return "n/a"
    return f"{statistics.median(d) * 100:+.1f}% ({sum(1 for x in d if x > 0)}/{len(d)} slower)"


for kind in ("notes", "editor"):
    out += ["", f"## {kind}: median of per-run p50 (us); paired per-round change", "",
            "| cond | metric | before pre4506 | after 98fb6a55bc | fix | after vs before | fix vs before | fix vs after |",
            "|---|---|---:|---:|---:|---|---|---|"]
    for cond in ("noax", "ax"):
        for lab in KEEP[kind]:
            s = {a: by.get((kind, cond, lab, a), {}) for a in ("pre4506", "head", "fix")}
            if not all(s.values()):
                continue
            med = {a: statistics.median(s[a].values()) for a in s}
            out.append(f"| {cond} | {lab} | {med['pre4506']:.1f} | {med['head']:.1f} | {med['fix']:.1f} | "
                       f"{pair(s['pre4506'], s['head'])} | {pair(s['pre4506'], s['fix'])} | {pair(s['head'], s['fix'])} |")
print("\n".join(out))
