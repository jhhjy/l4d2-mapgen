# -*- coding: utf-8 -*-
# =============================================================================
# tool/r603_navharness_inject.py —— 直接向已编译 BSP 注入 nav_generate 夹具实体
# 用途：R603 metro 三图 NAV 生成。正式 BSP 已含完整几何/光照/VIS，仅需补：
#   logic_auto(OnMapSpawn 0.5s) -> point_servercommand "sv_pausable 0;sv_cheats 1;nav_generate"
# 与 r511_make_navharness.ps1 的 VMF 注入语义一致，但跳过 vbsp/vvis/vrad 重编译；
# 生成的夹具 BSP 只用于引擎生成 NAV（不替换正式 BSP）。
# 用法：python tool/r603_navharness_inject.py <base.bsp> <out_harness.bsp> [--command "下发命令串"]
#   默认命令保持历史行为（nav_generate）；R627 孤立 NAV 清理传入 exec orphan_clean_r627。
# =============================================================================
import sys
from srctools.bsp import BSP
from srctools import vmf


def main():
    # 兼容旧调用：前两个位置参数仍是输入/输出 BSP，第三个参数可选为自定义下发命令
    src, dst = sys.argv[1], sys.argv[2]
    cmd_text = 'sv_pausable 0;sv_cheats 1;nav_generate'
    if len(sys.argv) >= 5 and sys.argv[3] == '--command':
        cmd_text = sys.argv[4]
    # 可选延迟秒数：默认 0.5s 与历史夹具一致；R627 清理需要等 listen server host 生成后再选中区域
    delay_sec = 0.5
    if len(sys.argv) >= 7 and sys.argv[5] == '--delay':
        delay_sec = float(sys.argv[6])
    b = BSP(src)
    f = b.ents
    # 先清掉可能残留的同名夹具实体，避免重复注入
    for ent in list(f.iter_ents()):
        tn = ent.get('targetname', '')
        if tn == 'dsh_navcmd':
            f.remove_ent(ent)
    cmd = f.create_ent('point_servercommand', targetname='dsh_navcmd', origin='0 0 0')
    auto = f.create_ent('logic_auto', spawnflags='1')
    # OnMapSpawn 延迟 0.5s 下发，由调用方决定链条；默认仍是 nav_generate
    auto.add_out(vmf.Output('OnMapSpawn', 'dsh_navcmd', 'Command',
                            cmd_text, delay_sec, times=-1))
    b.save(dst)
    # 回读校验实体数，确认注入落盘；同时回读命令串，防止参数没写进去
    b2 = BSP(dst)
    ents = list(b2.ents.iter_ents())
    names = [e.get('targetname', '') for e in ents]
    outs = []
    for e in ents:
        if e.get('classname') == 'logic_auto':
            for out in e.outputs:
                outs.append(out.params or '')
    cmd_ok = any(cmd_text in o for o in outs)
    print('INJECT_OK', dst, 'dsh_navcmd=', names.count('dsh_navcmd'), 'logic_auto=',
          sum(1 for e in ents if e.get('classname') == 'logic_auto'),
          'command_echo=', cmd_ok, 'delay=', delay_sec, 'command=', cmd_text)

if __name__ == '__main__':
    main()