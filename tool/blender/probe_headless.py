# -*- coding: utf-8 -*-
# 只读探测脚本：验证 Blender headless 可用，并枚举已加载/可用的插件模块
# 用途：B 腿资产批 1 前置确认，不修改任何场景、不安装任何插件
import bpy
import sys
import addon_utils

# 打印 Blender 版本信息，供回执记录
print("PROBE_BLENDER_VERSION:", bpy.app.version_string)

# 枚举 addon_utils 已知模块（含未启用项），用于判断 Source 导出插件是否在装
names = []
try:
    for mod in addon_utils.modules():
        names.append(getattr(mod, "__name__", str(mod)))
except Exception as e:
    print("PROBE_ENUM_ERROR:", repr(e))

print("PROBE_MODULE_COUNT:", len(names))
for n in sorted(names):
    print("PROBE_MODULE:", n)

# 单独尝试直接导入 Source Tools / SourceOps，作为兜底确认
for cand in ("io_scene_valvesource", "sourceops"):
    try:
        __import__(cand)
        print("PROBE_IMPORT_OK:", cand)
    except Exception as e:
        print("PROBE_IMPORT_MISS:", cand, type(e).__name__)

# 标记脚本正常结束，便于日志判定
print("PROBE_DONE_OK")
