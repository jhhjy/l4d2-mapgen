# -*- coding: utf-8 -*-
"""
r517_smd_pipdiff.py —— 任务2：srctools 版 SMD 与自研 r517_smd_writer.py 版 SMD 逐字节 diff 探针

用途（只做比对，不替换写盘层）：
1. 用自研 W.build_cube 取同一立方体几何，分别产出：
   - 自研版 SMD（W.build_smd，纯文本，4 位小数，空格分隔，单骨尾带 1.0000 权重）；
   - srctools 版 SMD（Mesh.blank 建根骨 → 填 Triangle/Vertex → Mesh.export 写盘，6 位小数，Tab 分隔，单骨不带权重）。
2. 逐字节比对两份文件，分类统计：头版本号、nodes 段、skeleton 段、顶点字段顺序、UV/坐标小数位、分隔符、单骨权重。
3. 用 ValveSMD（GPLv3，仅语法校验、不进主链）与 srctools 解析器分别试读两份文件，记录接受/拒绝。

结论口径：完全一致才允许替换写盘层；本探针只产出事实，不改动主链。
"""
from __future__ import annotations

import difflib
import json
import sys
from pathlib import Path

# 让脚本能同目录导入自研 writer
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r517_smd_writer as W  # noqa: E402

from srctools.math import Vec  # noqa: E402
from srctools.smd import Mesh, Triangle, Vertex  # noqa: E402

# D 盘重型临时区（本探针产物）
STAGING = Path(r"D:\r517_staging\pipdiff")


def build_self_smd() -> str:
    """用自研通路生成立方体 SMD 文本（与 build_cube.py 同几何）。"""
    faces = W.build_cube(side=32.0, material="drygrass01")
    return W.build_smd(faces)


def build_srctools_smd() -> bytes:
    """把同一立方体几何灌进 srctools Mesh，用其 export() 写出字节。"""
    faces = W.build_cube(side=32.0, material="drygrass01")
    mesh = Mesh.blank("root")
    root = mesh.root_bone()
    for material, tris in faces:
        for tri in tris:
            verts = []
            for v in tri:
                verts.append(Vertex(
                    Vec(*v.pos),
                    Vec(*v.nrm),
                    v.uv[0], v.uv[1],
                    [(root, 1.0)],
                ))
            mesh.triangles.append(Triangle(material, *verts))
    # export 接收二进制写文件对象
    import io
    buf = io.BytesIO()
    mesh.export(buf)
    return buf.getvalue()


def valve_smd_validate(path: Path) -> dict:
    """ValveSMD 纯语法校验：能解析=OK，抛异常=FAIL（不进主链，仅记录）。"""
    try:
        from valvesmd import Smd  # 延迟导入，避免主链依赖
        Smd(str(path))
        return {"valvesmd": "OK"}
    except Exception as exc:  # noqa: BLE001 - 探针需捕获一切语法错误
        return {"valvesmd": "FAIL", "error": f"{type(exc).__name__}: {exc}"}


def srctools_parse_validate(path: Path) -> dict:
    """srctools 解析器试读：能 parse=OK，抛异常=FAIL。"""
    try:
        data = path.read_bytes().splitlines()
        Mesh.parse_smd(data)
        return {"srctools_parse": "OK"}
    except Exception as exc:  # noqa: BLE001
        return {"srctools_parse": "FAIL", "error": f"{type(exc).__name__}: {exc}"}


def main() -> int:
    STAGING.mkdir(parents=True, exist_ok=True)
    self_text = build_self_smd()
    srctools_bytes = build_srctools_smd()

    self_path = STAGING / "self_r517_cube.smd"
    srct_path = STAGING / "srctools_r517_cube.smd"
    self_path.write_bytes(self_text.encode("utf-8"))
    srct_path.write_bytes(srctools_bytes)

    self_lines = self_text.splitlines()
    srct_lines = srctools_bytes.decode("latin-1").splitlines()

    # 逐字节判定
    same_bytes = self_text.encode("utf-8") == srctools_bytes
    report = {
        "same_bytes": same_bytes,
        "self_bytes": len(self_text.encode("utf-8")),
        "srctools_bytes": len(srctools_bytes),
        "self_path": str(self_path),
        "srctools_path": str(srct_path),
    }

    # 头版本号（第 1 行）
    report["header_self"] = self_lines[0]
    report["header_srctools"] = srct_lines[0]
    report["header_match"] = self_lines[0] == srct_lines[0]

    # nodes 段（self 第 2~4 行；srctools 第 2 行起）
    report["nodes_self"] = [ln for ln in self_lines[1:4]]
    report["nodes_srctools"] = [ln for ln in srct_lines[1:4]]

    # skeleton 段（self 第 5~8 行）
    report["skeleton_self"] = self_lines[4:8]
    report["skeleton_srctools"] = srct_lines[4:8]

    # 顶点行抽样：取各自第一个三角形的第 1 个顶点行
    report["first_vert_self"] = self_lines[10] if len(self_lines) > 10 else None
    report["first_vert_srctools"] = srct_lines[10] if len(srct_lines) > 10 else None

    # 统一 diff（前 40 行差异上下文）
    udiff = list(difflib.unified_diff(
        self_lines, srct_lines,
        fromfile="self", tofile="srctools", n=1, lineterm="",
    ))
    report["unified_diff_head"] = udiff[:60]
    report["diff_line_count"] = len(udiff)

    # 语法校验
    report["validate_self"] = {**valve_smd_validate(self_path), **srctools_parse_validate(self_path)}
    report["validate_srctools"] = {**valve_smd_validate(srct_path), **srctools_parse_validate(srct_path)}

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
