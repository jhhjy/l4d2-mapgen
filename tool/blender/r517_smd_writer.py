# -*- coding: utf-8 -*-
"""
r517_smd_writer.py —— B 腿资产批自研 SMD/QC 生成器（不依赖任何 Blender 插件）

职责：
1. 用纯 Python 手写 Source SMD（reference 网格）文本与 QC 脚本文本；
2. 提供确定性随机数助手（同 seed 可复现），供后续植被程序化几何使用；
3. 提供 studiomdl 调用封装，抓取日志并统计 ERROR 行数。

SMD 结构（参考既往可编译样本 wheatmdl/test1.smd、weed_clump01.smd）：
    version 1
    nodes
    0 "root" -1
    end
    skeleton
    time 0
    0 0 0 0 0 0 0
    end
    triangles
    <材质名>
    <bone> <x> <y> <z> <nx> <ny> <nz> <u> <v>   （批39 修正：pos→normal→UV，单骨无尾权重）
    ...
    end

QC 关键指令：$modelname / $staticprop / $surfaceprop / $cdmaterials / $body / $sequence。

单位纪律（Source / Blender 硬约束，接 Blender 前必读，二选一、严禁两处都改）：
- Source 引擎 1 个单位 = 1 英寸(inch) = 0.0254 米；SMD 内坐标数字一律按英寸读。
- Blender 默认 1 BU(Blender Unit) = 1 米 = 39.3701 英寸。
- 将来一旦接 Blender（headless 或交互），写盘前必须把坐标统一到英寸，且只能选一条：
  A. scene.unit_settings.scale_length = 0.0254，在 Blender 内直接按英寸建模，导出不再二次换算；
  B. Blender 仍按米建模，导出前对坐标统一乘 0.0254 再写盘。
- 严禁 A、B 两处同时改：重复缩放会得到 1/39.3701 的二次错误（模型被二次缩小约 1/39）。
- 轴向：Source 为 Z-up（高度在 z 轴），y 为纵深；写盘不得改轴向。

现状核对（2026-12 本脚本）：
- 当前通路为纯 Python 直写 SMD 文本，不经过 Blender，Blender 仅做过只读 headless 探测；
- 坐标由生成器直接按英寸给出（立方体 side=32.0u、草高 26~46u、树高 70~82u 均为英寸）；
- scale_length=0.0254 与“导出前乘 0.0254”两条换算本脚本都未启用，代码内不含任何缩放因子；
- 待 Blender 回路落地时，在 A/B 中选定唯一一条并在此处登记，禁止叠加第二条。
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from random import Random

# ---------------------------------------------------------------------------
# 路径常量（本机固定）
# ---------------------------------------------------------------------------
L4D_ROOT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D_GAME = L4D_ROOT / "left4dead2"                       # 游戏内容根（-game 指向）
STUDIOMDL = L4D_ROOT / "bin" / "studiomdl.exe"           # 模型编译器


# ---------------------------------------------------------------------------
# 基础数据结构
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Vert:
    """单个顶点：位置、UV、法线；weight 固定 1.0（单骨）。"""
    pos: tuple[float, float, float]
    uv: tuple[float, float]
    nrm: tuple[float, float, float]


def _fmt(v: float) -> str:
    """统一保留 4 位小数，避免浮点噪声导致同 seed 输出不可复现。"""
    return f"{v:.4f}"


# ---------------------------------------------------------------------------
# SMD / QC 文本生成
# ---------------------------------------------------------------------------
def build_smd(material_faces: list[tuple[str, list[list[Vert]]]],
              bone_name: str = "root") -> str:
    """
    生成 reference SMD 全文。
    material_faces: [(材质名, [三角形0, 三角形1, ...])]，每个三角形是 3 个 Vert。
    """
    lines: list[str] = []
    lines.append("version 1")
    # 骨骼节点段：单骨 root，父骨 -1
    lines.append("nodes")
    lines.append(f'0 "{bone_name}" -1')
    lines.append("end")
    # 骨架段：time 0，根骨位于原点
    lines.append("skeleton")
    lines.append("time 0")
    lines.append("0 0 0 0 0 0 0")
    lines.append("end")
    # 网格三角段
    lines.append("triangles")
    for material, tris in material_faces:
        for tri in tris:
            lines.append(material)
            for vert in tri:
                x, y, z = vert.pos
                u, v = vert.uv
                nx, ny, nz = vert.nrm
                # 批39 修正：官方/srctools 顶点字段序为 bone x y z nx ny nz u v
                # （pos→normal→UV），原误为 pos→UV→normal→weight。
                # 单骨不写尾权重：srctools 单骨省略链接，尾带 1.0000 会被
                # ValveSMD/srctools 严格解析器误判为 link 骨号而拒绝。
                lines.append(
                    "0 "
                    f"{_fmt(x)} {_fmt(y)} {_fmt(z)} "
                    f"{_fmt(nx)} {_fmt(ny)} {_fmt(nz)} "
                    f"{_fmt(u)} {_fmt(v)}"
                )
    lines.append("end")
    return "\n".join(lines) + "\n"


def build_qc(modelname: str, smd_name: str, surfaceprop: str,
             cdmaterials: str) -> str:
    """生成 QC 全文（静态道具：$staticprop，无需 phy 碰撞）。"""
    return "\n".join([
        f'$modelname "{modelname}"',
        "$staticprop",
        f'$surfaceprop "{surfaceprop}"',
        f'$cdmaterials "{cdmaterials}"',
        f'$body "studio" "{smd_name}"',
        f'$sequence "idle" {{ "{smd_name}" fps 1 }}',
        "",
    ])


# ---------------------------------------------------------------------------
# 立方体几何（通路测试用：32x32x32 u，底边贴 z=0，水平居中）
# ---------------------------------------------------------------------------
def build_cube(side: float = 32.0, material: str = "drygrass01") -> list[tuple[str, list[list[Vert]]]]:
    """
    生成 6 面立方体：每面 1 个 quad，三角化后 12 三角、24 顶点。
    原点在底面中心；x/y ∈ [-h, h]，z ∈ [0, side]。
    """
    h = side / 2.0
    # 8 个角点
    P = {
        "A": (-h, -h, 0.0), "B": (h, -h, 0.0),
        "C": (h, h, 0.0),   "D": (-h, h, 0.0),
        "E": (-h, -h, side), "F": (h, -h, side),
        "G": (h, h, side),   "H": (-h, h, side),
    }
    # 每个面：(法线, 四个角点键，按从外侧看 CCW 顺序)
    faces = [
        ((0.0, 0.0, -1.0), ["A", "B", "C", "D"]),   # 底面
        ((0.0, 0.0, 1.0),  ["E", "F", "G", "H"]),   # 顶面
        ((0.0, -1.0, 0.0), ["A", "B", "F", "E"]),   # 前 y=-h
        ((0.0, 1.0, 0.0),  ["D", "C", "G", "H"]),   # 后 y=+h
        ((1.0, 0.0, 0.0),  ["B", "C", "G", "F"]),   # 右 x=+h
        ((-1.0, 0.0, 0.0), ["A", "E", "H", "D"]),   # 左 x=-h
    ]
    # quad 四角 UV：q0(0,0) q1(1,0) q2(1,1) q3(0,1)
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    tris: list[list[Vert]] = []
    for nrm, keys in faces:
        quad = [Vert(pos=P[k], uv=uvs[i], nrm=nrm) for i, k in enumerate(keys)]
        # 拆成 (q0,q1,q2) 与 (q0,q2,q3) 两个三角
        tris.append([quad[0], quad[1], quad[2]])
        tris.append([quad[0], quad[2], quad[3]])
    return [(material, tris)]


# ---------------------------------------------------------------------------
# 确定性随机助手（供后续植被使用；立方体不调用）
# ---------------------------------------------------------------------------
def make_rng(seed: int) -> Random:
    """返回绑定固定 seed 的 Random，保证同 seed 输出可复现。"""
    return Random(seed)


# ---------------------------------------------------------------------------
# studiomdl 编译封装
# ---------------------------------------------------------------------------
def compile_model(qc_path: Path, log_path: Path) -> tuple[int, int, str]:
    """
    调用 studiomdl 编译，返回 (returncode, error 行数, 日志全文)。
    命令沿用既往可跑通形式：studiomdl -nop4 -verbose -game <L4D> <qc>，cwd=qc 所在目录。
    """
    cmd = [str(STUDIOMDL), "-nop4", "-verbose", "-game", str(L4D_GAME), str(qc_path)]
    proc = subprocess.run(cmd, cwd=str(qc_path.parent), capture_output=True, text=True)
    log_text = (proc.stdout or "") + "\n" + (proc.stderr or "")
    log_path.write_text(log_text, encoding="utf-8", errors="ignore")
    # 统计 ERROR 行数（WARNING 不计入）
    err_lines = [ln for ln in log_text.splitlines() if ln.strip().lower().startswith("error")]
    return proc.returncode, len(err_lines), log_text


def sha256_text(path: Path) -> str:
    """读取文本文件 SHA256，用于复现性比对。"""
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description="自研 SMD/QC 生成器（B 腿资产批）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    cube = sub.add_parser("cube", help="生成测试立方体 SMD/QC")
    cube.add_argument("--staging", required=True, help="SMD/QC 暂存目录（D 盘重型临时区）")
    cube.add_argument("--name", default="r517_cube", help="模型文件名（不含扩展名）")
    cube.add_argument("--modelname", default="test/r517_cube.mdl", help="QC $modelname 路径")
    cube.add_argument("--material", default="drygrass01", help="引用的材质名（stock，不另出 VMT）")
    cube.add_argument("--side", type=float, default=32.0, help="立方体边长 u")

    args = ap.parse_args()

    if args.cmd == "cube":
        staging = Path(args.staging)
        staging.mkdir(parents=True, exist_ok=True)
        faces = build_cube(side=args.side, material=args.material)
        smd = build_smd(faces)
        qc = build_qc(modelname=args.modelname, smd_name=f"{args.name}.smd",
                      surfaceprop="default", cdmaterials="models/props_foliage/")
        (staging / f"{args.name}.smd").write_text(smd, encoding="utf-8", newline="\n")
        (staging / f"{args.name}.qc").write_text(qc, encoding="utf-8", newline="\n")
        print(f"SMD: {staging / (args.name + '.smd')}")
        print(f"QC : {staging / (args.name + '.qc')}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
