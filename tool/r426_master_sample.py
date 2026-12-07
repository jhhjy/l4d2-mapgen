# -*- coding: utf-8 -*-
# R426：向 master 追加「M2-15 进度（R426 样板）」段（纯 LF，字节级追加）
import os
p = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r88_master_plan.md'
with open(p, 'rb') as f:
    raw = f.read()
assert raw.count(b'\r\n') == 0, 'master 应为纯 LF'
text = raw.decode('utf-8')
block = """

### M2-15 进度（R426 样板，2026-12-05 23:00）

- **探针改造**：`tool\\r424_tone_probe.py` 新增 `--levels` 参数（默认仍是 R424 的五档），3,750→3,935 B（纯 LF）。原因：metro 起始亮度 171.4 只需小幅下压，需要更细的高段档位。
- **metro c1 扫档（出生机位，与普查同取景）**：默认 162.9 / 19.69% → min 0.90 157.1 / 12.76% → min 0.85 154.3 / 8.94% → **min 0.80 150.2 / 6.19%** → min 0.75 143.2 / 4.00% → min 0.65 111.8 / 0.28%（骤降，过暗）。取 **0.80**（裁剪降 68.6%、亮度仍在 140–170 中段）。
- **按关卡参数机制**：`tool\\build_type_campaign.ps1` 新增 `$LevelExtraArgs` 表（43,752→44,608 B，纯 LF，PARSE_OK）：同一类型里只有个别关过曝时按关卡追加参数，避免整类同值把正常关一起压暗。当前配置 metro c1/c2 → `--tone-min 0.80`；c3 基线 131.3 / 4.55% 本就不亮，保持默认 1.0。
- **样板 `all15_metro_r426m_c1`**：VMF 2,370,080 B（VMF 内 `tonemap_global,SetAutoExposureMin,0.8` 已确认写入）；BSP **11,220,328 B**；首遍检测到 60 个区域外点实体自动移除、编译回环再移除 5 个问题道具后重编，最终 outside=0、日志 0 LEAK / 0 FATAL / 0 UNBOUNDED（唯一 ERROR 仍是可选清理步骤缺 `srctools`）；smoke `map_line=True loaded=True`；出生机位 **154.8 / 6.77%**（基线 171.4 / 20.20%，裁剪降 **66.5%**，亮度落 140–170 ✔）。
- **回滚点**：`D:\\L4D2_Work\\R426_backup\\`（探针与构建脚本改前版）；旧包 `all15_metro_r406m_campaign.vpk` 已归档 `D:\\L4D2_Work\\archive\\addons_dup\\R426\\`。
"""
with open(p, 'ab') as f:
    f.write(block.encode('utf-8'))
print('MASTER_BYTES=', os.path.getsize(p))
