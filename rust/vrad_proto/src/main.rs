// tool 原型：Rust 版 vrad 直射光/遮挡吞吐测试（不写 BSP，只测“每帧要打多少条太阳射线、能打多快”）
//
// 目的：回答“Rust 重构 vrad 能不能快 5 倍”。先把 vrad 里最重的那部分——
// 对每个 lightmap 采样点沿太阳方向做一次遮挡测试——用 Rust 多线程实现，
// 在真实 BSP 上量出 rays/s，再和 Valve vrad 的整图耗时对比。
//
// 约束：只用 std，不依赖 crates（本机 cargo 走代理拉不到 crates.io）。
// 解析范围：L4D2 BSP v21 的 lump 表（偏移 12 起，每项 16 字节），
// 取 VERTEXES/EDGES/SURFEDGES/FACES/TEXINFO 五块，够还原世界面三角形。
//
// 用法：
//   cargo run --release -- <bsp路径> [--samples N] [--threads N]
// 输出：解析耗时、三角形数、BVH 构建耗时、lightmap 采样点数、射线数、rays/s、总耗时。

use std::env;
use std::fs;
use std::time::Instant;

const LUMP_TABLE_OFFSET: usize = 12;
const LUMP_VERTEXES: usize = 3;
const LUMP_TEXINFO: usize = 6;
const LUMP_FACES: usize = 7;
const LUMP_EDGES: usize = 12;
const LUMP_SURFEDGES: usize = 13;

#[derive(Clone, Copy)]
struct Vec3 {
    x: f32,
    y: f32,
    z: f32,
}

impl Vec3 {
    fn new(x: f32, y: f32, z: f32) -> Self { Self { x, y, z } }
    fn sub(self, o: Self) -> Self { Self::new(self.x - o.x, self.y - o.y, self.z - o.z) }
    fn add(self, o: Self) -> Self { Self::new(self.x + o.x, self.y + o.y, self.z + o.z) }
    fn mul(self, s: f32) -> Self { Self::new(self.x * s, self.y * s, self.z * s) }
    fn dot(self, o: Self) -> f32 { self.x * o.x + self.y * o.y + self.z * o.z }
    fn cross(self, o: Self) -> Self {
        Self::new(
            self.y * o.z - self.z * o.y,
            self.z * o.x - self.x * o.z,
            self.x * o.y - self.y * o.x,
        )
    }
    fn length(self) -> f32 { self.dot(self).sqrt() }
    fn normalize(self) -> Self {
        let l = self.length();
        if l <= 1e-9 { Self::new(0.0, 0.0, 0.0) } else { self.mul(1.0 / l) }
    }
}

#[derive(Clone, Copy)]
struct Tri {
    a: Vec3,
    b: Vec3,
    c: Vec3,
    // 预计算 AABB，建树时反复用，省得每次重算
    min: Vec3,
    max: Vec3,
}

impl Tri {
    fn new(a: Vec3, b: Vec3, c: Vec3) -> Self {
        let min = Vec3::new(a.x.min(b.x).min(c.x), a.y.min(b.y).min(c.y), a.z.min(b.z).min(c.z));
        let max = Vec3::new(a.x.max(b.x).max(c.x), a.y.max(b.y).max(c.y), a.z.max(b.z).max(c.z));
        Self { a, b, c, min, max }
    }
    fn centroid(&self) -> Vec3 {
        Vec3::new(
            (self.a.x + self.b.x + self.c.x) / 3.0,
            (self.a.y + self.b.y + self.c.y) / 3.0,
            (self.a.z + self.b.z + self.c.z) / 3.0,
        )
    }
    fn area(&self) -> f32 {
        (self.b.sub(self.a).cross(self.c.sub(self.a)).length()) * 0.5
    }
    // Möller–Trumbore，返回是否在 [0, tmax] 内命中；只做 any-hit，不求最近
    fn hit(&self, origin: Vec3, dir: Vec3, tmax: f32) -> bool {
        let e1 = self.b.sub(self.a);
        let e2 = self.c.sub(self.a);
        let p = dir.cross(e2);
        let det = e1.dot(p);
        if det.abs() < 1e-8 { return false; }
        let inv = 1.0 / det;
        let t = origin.sub(self.a);
        let u = t.dot(p) * inv;
        if !(0.0..=1.0).contains(&u) { return false; }
        let q = t.cross(e1);
        let v = dir.dot(q) * inv;
        if v < 0.0 || u + v > 1.0 { return false; }
        let dist = e2.dot(q) * inv;
        dist > 1e-4 && dist < tmax
    }
}

struct BvhNode {
    min: Vec3,
    max: Vec3,
    // count>0 为叶子，start/count 指向 tri_indices；否则 left/right 为子节点下标
    left: u32,
    right: u32,
    start: u32,
    count: u32,
}

struct Bvh {
    nodes: Vec<BvhNode>,
    indices: Vec<u32>,
    tris: Vec<Tri>,
}

impl Bvh {
    fn build(tris: Vec<Tri>) -> Self {
        let mut indices: Vec<u32> = (0..tris.len() as u32).collect();
        let n = indices.len();
        let mut nodes = Vec::with_capacity(tris.len() * 2);
        let mut bvh = Self { nodes: Vec::new(), indices: Vec::new(), tris };
        bvh.build_rec(&mut indices, 0, n, &mut nodes);
        bvh.indices = indices;
        bvh.nodes = nodes;
        bvh
    }

    fn build_rec(&mut self, indices: &mut [u32], start: usize, end: usize, nodes: &mut Vec<BvhNode>) -> u32 {
        let mut min = Vec3::new(f32::INFINITY, f32::INFINITY, f32::INFINITY);
        let mut max = Vec3::new(f32::NEG_INFINITY, f32::NEG_INFINITY, f32::NEG_INFINITY);
        for &i in &indices[start..end] {
            let t = &self.tris[i as usize];
            min.x = min.x.min(t.min.x); min.y = min.y.min(t.min.y); min.z = min.z.min(t.min.z);
            max.x = max.x.max(t.max.x); max.y = max.y.max(t.max.y); max.z = max.z.max(t.max.z);
        }
        let node_idx = nodes.len() as u32;
        nodes.push(BvhNode { min, max, left: 0, right: 0, start: start as u32, count: (end - start) as u32 });
        let count = end - start;
        if count <= 8 {
            return node_idx;
        }
        // 最长轴中位数切分：比 SAH 简单，构建快；原型只关心射线吞吐
        let ext = Vec3::new(max.x - min.x, max.y - min.y, max.z - min.z);
        let axis = if ext.x >= ext.y && ext.x >= ext.z { 0 } else if ext.y >= ext.z { 1 } else { 2 };
        indices[start..end].sort_unstable_by(|&a, &b| {
            let ca = self.tris[a as usize].centroid();
            let cb = self.tris[b as usize].centroid();
            let va = [ca.x, ca.y, ca.z][axis];
            let vb = [cb.x, cb.y, cb.z][axis];
            va.partial_cmp(&vb).unwrap_or(std::cmp::Ordering::Equal)
        });
        let mid = start + count / 2;
        let left = self.build_rec(indices, start, mid, nodes);
        let right = self.build_rec(indices, mid, end, nodes);
        nodes[node_idx as usize].left = left;
        nodes[node_idx as usize].right = right;
        nodes[node_idx as usize].count = 0;
        node_idx
    }

    fn any_hit(&self, origin: Vec3, dir: Vec3, tmax: f32) -> bool {
        // 固定深度栈：中位数切分深度远小于 64
        let mut stack = [0u32; 64];
        let mut sp = 0usize;
        stack[sp] = 0; sp += 1;
        while sp > 0 {
            sp -= 1;
            let ni = stack[sp] as usize;
            let n = &self.nodes[ni];
            if !ray_aabb(origin, dir, n.min, n.max, tmax) { continue; }
            if n.count > 0 {
                for k in n.start..(n.start + n.count) {
                    let t = &self.tris[self.indices[k as usize] as usize];
                    if t.hit(origin, dir, tmax) { return true; }
                }
            } else if sp + 2 <= stack.len() {
                stack[sp] = n.left; sp += 1;
                stack[sp] = n.right; sp += 1;
            }
        }
        false
    }
}

fn ray_aabb(o: Vec3, d: Vec3, min: Vec3, max: Vec3, tmax: f32) -> bool {
    let mut t0 = 0.0f32;
    let mut t1 = tmax;
    for axis in 0..3 {
        let oo = [o.x, o.y, o.z][axis];
        let dd = [d.x, d.y, d.z][axis];
        let mn = [min.x, min.y, min.z][axis];
        let mx = [max.x, max.y, max.z][axis];
        if dd.abs() < 1e-9 {
            if oo < mn || oo > mx { return false; }
        } else {
            let inv = 1.0 / dd;
            let mut ta = (mn - oo) * inv;
            let mut tb = (mx - oo) * inv;
            if ta > tb { std::mem::swap(&mut ta, &mut tb); }
            t0 = t0.max(ta);
            t1 = t1.min(tb);
            if t0 > t1 { return false; }
        }
    }
    true
}

fn read_u16(b: &[u8], off: usize) -> u16 { u16::from_le_bytes([b[off], b[off + 1]]) }
fn read_i16(b: &[u8], off: usize) -> i16 { i16::from_le_bytes([b[off], b[off + 1]]) }
fn read_u32(b: &[u8], off: usize) -> u32 { u32::from_le_bytes([b[off], b[off + 1], b[off + 2], b[off + 3]]) }
fn read_i32(b: &[u8], off: usize) -> i32 { i32::from_le_bytes([b[off], b[off + 1], b[off + 2], b[off + 3]]) }
fn read_f32(b: &[u8], off: usize) -> f32 { f32::from_bits(read_u32(b, off)) }

fn lump(buf: &[u8], idx: usize) -> (usize, usize) {
    let e = LUMP_TABLE_OFFSET + idx * 16;
    (read_u32(buf, e) as usize, read_u32(buf, e + 4) as usize)
}

// 统计每个面的 lightmap 尺寸（dface 偏移 36/40 两个 i32），返回总采样点数与有效面数
fn count_lightmap_samples(buf: &[u8]) -> (u64, u64) {
    let (off, len) = lump(buf, LUMP_FACES);
    let mut samples = 0u64;
    let mut faces = 0u64;
    let count = len / 56;
    for i in 0..count {
        let p = off + i * 56;
        let lightofs = read_i32(buf, p + 20);
        if lightofs < 0 { continue; }
        let w = read_i32(buf, p + 36).max(0) as u64;
        let h = read_i32(buf, p + 40).max(0) as u64;
        if w == 0 || h == 0 { continue; }
        samples += w * h;
        faces += 1;
    }
    (samples, faces)
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 {
        eprintln!("用法：cargo run --release -- <bsp路径> [--samples N] [--threads N]");
        std::process::exit(2);
    }
    let path = &args[1];
    let mut max_samples: u64 = u64::MAX;
    let mut threads = std::thread::available_parallelism().map(|n| n.get()).unwrap_or(4);
    let mut i = 2;
    while i + 1 < args.len() {
        if args[i] == "--samples" { max_samples = args[i + 1].parse().unwrap_or(u64::MAX); }
        if args[i] == "--threads" { threads = args[i + 1].parse().unwrap_or(threads); }
        i += 2;
    }

    let t0 = Instant::now();
    let buf = fs::read(path).expect("读 BSP 失败");
    if &buf[0..4] != b"VBSP" { panic!("不是 VBSP 文件"); }
    let version = read_u32(&buf, 4);
    println!("文件：{}  版本：v{}  大小：{:.1} MB", path, version, buf.len() as f64 / 1e6);

    let (voff, vlen) = lump(&buf, LUMP_VERTEXES);
    let (eoff, elen) = lump(&buf, LUMP_EDGES);
    let (soff, _slen) = lump(&buf, LUMP_SURFEDGES);
    let (foff, flen) = lump(&buf, LUMP_FACES);
    let (toff, tlen) = lump(&buf, LUMP_TEXINFO);
    let verts: Vec<Vec3> = (0..vlen / 12)
        .map(|k| Vec3::new(read_f32(&buf, voff + k * 12), read_f32(&buf, voff + k * 12 + 4), read_f32(&buf, voff + k * 12 + 8)))
        .collect();
    let edge_count = elen / 4;
    let face_count = flen / 56;
    let texinfo_count = tlen / 72;
    println!("顶点 {}  边 {}  面 {}  texinfo {}", verts.len(), edge_count, face_count, texinfo_count);

    // 先把天空面筛掉：太阳射线打到天空应当算“可见”，不能当遮挡物
    let mut sky_texinfo = vec![false; texinfo_count];
    for t in 0..texinfo_count {
        let flags = read_i32(&buf, toff + t * 72 + 64);
        sky_texinfo[t] = (flags & 0x0004) != 0; // SURF_SKY
    }

    let mut tris: Vec<Tri> = Vec::new();
    let mut face_tris: Vec<(usize, usize)> = Vec::with_capacity(face_count); // (tri 起, 数量)
    for f in 0..face_count {
        let p = foff + f * 56;
        let firstedge = read_i32(&buf, p + 4);
        let numedges = read_i16(&buf, p + 8);
        let texinfo = read_i16(&buf, p + 10);
        let lightofs = read_i32(&buf, p + 20);
        let before = tris.len();
        if numedges >= 3 && lightofs >= 0 && !(texinfo >= 0 && (texinfo as usize) < texinfo_count && sky_texinfo[texinfo as usize]) {
            let mut poly: Vec<Vec3> = Vec::with_capacity(numedges as usize);
            for k in 0..numedges as i32 {
                let se = read_i32(&buf, soff + (firstedge + k) as usize * 4);
                let ei = se.unsigned_abs() as usize;
                if ei >= edge_count { poly.clear(); break; }
                let (a, b) = (read_u16(&buf, eoff + ei * 4) as usize, read_u16(&buf, eoff + ei * 4 + 2) as usize);
                if a >= verts.len() || b >= verts.len() { poly.clear(); break; }
                let v = if se >= 0 { verts[a] } else { verts[b] };
                poly.push(v);
            }
            for k in 1..poly.len().saturating_sub(1) {
                let t = Tri::new(poly[0], poly[k], poly[k + 1]);
                if t.area() > 1e-4 { tris.push(t); }
            }
        }
        face_tris.push((before, tris.len() - before));
    }
    println!("世界三角形 {}（已剔除天空面）  解析耗时 {:.1} ms", tris.len(), t0.elapsed().as_secs_f64() * 1000.0);

    let tb = Instant::now();
    let bvh = Bvh::build(tris);
    println!("BVH 节点 {}  构建耗时 {:.1} ms", bvh.nodes.len(), tb.elapsed().as_secs_f64() * 1000.0);

    let (samples, lit_faces) = count_lightmap_samples(&buf);
    println!("lightmap 采样点 {}（有效面 {}）", samples, lit_faces);

    // 生成采样点：每个面按 lightmap 尺寸取点，面内按三角形面积加权；不追求与 vrad 逐点一致，
    // 只保证“点数、面内分布、遮挡关系”接近，用来量射线吞吐。
    let target = samples.min(max_samples) as usize;
    let mut points: Vec<(Vec3, Vec3)> = Vec::with_capacity(target); // (位置, 面法线)
    let mut seed: u64 = 0x9E3779B97F4A7C15;
    let mut next_rand = || {
        seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        ((seed >> 33) as f64 / (1u64 << 31) as f64) as f32
    };
    for f in 0..face_count {
        let p = foff + f * 56;
        let lightofs = read_i32(&buf, p + 20);
        let w = read_i32(&buf, p + 36).max(0) as usize;
        let h = read_i32(&buf, p + 40).max(0) as usize;
        if lightofs < 0 || w == 0 || h == 0 { continue; }
        let (start, n) = face_tris[f];
        if n == 0 { continue; }
        let want = w * h;
        let total_area: f32 = bvh.tris[start..(start + n)].iter().map(|t| t.area()).sum();
        if total_area <= 1e-6 { continue; }
        for _ in 0..want {
            if points.len() >= target { break; }
            // 按面积抽三角形：朴素前缀和，面内三角形少，开销可忽略
            let mut pick = next_rand() * total_area;
            let mut ti = start;
            for k in start..(start + n) {
                pick -= bvh.tris[k].area();
                ti = k;
                if pick <= 0.0 { break; }
            }
            let t = &bvh.tris[ti];
            let mut u = next_rand();
            let mut v = next_rand();
            if u + v > 1.0 { u = 1.0 - u; v = 1.0 - v; }
            let p = t.a.add(t.b.sub(t.a).mul(u)).add(t.c.sub(t.a).mul(v));
            let nrm = t.b.sub(t.a).cross(t.c.sub(t.a)).normalize();
            points.push((p, nrm));
        }
        if points.len() >= target { break; }
    }
    println!("实际生成采样点 {}", points.len());

    // 太阳方向：模拟 light_environment 的俯角 30°、朝向 135°；具体角度不影响吞吐测试
    let dir = Vec3::new(-0.5, 0.6, -0.62).normalize();
    let t_ray = Instant::now();
    let chunk = points.len().div_ceil(threads.max(1));
    let mut hit_total = 0usize;
    std::thread::scope(|s| {
        let mut handles = Vec::new();
        for c in points.chunks(chunk.max(1)) {
            let bvh_ref = &bvh;
            handles.push(s.spawn(move || {
                let mut hits = 0usize;
                for &(p, nrm) in c {
                    // 沿法线朝太阳方向抬 0.5 单位，避开自身三角面的自交
                    let o = if nrm.dot(dir) > 0.0 { p.add(nrm.mul(0.5)) } else { p.add(dir.mul(0.5)) };
                    if bvh_ref.any_hit(o, dir, 1.0e9) { hits += 1; }
                }
                hits
            }));
        }
        for h in handles { hit_total += h.join().unwrap(); }
    });
    let ray_s = t_ray.elapsed().as_secs_f64();
    println!(
        "射线 {} 条，被挡 {} 条（{:.1}%），耗时 {:.3} s，吞吐 {:.1} M rays/s（{} 线程）",
        points.len(), hit_total,
        if points.is_empty() { 0.0 } else { hit_total as f64 * 100.0 / points.len() as f64 },
        ray_s, if ray_s > 0.0 { points.len() as f64 / ray_s / 1e6 } else { 0.0 }, threads
    );
}
