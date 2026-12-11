# =====================================================================
# tool/bsp_ent_model_audit.py —— 审计 BSP 实体里“该有模型却没有模型名”的隐患
# =====================================================================
# 为什么需要：L4D2 引擎在 engine\modelloader.cpp:3472 对空模型名直接 Sys_Error
#   （"CModelLoader::FindModel: NULL name"），表现是一进图就弹 Engine Error、
#   NAV 生成根本不会开始。这类问题靠看 VMF 不可靠（编译会丢空键），必须直接读
#   BSP 实体块。
#
# 用法：
#   py -3 tool/bsp_ent_model_audit.py <bsp路径> [<bsp路径> ...]
# 输出：每个 BSP 的实体总数、缺模型实体清单、以及所有“非 _spawn 的 weapon_*”实体。
# =====================================================================
import sys
from srctools.bsp import BSP

# 这些 classname 在引擎里都会走 SetModel，模型名缺失就可能触发 Sys_Error
NEED_MODEL = {
    'prop_static', 'prop_dynamic', 'prop_dynamic_override', 'prop_physics',
    'prop_physics_override', 'prop_ragdoll', 'prop_door_rotating',
    'physics_prop', 'weapon_gascan', 'func_physbox', 'prop_vehicle',
}


def audit(path: str) -> None:
    bsp = BSP(path)
    ents = list(bsp.ents.entities)
    bad = []
    for ent in ents:
        cls = ent['classname']
        if cls in NEED_MODEL and not ent['model', ''].strip():
            bad.append((cls, ent['targetname', ''], ent['origin', '']))

    print(f'== {path}')
    print(f'   entities_total={len(ents)}  missing_model={len(bad)}')
    for cls, name, origin in bad[:20]:
        print(f'   BAD {cls} targetname={name!r} origin={origin!r}')

    # 非 _spawn 的 weapon_* 实体：L4D2 里它们靠武器脚本取世界模型，
    # 被 point_template/env_entity_maker 复制时最容易暴露空模型问题
    weapons = [
        (e['classname'], e['targetname', ''], e['model', ''])
        for e in ents
        if e['classname'].startswith('weapon_') and not e['classname'].endswith('_spawn')
    ]
    print(f'   weapon_like={len(weapons)}')
    for cls, name, model in weapons[:20]:
        print(f'   WPN {cls} targetname={name!r} model={model!r}')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('用法：py -3 tool/bsp_ent_model_audit.py <bsp路径> [...]')
        raise SystemExit(2)
    for arg in sys.argv[1:]:
        audit(arg)
