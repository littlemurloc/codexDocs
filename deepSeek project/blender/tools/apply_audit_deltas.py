"""把审计得到的残差反写回 massing.py 的 PRIMS 矩形（一次校正）。"""
import io, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASSING = os.path.join(ROOT, "scenes", "shrine", "massing.py")
DELTAS = os.path.join(ROOT, "renders", "audit", "deltas.json")

with io.open(MASSING, encoding="utf-8") as f:
    src = f.read()
with io.open(DELTAS, encoding="utf-8") as f:
    deltas = json.load(f)

DAMP = float(os.environ.get("AUTOTUNE_DAMP", "0.6"))
ONLY_OVER = float(os.environ.get("AUTOTUNE_ONLY_OVER", "0.0"))
deltas = {k: [v * DAMP for v in vs] for k, vs in deltas.items()}

changed = 0
for prim, d in deltas.items():
    pattern = re.compile(r'\("%s",\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),' % re.escape(prim))
    m = pattern.search(src)
    if not m:
        continue
    u0, v0, u1, v1 = (float(m.group(i)) for i in range(1, 5))
    nu0, nv0, nu1, nv1 = (round(u0 + d[0], 4), round(v0 + d[1], 4), round(u1 + d[2], 4), round(v1 + d[3], 4))
    nu0, nu1 = max(0.0, min(1.0, nu0)), max(0.0, min(1.0, nu1))
    nv0, nv1 = max(0.0, min(1.0, nv0)), max(0.0, min(1.0, nv1))
    if nu1 - nu0 < 0.004 or nv1 - nv0 < 0.004:
        continue
    repl = '("%s", %.4f, %.4f, %.4f, %.4f,' % (prim, nu0, nv0, nu1, nv1)
    src = src[:m.start()] + repl + src[m.end():]
    changed += 1

with io.open(MASSING, "w", encoding="utf-8") as f:
    f.write(src)
print("AUTOTUNE_APPLIED %d" % changed)
