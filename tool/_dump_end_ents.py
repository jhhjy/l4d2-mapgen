"""从官方 BSP 里挖出"安全屋门"和"战役结束"的实体写法，用来照抄。

用法：python _dump_end_ents.py <bsp 路径> [关键词...]
默认关注 trigger_finale / func_saferoom / info_saferoom_door / trigger_changelevel /
logic_auto / func_door 这些和收尾有关的实体。
"""
import sys
from pathlib import Path

from srctools.bsp import BSP

KEYS = ("Trigger_Finale", "Func_Saferoom", "Info_Saferoom_Door", "Trigger_ChangeLevel",
        "Logic_Auto", "Func_Door", "Prop_Door", "Point_Servercommand", "Info_Player_Start")


def main() -> None:
    bsp_path = Path(sys.argv[1])
    bsp = BSP(bsp_path)
    ents = bsp.ents.entities if hasattr(bsp.ents, "entities") else bsp.ents
    print(f"# {bsp_path.name}: 共 {len(ents)} 个实体")
    for ent in ents:
        cls = ent["classname"]
        if not any(k.lower() == cls.lower() for k in KEYS):
            continue
        print(f"\n[{cls}] id={ent['id']} targetname={ent.get('targetname', '-')}")
        for key, val in ent.items():
            if key in ("classname", "id", "origin", "angles", "spawnflags", "model"):
                continue
            print(f"   {key} = {val}")
        for out in ent.outputs:
            print(f"   OUT {out.output} -> {out.target} : {out.input} [{out.params}] delay={out.delay}")


if __name__ == "__main__":
    main()
