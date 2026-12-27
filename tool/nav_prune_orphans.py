# -*- coding: utf-8 -*-
"""nav_prune_orphans.py —— 清理 .nav 中与主连通分量不连通的孤立导航区域。

用途：引擎 nav_generate 会把纯装饰几何（船外舷梯、栏杆顶、窗台、架顶等）也
生成成互不相连的小块 NAV。它们从出生点不可达，却会拉低主连通率并干扰 BOT。
本工具按无向连接（四方向 + 梯子）找最大连通块，只保留主块，重新连续编号
区域 ID，并同步改写所有区域引用（连接、遭遇路径、可见性列表、继承可见性）。

不改 BSP 字节数、不改区域几何与属性、不改梯子；只删除孤岛区域及其引用。
所有结构依据本机源码：game/server/nav_file.cpp、game/server/terror/terrornavfile.cpp。
本文件所有函数带中文注释。
"""
import argparse
import json
import shutil
import struct
import sys
from collections import deque
from pathlib import Path

# 复用仓库既有 NAV 解析器/连通审计，输出前必须自检
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nav_parser  # noqa: E402
import r494_nav_conn_audit as audit  # noqa: E402


class Reader:
    """带游标的小端序读取器，越界即报错，防止静默错位。"""

    def __init__(self, data: bytes):
        self.d = data
        self.p = 0

    def take(self, n: int) -> bytes:
        if self.p + n > len(self.d):
            raise ValueError("越界：pos=%d need=%d len=%d" % (self.p, n, len(self.d)))
        b = self.d[self.p:self.p + n]
        self.p += n
        return b

    def u8(self) -> int:
        return self.take(1)[0]

    def u16(self) -> int:
        return struct.unpack("<H", self.take(2))[0]

    def u32(self) -> int:
        return struct.unpack("<I", self.take(4))[0]

    def cstring_raw(self) -> bytes:
        """读取以 0 结尾的裸字符串，保留原始字节。"""
        end = self.d.index(b"\x00", self.p)
        raw = self.d[self.p:end + 1]
        self.p = end + 1
        return raw


def read_place_dir_raw(r: Reader) -> bytes:
    """读取 Place 目录原始字节（不解析名字，保持字节原样）。"""
    start = r.p
    cnt = r.u16()
    for _ in range(cnt):
        n = r.u16()
        r.take(n)
    return r.d[start:r.p]


def parse_area_raw(r: Reader, old_index: int) -> dict:
    """解析单个区域并保存可重写的分块字节。"""
    fixed = r.take(40)                    # id(4)+attr(4)+nw(12)+se(12)+neZ(4)+swZ(4)
    old_id = struct.unpack_from("<I", fixed, 0)[0]
    conn = []
    for _ in range(4):                    # 四方向连接（area ID 列表）
        n = r.u32()
        conn.append([r.u32() for _ in range(n)])
    # 掩体点整段保留原始字节；只数个数
    hs_count = r.u8()
    hs_chunks = []
    for _ in range(hs_count):
        h = r.take(4 + 12 + 1)            # HidingSpot: id(u32)+pos(3f)+flags(u8)
        hs_chunks.append(h)
    # 遭遇路径：解析引用以便过滤/重编号，保留 spot 原始字节
    enc_count = r.u32()
    encounters = []
    for _ in range(enc_count):
        from_id = r.u32(); from_dir = r.u8()
        to_id = r.u32(); to_dir = r.u8()
        spot_count = r.u8()
        spots_raw = r.take(spot_count * 5)
        encounters.append((from_id, from_dir, to_id, to_dir, spot_count, spots_raw))
    place_raw = r.take(2)                 # place 目录索引
    ladder_raw = []
    for _ in range(2):                    # 两方向梯子连接，整段保留（只处理 count=0 场景）
        n = r.u32()
        ladder_raw.append((n, r.take(4 * n)))
    el_raw = r.take(8 + 16)               # earliest(2f)+light(4f)
    spawn_attr = r.u32()
    fog_raw = r.take(2)
    vis_count = r.u32()
    vis = []
    for _ in range(vis_count):
        idx = r.u32()
        typ = r.u8()
        vis.append((idx, typ))
    inherit_id = r.u32()
    return {
        "old_index": old_index, "old_id": old_id, "fixed_tail": fixed[4:],
        "conn": conn, "hs_count": hs_count, "hs_chunks": hs_chunks,
        "encounters": encounters, "place_raw": place_raw,
        "ladder_raw": ladder_raw, "el_raw": el_raw,
        "spawn_attr": spawn_attr, "fog_raw": fog_raw,
        "vis": vis, "inherit_id": inherit_id,
    }


def read_nav_struct(path: Path) -> dict:
    """完整读取 NAV 为可重写的结构；仅接受 version=16/sub=14。"""
    data = path.read_bytes()
    r = Reader(data)
    header_raw = r.take(4 + 4 + 4 + 4 + 1)   # magic+ver+sub+bspSize+analyzed
    magic, ver, sub, bsp_size, analyzed = struct.unpack("<4I B", header_raw)
    if magic != nav_parser.NAV_MAGIC or ver != 16 or sub != 14:
        raise ValueError("仅支持 L4D2 NAV v16/sub14：%s" % path)
    places_raw = read_place_dir_raw(r)
    has_unnamed = r.take(1)
    zombie_raw = r.cstring_raw()
    fog_raw = read_place_dir_raw(r)
    area_count = r.u32()
    areas = [parse_area_raw(r, i) for i in range(area_count)]
    ladder_count = r.u32()
    # 先限制无梯子，保证不会遗留失效梯子连接；若未来需要可扩展映射
    if ladder_count != 0:
        raise ValueError("当前裁剪器只处理 ladder_count=0 的 NAV，实际=%d" % ladder_count)
    tail_raw = r.take(len(data) - r.p)
    if r.p != len(data):
        raise ValueError("NAV 解析未刚好到文件尾")
    return {
        "header_raw": header_raw, "places_raw": places_raw,
        "has_unnamed": has_unnamed, "zombie_raw": zombie_raw,
        "fog_raw": fog_raw, "area_count": area_count, "areas": areas,
        "ladder_count": ladder_count, "tail_raw": tail_raw,
    }


def largest_component(areas: list) -> set:
    """按四方向无向连接求最大连通分量，返回保留的旧索引集合。"""
    by_id = {a["old_id"]: a["old_index"] for a in areas}
    adj = {i: set() for i in range(len(areas))}
    for a in areas:
        i = a["old_index"]
        for lst in a["conn"]:
            for oid in lst:
                if oid in by_id and by_id[oid] != i:
                    adj[i].add(by_id[oid])
                    adj[by_id[oid]].add(i)
    seen = set()
    best = set()
    for start in range(len(areas)):
        if start in seen:
            continue
        comp = set()
        q = deque([start]); seen.add(start)
        while q:
            cur = q.popleft(); comp.add(cur)
            for nxt in adj[cur]:
                if nxt not in seen:
                    seen.add(nxt); q.append(nxt)
        if len(comp) > len(best) or (len(comp) == len(best) and min(comp) < min(best or {10**9})):
            best = comp
    return best


def prune_nav(path: Path, out_path: Path, dry_run: bool = False) -> dict:
    """裁剪指定 NAV，保留最大连通块；返回审计统计。"""
    st = read_nav_struct(path)
    areas = st["areas"]
    old_indexes = {a["old_index"] for a in areas}
    # 校验输入引用一致性，防止源文件本身损坏
    old_ids = {a["old_id"] for a in areas}
    # 唯一性只需检查一次，放在循环外避免重复校验
    if len(old_ids) != len(areas):
        raise ValueError("源 NAV 区域 ID 不唯一")
    for a in areas:
        for lst in a["conn"]:
            for oid in lst:
                if oid not in old_ids:
                    raise ValueError("源 NAV 连接指向不存在 ID %d" % oid)
        for idx, _t in a["vis"]:
            if idx != 0xFFFFFFFF and idx not in old_indexes:
                raise ValueError("源 NAV 可见性索引越界 %d" % idx)
    keep = largest_component(areas)
    keep_sorted = sorted(keep)
    old_id_to_new = {areas[i]["old_id"]: n + 1 for n, i in enumerate(keep_sorted)}
    old_index_to_new = {i: n for n, i in enumerate(keep_sorted)}
    removed_count = len(areas) - len(keep_sorted)
    # R658：遭遇路径的 SpotOrder 只存隐藏点 ID，必须按保留区现有隐藏点过滤。
    # 若原样保留，被裁区域带走的隐藏点会成为悬空引用，引擎 PostLoad 会报
    # “Corrupt navigation data. Missing Hiding Spot”。
    all_hs_ids = []
    kept_hs_ids = set()
    for i, a in enumerate(areas):
        for chunk in a["hs_chunks"]:
            sid = struct.unpack_from("<I", chunk, 0)[0]
            all_hs_ids.append(sid)
            if i in keep:
                kept_hs_ids.add(sid)
    if len(all_hs_ids) != len(set(all_hs_ids)):
        raise ValueError("源 NAV 隐藏点 ID 重复")
    # 校验源文件隐藏点引用完整：源文件应无悬空引用，异常即拒绝裁剪
    all_hs_set = set(all_hs_ids)
    for a in areas:
        for (_fid, _fdir, _tid, _tdir, sc, sraw) in a["encounters"]:
            if len(sraw) != sc * 5:
                raise ValueError("源 NAV 遭遇路径隐藏点块长度不符")
            for off in range(0, sc * 5, 5):
                sid = struct.unpack_from("<I", sraw, off)[0]
                if sid not in all_hs_set:
                    raise ValueError("源 NAV 遭遇路径引用不存在隐藏点 %d" % sid)
    # 逐块重写
    chunks = [st["header_raw"], st["places_raw"], st["has_unnamed"], st["zombie_raw"],
              st["fog_raw"], struct.pack("<I", len(keep_sorted))]
    enc_removed = 0
    enc_spot_refs_removed = 0
    vis_trimmed = 0
    inherit_zeroed = 0
    for i in keep_sorted:
        a = areas[i]
        new_id = old_id_to_new[a["old_id"]]
        chunks.append(struct.pack("<I", new_id) + a["fixed_tail"])
        for lst in a["conn"]:
            kept = [old_id_to_new[oid] for oid in lst if oid in old_id_to_new]
            chunks.append(struct.pack("<I", len(kept)) + b"".join(struct.pack("<I", x) for x in kept))
        chunks.append(bytes([a["hs_count"]]))
        chunks.extend(a["hs_chunks"])
        decoded_enc = []
        for (fid, fdir, tid, tdir, sc, sraw) in a["encounters"]:
            refs = [x for x in (fid, tid) if x != 0]
            if any(x not in old_id_to_new for x in refs):
                enc_removed += 1
                continue
            nf = old_id_to_new.get(fid, 0) if fid != 0 else 0
            nt = old_id_to_new.get(tid, 0) if tid != 0 else 0
            # R658：逐条过滤 SpotOrder，仅保留仍存在于保留区隐藏点列表中的引用，
            # 同步收缩 spot_count；全空列表与引擎常见的空遭遇路径保持等价结构。
            kept_spot_chunks = []
            for off in range(0, sc * 5, 5):
                sid = struct.unpack_from("<I", sraw, off)[0]
                if sid in kept_hs_ids:
                    kept_spot_chunks.append(sraw[off:off + 5])
                else:
                    enc_spot_refs_removed += 1
            new_spots = b"".join(kept_spot_chunks)
            decoded_enc.append((nf, fdir, nt, tdir, len(kept_spot_chunks), new_spots))
        chunks.append(struct.pack("<I", len(decoded_enc)))
        for (nf, fdir, nt, tdir, sc, sraw) in decoded_enc:
            chunks.append(struct.pack("<I B I B B", nf, fdir, nt, tdir, sc) + sraw)
        chunks.append(a["place_raw"])
        for (n, raw) in a["ladder_raw"]:
            chunks.append(struct.pack("<I", n) + raw)
        chunks.append(a["el_raw"])
        chunks.append(struct.pack("<I", a["spawn_attr"]))
        chunks.append(a["fog_raw"])
        new_vis = []
        for idx, typ in a["vis"]:
            if idx in old_index_to_new:
                new_vis.append((old_index_to_new[idx], typ))
            else:
                vis_trimmed += 1
        chunks.append(struct.pack("<I", len(new_vis)))
        for idx, typ in new_vis:
            chunks.append(struct.pack("<I B", idx, typ))
        if a["inherit_id"] == 0:
            new_inherit = 0
        elif a["inherit_id"] in old_id_to_new:
            new_inherit = old_id_to_new[a["inherit_id"]]
        else:
            new_inherit = 0; inherit_zeroed += 1
        chunks.append(struct.pack("<I", new_inherit))
    chunks.append(struct.pack("<I", 0))      # ladder_count=0
    chunks.append(st["tail_raw"])
    blob = b"".join(chunks)
    if not dry_run:
        out_path.write_bytes(blob)
    # 自检：新文件可被现成解析器与连通审计完整读取，且只剩 1 个连通块
    tmp = out_path if not dry_run else path.with_suffix(".selftest.tmp")
    if dry_run:
        tmp.write_bytes(blob)
    try:
        parsed = nav_parser.parse_nav(str(tmp))
        check = audit.audit_one(str(tmp))
        if check.get("areas") != len(keep_sorted) or check.get("components") != 1 or check.get("outside_main") != 0:
            raise ValueError("自检失败：%s" % check)
        ids = [a["id"] for a in parsed["areas"]]
        if ids != list(range(1, len(ids) + 1)):
            raise ValueError("自检失败：新 ID 非连续 1..N")
        for a in parsed["areas"]:
            for lst in (a.get("connect") or {}).values():
                for oid in lst:
                    if oid < 1 or oid > len(ids):
                        raise ValueError("自检失败：连接悬空 %d" % oid)
            for v in a.get("visible") or []:
                if not (0 <= v["index"] < len(ids) or v["index"] == 0xFFFFFFFF):
                    raise ValueError("自检失败：可见性索引悬空 %d" % v["index"])
        if parsed["header"]["bsp_size"] != struct.unpack("<I", st["header_raw"][12:16])[0]:
            raise ValueError("自检失败：bsp_size 被改写")
        # R658：用结构读取器复查输出 NAV，确认遭遇路径的起终点区域与隐藏点均无悬空引用
        out_st = read_nav_struct(tmp)
        out_area_ids = {oa["old_id"] for oa in out_st["areas"]}
        out_hs_ids = []
        for oa in out_st["areas"]:
            for chunk in oa["hs_chunks"]:
                out_hs_ids.append(struct.unpack_from("<I", chunk, 0)[0])
        out_hs_set = set(out_hs_ids)
        if len(out_hs_ids) != len(out_hs_set):
            raise ValueError("自检失败：输出隐藏点 ID 重复")
        for oa in out_st["areas"]:
            for (fid, _fdir, tid, _tdir, sc, sraw) in oa["encounters"]:
                if fid not in out_area_ids or tid not in out_area_ids:
                    raise ValueError("自检失败：遭遇路径起终点区域悬空 %d/%d" % (fid, tid))
                if len(sraw) != sc * 5:
                    raise ValueError("自检失败：遭遇路径隐藏点块长度不符")
                for off in range(0, sc * 5, 5):
                    sid = struct.unpack_from("<I", sraw, off)[0]
                    if sid not in out_hs_set:
                        raise ValueError("自检失败：遭遇路径隐藏点悬空 %d" % sid)
    finally:
        if dry_run and tmp.exists():
            tmp.unlink()
    return {
        "input": str(path), "output": str(out_path),
        "bytes_in": path.stat().st_size, "bytes_out": len(blob),
        "areas_in": len(areas), "areas_out": len(keep_sorted),
        "components_removed": removed_count,
        "main_share_before": round(len(keep_sorted) / len(areas), 4),
        "encounters_removed": enc_removed,
        "encounter_spot_refs_removed": enc_spot_refs_removed,
        "visibility_entries_trimmed": vis_trimmed,
        "inherit_visibility_zeroed": inherit_zeroed,
        "bsp_size": parsed["header"]["bsp_size"],
    }


def main(argv=None) -> int:
    """命令行入口：支持单个文件原地裁剪（自动先备份原文件）。"""
    ap = argparse.ArgumentParser(description="裁剪 L4D2 .nav 孤立连通块（只保留最大连通块）")
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", default=None)  # 省略时原地覆盖（需先指定 --backup-dir 留备份）
    ap.add_argument("--backup-dir", default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--report", default=None)
    args = ap.parse_args(argv)
    inp = Path(args.input)
    out = Path(args.output) if args.output else inp
    if inp == out and args.backup_dir:
        bdir = Path(args.backup_dir); bdir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(inp, bdir / inp.name)
    # 先对原始输入做一次“保留全部”不可能；这里直接裁剪，若本来 1 块则不写覆盖
    st = read_nav_struct(inp)
    keep = largest_component(st["areas"])
    if len(keep) == len(st["areas"]):
        # 已单连通块：输出到不同路径时仍需复制成品，便于批量管线统一取用
        if out != inp and not args.dry_run:
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(inp, out)
        info = {"input": str(inp), "output": str(out), "no_change": True,
                "areas": len(keep), "bytes": inp.stat().st_size}
        print(json.dumps(info, ensure_ascii=False))
        if args.report:
            Path(args.report).write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 0
    info = prune_nav(inp, out, dry_run=args.dry_run)
    print(json.dumps(info, ensure_ascii=False))
    if args.report:
        Path(args.report).write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
