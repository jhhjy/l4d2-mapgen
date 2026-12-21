# -*- coding: utf-8 -*-
# =============================================================================
# tool/r603_navharness_inject.py —— 直接向已编译 BSP 注入 nav_generate 夹具实体
# 用途：R603 metro 三图 NAV 生成。正式 BSP 已含完整几何/光照/VIS，仅需补：
#   logic_auto(OnMapSpawn 0.5s) -> point_servercommand "sv_pausable 0;sv_cheats 1;nav_generate"
# 与 r511_make_navharness.ps1 的 VMF 注入语义一致，但跳过 vbsp/vvis/vrad 重编译；
# 生成的夹具 BSP 只用于引擎生成 NAV（不替换正式 BSP）。
# 用法：python tool/r603_navharness_inject.py <base.bsp> <out_harness.bsp>
# =============================================================================
import sys
from srctools.bsp import BSP
from srctools import vmf

def main():
    src, dst = sys.argv[1], sys.argv[2]
    b = BSP(src)
    f = b.ents
    # 先清掉可能残留的同名夹具实体，避免重复注入
    for ent in list(f.iter_ents()):
        tn = ent.get('targetname', '')
        if tn == 'dsh_navcmd':
            f.remove_ent(ent)
    cmd = f.create_ent('point_servercommand', targetname='dsh_navcmd', origin='0 0 0')
    auto = f.create_ent('logic_auto', spawnflags='1')
    # OnMapSpawn 延迟 0.5s 下发，顺序：解锁失焦暂停 → 开作弊 → 生成 NAV（与 r511 夹具一致）
    auto.add_out(vmf.Output('OnMapSpawn', 'dsh_navcmd', 'Command',
                            'sv_pausable 0;sv_cheats 1;nav_generate', 0.5, times=-1))
    b.save(dst)
    # 回读校验实体数，确认注入落盘
    b2 = BSP(dst)
    names = [e.get('targetname', '') for e in b2.ents.iter_ents()]
    print('INJECT_OK', dst, 'dsh_navcmd=', names.count('dsh_navcmd'), 'logic_auto=',
          sum(1 for e in b2.ents.iter_ents() if e.get('classname') == 'logic_auto'))

if __name__ == '__main__':
    main()