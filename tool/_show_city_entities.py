from pathlib import Path
from srctools import VMF, Keyvalues

p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\skyscraper_c1.vmf")
v = VMF.parse(Keyvalues.parse(p.read_text()))
for e in v.entities:
    if e["classname"] in {"light_environment", "env_fog_controller", "env_sun", "env_tonemap_controller", "shadow_control", "logic_auto"}:
        print("---", e["classname"], "id", e["id"])
        for k, val in e.items():
            if k not in {"editor", "id", "classname"}:
                print(f"  {k}={val}")
