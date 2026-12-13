# =====================================================================
# tool/r516_entsplit.py —— 按组删实体，产出用于二分定案的 BSP 副本
# =====================================================================
# 背景：all15_maze_c2 一进图就 Sys_Error（CModelLoader::FindModel: NULL name），
#   说明有实体在装载阶段拿空模型名调 SetModel。c1/c3 有同样的空模型 gascan 却不崩，
#   所以必须做「删一组 → 跑一次 → 看还崩不崩」的二分。
#
# 用法：
#   py -3 tool/r516_entsplit.py <源.bsp> <输出.bsp> --drop-class weapon_gascan
#   py -3 tool/r516_entsplit.py <源.bsp> <输出.bsp> --drop-prop-dynamic 0:63
#   py -3 tool/r516_entsplit.py <源.bsp> --hist        # 只打印 classname 直方图
# 说明：--drop-prop-dynamic a:b 表示按实体出现顺序删掉第 a..b-1 个 prop_dynamic。
# =====================================================================
import argparse
import sys
from collections import Counter

from srctools.bsp import BSP


def load_ents(path: str):
    """读 BSP 实体列表（srctools 的 ents.entities）。"""
    bsp = BSP(path)
    return bsp, list(bsp.ents.entities)


def main() -> int:
    """解析参数 → 删实体 → 另存副本。"""
    ap = argparse.ArgumentParser()
    ap.add_argument('bsp')
    ap.add_argument('out', nargs='?')
    ap.add_argument('--drop-class', action='append', default=[])
    ap.add_argument('--drop-prop-dynamic', default='')
    ap.add_argument('--drop-missing-model', action='store_true', help='删掉所有 NEED_MODEL 类里 model 为空的实体')
    ap.add_argument('--drop-armory', action='store_true', help='删军火库三件套：point_template + env_entity_maker + 全部非 _spawn 的 weapon_*')
    ap.add_argument('--only-class', action='append', default=[],
                    help='只保留 worldspawn 与这些 classname（反向实验：验证崩溃是否真的由实体导致）')
    ap.add_argument('--hist', action='store_true', help='只打印 classname 直方图')
    args = ap.parse_args()

    bsp, ents = load_ents(args.bsp)
    hist = Counter(e['classname'] for e in ents)
    print(f'entities_total={len(ents)} classes={len(hist)}')
    if args.hist:
        for cls, n in hist.most_common():
            print(f'  {n:4d}  {cls}')
        return 0

    if not args.out:
        print('缺少输出路径')
        return 2

    NEED_MODEL = {
        'prop_static', 'prop_dynamic', 'prop_dynamic_override', 'prop_physics',
        'prop_physics_override', 'prop_ragdoll', 'prop_door_rotating',
        'physics_prop', 'weapon_gascan', 'func_physbox', 'prop_vehicle',
    }
    drop_idx = set()
    # ① 按 classname 精确删
    for cls in args.drop_class:
        for i, e in enumerate(ents):
            if e['classname'] == cls:
                drop_idx.add(i)
    # ② 按 prop_dynamic 出现顺序的区间删（二分用）
    if args.drop_prop_dynamic:
        lo, hi = args.drop_prop_dynamic.split(':')
        lo, hi = int(lo), int(hi)
        dyn = [i for i, e in enumerate(ents) if e['classname'].startswith('prop_dynamic')]
        for i in dyn[lo:hi]:
            drop_idx.add(i)
    # ③ 删所有「该有模型却没有」的实体
    if args.drop_missing_model:
        for i, e in enumerate(ents):
            if e['classname'] in NEED_MODEL and not e['model', ''].strip():
                drop_idx.add(i)
    # ④ 删军火库三件套（模板 + 生成器 + 非 _spawn 的武器实体）
    if args.drop_armory:
        for i, e in enumerate(ents):
            cls = e['classname']
            if cls in ('point_template', 'env_entity_maker'):
                drop_idx.add(i)
            elif cls.startswith('weapon_') and not cls.endswith('_spawn'):
                drop_idx.add(i)

    kept = [e for i, e in enumerate(ents) if i not in drop_idx]
    # ⑤ 反向实验：只保留 worldspawn 与指定 classname
    if args.only_class:
        allow = set(args.only_class) | {'worldspawn'}
        kept = [e for e in kept if e['classname'] in allow]
    dropped_hist = Counter(ents[i]['classname'] for i in sorted(drop_idx))
    print(f'dropped={len(drop_idx)} kept={len(kept)}')
    for cls, n in dropped_hist.most_common():
        print(f'  -{n}  {cls}')

    bsp.ents.entities = kept
    bsp.save(args.out)
    print(f'SAVED {args.out}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
