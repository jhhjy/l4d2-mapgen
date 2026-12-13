# -*- coding: utf-8 -*-
"""
build_cube.py —— 立方体通路测试编排器（B 腿任务 1）

流程：
1. 调用 r517_smd_writer 生成确定性 SMD/QC（同 seed 同输出）；
2. 调用 studiomdl 编译，统计 ERROR 行数；
3. 把游戏目录产出的 mdl/vvd/vtx 复制到交付区 assets/models/test/；
4. 打印四件套存在性、体积、SHA256 与错误计数，供回执核验。

静态道具说明：$staticprop 模型不出 .phy（碰撞 0 字节），属正常省略，不视为缺件。
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

# 让脚本能同目录导入 writer
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r517_smd_writer as W  # noqa: E402

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
# 交付区（独占写区）
DELIVER = WS / "assets" / "models" / "test"
# 游戏内编译输出位置（studiomdl 按 -game 与 $modelname 落在 gamedir\models\test\）
GAME_OUT = W.L4D_GAME / "models" / "test"


def run(name: str, staging: Path) -> dict:
    """单次：生成 → 编译 → 拷贝 → 汇总。返回结果字典。"""
    staging.mkdir(parents=True, exist_ok=True)
    DELIVER.mkdir(parents=True, exist_ok=True)

    # 1) 生成 SMD/QC（立方体无随机项，确定性来自固定几何）
    faces = W.build_cube(side=32.0, material="drygrass01")
    smd_text = W.build_smd(faces)
    qc_text = W.build_qc(
        modelname="test/r517_cube.mdl",
        smd_name=f"{name}.smd",
        surfaceprop="default",
        cdmaterials="models/props_foliage/",
    )
    smd_path = staging / f"{name}.smd"
    qc_path = staging / f"{name}.qc"
    smd_path.write_text(smd_text, encoding="utf-8", newline="\n")
    qc_path.write_text(qc_text, encoding="utf-8", newline="\n")

    # 2) 编译
    log_path = staging / f"{name}_build.log"
    rc, errs, _ = W.compile_model(qc_path, log_path)

    # 3) 拷贝四件套（.phy 静态道具省略）
    copied: dict[str, Path] = {}
    for ext in (".mdl", ".vvd", ".dx90.vtx", ".phy"):
        src = GAME_OUT / f"{name}{ext}"
        if src.exists():
            dst = DELIVER / src.name
            shutil.copy2(src, dst)
            copied[ext] = dst

    # 4) 汇总
    summary = {
        "name": name,
        "staging": str(staging),
        "rc": rc,
        "errors": errs,
        "smd_sha256": W.sha256_text(smd_path),
        "qc_sha256": W.sha256_text(qc_path),
        "copied": {k: (str(v), v.stat().st_size) for k, v in copied.items()},
        "log": str(log_path),
    }
    return summary


if __name__ == "__main__":
    import json
    # 两次运行到不同暂存目录，用于复现性比对
    s1 = run("r517_cube", Path(r"D:\r517_staging\cube"))
    s2 = run("r517_cube", Path(r"D:\r517_staging\cube_repro"))
    print(json.dumps({"run1": s1, "run2": s2}, ensure_ascii=False, indent=2))
    # 复现断言：两次 SMD/QC 文本哈希必须一致
    same_smd = s1["smd_sha256"] == s2["smd_sha256"]
    same_qc = s1["qc_sha256"] == s2["qc_sha256"]
    print(f"REPRO_SMD_HASH_MATCH={same_smd}")
    print(f"REPRO_QC_HASH_MATCH={same_qc}")
