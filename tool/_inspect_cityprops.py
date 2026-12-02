# 只读解析：列出 wheat_c1 里误入农场的城市/墓园道具，以及它们离两个检查点的距离。
import math
from srctools.vmf import VMF
from srctools import Vec

vmf = VMF.parse(r"..\maps\campaign\wheat_c1.vmf")
p1 = (-1420, -3167)
p2 = (3146, 1442)
KEYS = (
    "mansion_roof_wall", "crypts_roof", "handrail04", "balcony_post", "side_table",
    "bed_motel", "warehouse_shelf", "phone_booth", "sleeping_bag", "bridge_onramp",
    "boat002", "buoy001", "brick_edge", "airportdeparturerampcontrol",
    "plank_barricade", "traffic_barrel", "anvil_case", "door_rotate", "door_sliding",
    "door_urban", "metalladder", "garbage_can",
)
print(f"{'model':58s} {'origin':24s} {'d1':>5s} {'d2':>5s}")
for ent in vmf.entities:
    mdl = ent["model"] if "model" in ent else ""
    if not any(k in mdl for k in KEYS):
        continue
    try:
        org = Vec.from_str(ent["origin"])
    except Exception:
        continue
    d1 = math.hypot(org.x - p1[0], org.y - p1[1])
    d2 = math.hypot(org.x - p2[0], org.y - p2[1])
    print(f"{mdl:58s} {str(org):24s} {d1:5.0f} {d2:5.0f}")
