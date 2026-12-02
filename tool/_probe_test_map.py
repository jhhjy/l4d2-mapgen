# -*- coding: utf-8 -*-
"""【已废弃】原 _probe_test_map.py：logic_relay + vscripts 方案的测试地图生成器。

为什么废弃
----------
1. 前提被推翻。原假设是"给 logic_relay 挂 vscripts，被 Trigger 时有脚本回调"，
   因此要专门造一张 relay 测试图。但 base.fgd 57-66 行显示：

       @BaseClass = Targetname
       [
           targetname ...
           vscripts(scriptlist)      <- 在这里，不在 logic_relay 自己的定义块里
           thinkfunction(string)
           input RunScriptFile(script)
           input RunScriptCode(string)
       ]

   vscripts / RunScriptCode 属于基类，所有带 targetname 的实体都继承。
   于是根本不需要新建 relay、不需要 .nut 文件、更不需要单独一张测试图。

2. 本文件在被写出时就被污染，语法都过不了。原版坏点（逐条留证）：

       from pathlib import Path lame          <- 多了 lame
       W = N * CELL509战斗中                   <- 多了 509战斗中
       vmf.make_prism(...).plush) decor)      <- plush + decor，括号错乱
       box((0, 0, 0), (W, T, HUNGER), WALL)   <- HUNGER 应为 H
       box((0, W - T, 0ident), ...)           <- 0ident 应为 0
       Order影响="1"                          <- 多了 影响
       末尾 vmf.create_ent("light", ..., _distance  <- 文件在此截断

   原样样本留存在 _probe_test_map.py.polluted-20261118。

正确做法
----------
不造新图，直接在现成地图的实体上加一条影子连线：

    maze_generator.OnPressed          -> maze_spawn_probe.RunScriptCode  printl('PROBE_GAS')
    maze_exit_door_trigger.OnStartTouch -> maze_spawn_probe.RunScriptCode  printl('PROBE_DOORTOUCH')
    maze_gate_unlock.OnTrigger        -> maze_spawn_probe.RunScriptCode  printl('PROBE_UNLOCK')

这三条已于 2026-11-18 写入 maps/maze_alone.vmf 并通过 vbsp + vrad 编译。
判断是否生效，只需进图触发一次，看 console 有没有 PROBE_*。

本文件现在只做一件事：被人误跑时打印这段说明，不产生任何地图、不改任何文件。
"""


def main():
    print(__doc__)
    print("== 本文件已废弃：不生成地图、不写文件。正确做法见上方说明。 ==")


if __name__ == "__main__":
    main()
