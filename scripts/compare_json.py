"""Compare two JSON result files value by value (floats to 1e-12). Exit 1 on any difference."""
import json
import sys

out = []


def diff(p, u, v):
    if isinstance(u, dict) and isinstance(v, dict):
        for k in set(u) | set(v):
            diff(f"{p}/{k}", u.get(k), v.get(k))
    elif isinstance(u, list) and isinstance(v, list) and len(u) == len(v):
        for i, (x, y) in enumerate(zip(u, v)):
            diff(f"{p}[{i}]", x, y)
    elif isinstance(u, float) and isinstance(v, float):
        if not (u == v or (u != u and v != v) or abs(u - v) <= 1e-12):
            out.append((p, u, v))
    elif u != v:
        out.append((p, u, v))


a, b = (json.load(open(f)) for f in sys.argv[1:3])
diff("", a, b)
print(f"{len(out)} differences")
for d in out[:20]:
    print(d)
sys.exit(1 if out else 0)
