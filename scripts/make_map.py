"""Turn the Natural Earth land outline (world-atlas TopoJSON) into small rings for the globe. Usage: python3 -I scripts/make_map.py"""
import json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
T = json.loads((root / "app/vendor/map/land-110m.json").read_text())
sx, sy = T["transform"]["scale"]; tx, ty = T["transform"]["translate"]
arcs = []
for a in T["arcs"]:
    x = y = 0; pts = []
    for dx, dy in a: x += dx; y += dy; pts.append((x * sx + tx, y * sy + ty))
    arcs.append(pts)
def ring(ids):
    out = []
    for i in ids:
        a = arcs[i] if i >= 0 else arcs[~i][::-1]
        out += a if not out else a[1:]
    return out
rings = []
for g in T["objects"]["land"]["geometries"]:
    for poly in (g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]):
        r = ring(poly[0]); xs = [p[0] for p in r]; ys = [p[1] for p in r]
        if (max(xs) - min(xs)) * (max(ys) - min(ys)) < 1.2: continue      # drop specks
        flat = []
        for p in r:
            q = [round(p[0], 1), round(p[1], 1)]
            if not flat or flat[-1] != q: flat.append(q)
        rings.append([c for q in flat for c in q])
(root / "app/src/land.json").write_text(json.dumps(rings, separators=(",", ":")))
print(len(rings), "rings", sum(len(r) for r in rings) // 2, "points", (root / "app/src/land.json").stat().st_size, "bytes")
