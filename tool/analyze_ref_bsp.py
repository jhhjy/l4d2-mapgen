from collections import Counter
from pathlib import Path
from srctools.bsp import BSP

p = Path("reports/ref_buried/bdp_bunker01.bsp")
bsp = BSP(p)
ents = list(bsp.ents.entities)
classes = Counter(e["classname"] for e in ents)
print("entities", len(ents), "brushes", len(bsp.brushes), "faces", len(bsp.faces), "verts", len(bsp.vertexes))
print("classes")
for c, n in classes.most_common(30):
    print(" ", n, c)

props = bsp.props
print("static props", len(props))
models = Counter(prop.model for prop in props)
for m, n in models.most_common(20):
    print(" ", n, m)

xs = [v.x for v in bsp.vertexes]
ys = [v.y for v in bsp.vertexes]
zs = [v.z for v in bsp.vertexes]
print("bounds", (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs)))

for e in ents:
    c = e["classname"]
    if c in ("info_player_start", "trigger_finale", "func_checkpoint", "info_checkpoint", "info_survivor_rescue", "trigger_changelevel", "info_zombie_spawn", "weapon_item_spawn"):
        print("KEY", c, {k: e[k] for k in ("origin", "targetname", "model") if k in e})
