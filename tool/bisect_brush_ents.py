import sys
from srctools.keyvalues import Keyvalues
from srctools.vmf import VMF

path = "maps/chengdu_p2.vmf"
mode = sys.argv[1] if len(sys.argv) > 1 else "all"
v = VMF.parse(Keyvalues.parse(open(path, encoding="utf8").read()))
by_id = {b.id: b for b in v.brushes}
removed_ents = 0
removed_solids = 0
classes = {
    "all": None,
    "areaportal": {"func_areaportal"},
    "ladder": {"func_ladder", "func_simpleladder"},
    "breakable": {"func_breakable"},
    "door": {"func_door", "func_door_rotating", "prop_door_rotating"},
    "trigger": {"trigger_multiple", "trigger_once", "trigger_hurt", "trigger_finale"},
    "ladderwater": {"func_water", "func_areaportal", "func_ladder", "func_simpleladder"},
}
target = classes.get(mode)
for ent in list(v.entities):
    cls = ent["classname"]
    if target is not None and cls not in target:
        continue
    model = ent.get("model", "")
    if model.startswith("*"):
        try:
            bid = int(model[1:])
        except ValueError:
            continue
        if bid in by_id:
            v.remove_brush(by_id.pop(bid))
            removed_solids += 1
    try:
        v.remove_ent(ent)
        removed_ents += 1
    except Exception:
        pass
with open("maps/_bisect.vmf", "w", encoding="utf8") as f:
    v.export(f)
print("mode", mode, "ents", removed_ents, "solids", removed_solids)
