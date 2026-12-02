# -*- coding: utf-8 -*-
"""
批量解压 Downloads 里的三方图压缩包并抽出所有 .bsp

为什么要写成脚本而不是一条条命令：
  vpk.exe 是老的 ANSI 程序，遇到中文路径会直接写不出文件（报 "Tried to Write NULL
  file handle!"），而且它不会自动创建 maps 子目录。所以每个包都要走
  "解压 → 复制成纯英文临时名 → 建 maps 目录 → 列出 bsp → 逐个提取" 这一套。
  39 个包挨个手敲不现实，统一交给这里循环。

输出：
  maps/thirdparty-downloads/bsp/<包序号>_<原 bsp 名>.bsp
  reports/downloads-extract-manifest.json   清单，记录每个包对应哪些 bsp
"""
import json
import os
import shutil
import subprocess
import sys

WORK = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
DL = r"C:\Users\<user>\Downloads"
BASE = os.path.join(WORK, "maps", "thirdparty-downloads")
TMP = os.path.join(BASE, "_tmp")
OUT = os.path.join(BASE, "bsp")
SEVEN = r"C:\Program Files\7-Zip\7z.exe"
VPK = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe"

ARCHIVE_EXT = (".zip", ".rar", ".7z")


def run(cmd, cwd=None):
    """跑外部命令，吞掉噪声输出，只把有用行返回来。"""
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def list_bsp(vpk_path):
    """列出 vpk 里的 .bsp 条目。返回形如 maps/xxx.bsp 的列表。"""
    rc, out = run([VPK, "l", vpk_path])
    if rc != 0:
        return []
    hits = []
    for ln in out.splitlines():
        s = ln.strip()
        if s.lower().endswith(".bsp") and not s.startswith("CDynamic"):
            hits.append(s)
    return hits


def extract(vpk_path, entry, dest_dir):
    """提取单个条目。vpk 需要 maps 目录先存在，且 vpk 路径必须是纯 ASCII。"""
    os.makedirs(os.path.join(dest_dir, "maps"), exist_ok=True)
    rc, out = run([VPK, "x", vpk_path, entry], cwd=dest_dir)
    src = os.path.join(dest_dir, os.path.normpath(entry.replace("/", os.sep)))
    return src if os.path.isfile(src) else None


def main():
    os.makedirs(OUT, exist_ok=True)
    archives = sorted(f for f in os.listdir(DL) if f.lower().endswith(ARCHIVE_EXT))
    manifest = []
    print(f"共 {len(archives)} 个压缩包")

    for idx, name in enumerate(archives, 1):
        tag = f"{idx:02d}"
        pkg_tmp = os.path.join(TMP, tag)
        # 每个包一个干净临时目录，避免上一个包的 vpk 混进来
        if os.path.isdir(pkg_tmp):
            shutil.rmtree(pkg_tmp, ignore_errors=True)
        os.makedirs(pkg_tmp, exist_ok=True)

        src = os.path.join(DL, name)
        rc, out = run([SEVEN, "x", src, f"-o{pkg_tmp}", "-y", "-sccUTF-8"])
        if rc != 0:
            print(f"[{tag}] 解压失败 {name}")
            manifest.append({"idx": tag, "archive": name, "error": "unzip failed"})
            continue

        # 解压出来可能是 vpk，也可能是嵌套的目录
        vpks = []
        for dp, _, fns in os.walk(pkg_tmp):
            for fn in fns:
                if fn.lower().endswith(".vpk"):
                    vpks.append(os.path.join(dp, fn))
        if not vpks:
            print(f"[{tag}] 包里没有 vpk: {name}")
            manifest.append({"idx": tag, "archive": name, "error": "no vpk"})
            continue

        got = []
        for vi, v in enumerate(vpks, 1):
            # 复制成纯英文名，绕开 ANSI 程序的路径限制
            safe = os.path.join(pkg_tmp, f"m{tag}_{vi}.vpk")
            if v != safe:
                shutil.copy2(v, safe)
            entries = list_bsp(safe)
            if not entries:
                continue
            for entry in entries:
                base = os.path.basename(entry)
                extracted = extract(safe, entry, pkg_tmp)
                if not extracted:
                    print(f"  [{tag}] 提取失败 {entry}")
                    continue
                # 重命名成"序号_原名"，避免不同包的同名 bsp 互相覆盖
                final = os.path.join(OUT, f"{tag}_{base}")
                if os.path.exists(final):
                    final = os.path.join(OUT, f"{tag}_{vi}_{base}")
                shutil.move(extracted, final)
                got.append({"file": os.path.basename(final),
                            "size": os.path.getsize(final),
                            "entry": entry})
                print(f"  [{tag}] {base} -> {os.path.getsize(final):,} B")

        manifest.append({"idx": tag, "archive": name, "vpks": len(vpks), "bsps": got})
        # 抽完就删临时目录，39 个包全留着会吃掉十几 GB
        shutil.rmtree(pkg_tmp, ignore_errors=True)

    with open(os.path.join(WORK, "reports", "downloads-extract-manifest.json"),
              "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)

    total = sum(len(m.get("bsps", [])) for m in manifest)
    print(f"\n完成：{total} 张 bsp 已抽出")


if __name__ == "__main__":
    sys.exit(main() or 0)
