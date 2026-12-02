"""从 turn1 相机屏幕像素反查 BSP 面：用于定位画面里那块棕色悬空板。"""
import math
import sys

import srctools.bsp as bsp
from srctools import Vec

BSP_PATH = r"maps\maze_ascent.bsp"
CAM = Vec(4340.0, 1200.0, 430.0)
PITCH = math.radians(16.0)   # 正=向下
YAW = math.radians(60.0)
HFOV = math.radians(90.0)
W, H = 1600.0, 900.0


def norm(v: Vec) -> Vec:
    return v.norm()


def ray_tri(orig: Vec, dirv: Vec, a: Vec, b: Vec, c: Vec):
    """Möller-Trumbore，返回 t 或 None。"""
    e1 = b - a
    e2 = c - a
    p = dirv.cross(e2)
    det = e1.dot(p)
    if abs(det) < 1e-9:
        return None
    inv = 1.0 / det
    tvec = orig - a
    u = tvec.dot(p) * inv
    if u < -1e-6 or u > 1.0 + 1e-6:
        return None
    q = tvec.cross(e1)
    v = dirv.dot(q) * inv
    if v < -1e-6 or u + v > 1.0 + 1e-6:
        return None
    t = e2.dot(q) * inv
    return t if t > 0.01 else None


def pixel_dir(px: float, py: float) -> Vec:
    ndc_x = px / W * 2.0 - 1.0
    ndc_y = 1.0 - py / H * 2.0
    vfov = 2.0 * math.atan(math.tan(HFOV / 2.0) * H / W)
    forward = Vec(
        math.cos(PITCH) * math.cos(YAW),
        math.cos(PITCH) * math.sin(YAW),
        -math.sin(PITCH),
    )
    right = Vec(math.sin(YAW), -math.cos(YAW), 0.0)
    up = right.cross(forward).norm()
    return norm(forward + right * (math.tan(HFOV / 2.0) * ndc_x)
                + up * (math.tan(vfov / 2.0) * ndc_y))


def main() -> None:
    px = float(sys.argv[1]) if len(sys.argv) > 1 else 500.0
    py = float(sys.argv[2]) if len(sys.argv) > 2 else 100.0
    dirv = pixel_dir(px, py)
    m = bsp.BSP(BSP_PATH)
    hits = []
    for fi, face in enumerate(m.faces):
        mat = face.texinfo._info.mat
        if "toolsskybox" in mat.lower() or "nodraw" in mat.lower():
            continue
        verts = [edge.a for edge in face.edges]
        if len(verts) < 3:
            continue
        for i in range(1, len(verts) - 1):
            t = ray_tri(CAM, dirv, verts[0], verts[i], verts[i + 1])
            if t is not None:
                p = CAM + dirv * t
                hits.append((t, fi, mat, p, face.plane.normal))
                break
    hits.sort(key=lambda x: x[0])
    print(f"ray dir={dirv} pixel=({px},{py})")
    for t, fi, mat, p, n in hits[:12]:
        print(f"t={t:8.2f} face={fi:6d} mat={mat:38s} hit=({p.x:.1f},{p.y:.1f},{p.z:.1f}) n=({n.x:.2f},{n.y:.2f},{n.z:.2f})")


if __name__ == "__main__":
    main()
