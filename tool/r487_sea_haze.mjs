// r487_sea_haze.mjs —— 海天雾带贴图 + 材质（R487「海天线硬切」专用）
//
// 要解决的问题（R486/R487 实拍像素采样）：
//   S2 机位海天线在 y≈502 处，从天空 (196,178,149) 三像素内直落到水面 (73,120,126)，
//   亮度差 70~120 级、没有过渡。真实海面在 2~4 km 外看，天和海会在一条「雾带」里
//   收敛到同一个中间灰（水气 + 大气散射），而不是刀切。
//
// 做法：不指望 Water 着色器（R485/R486 已证明它没有 Fresnel、水雾也没有距离梯度），
//   改在几何层补一条「竖向渐变墙」：半透明 UnlitGeneric 面片，贴图自下而上 alpha 递减。
//   墙放在 ±3600（水面铺到 ±4000，所以这面墙正好挡在「最远那一圈水 + 水上方天空」之间），
//   于是同一块半透明面片既给远水上了雾色、也给天空底部上了雾色，两边一起收敛。
//
// 贴图规格：8×256，BGRA8888（需要 alpha，见 lib/vtf.mjs 的 buildVtfRGBA）。
//   U 方向恒定（横向无变化），V 方向就是雾带的浓度梯度。
import { writeFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { buildVtfDXT5, validateVtfDXT5 } from "./lib/vtf.mjs";

const W = 64, H = 256;

// 雾色：取「水色与天色的中间偏灰」——(110,135,140) 是 S2 采样里远水 (73,120,126)
// 与天空底部 (149,146,129) 的中值附近，再略微压低饱和，避免雾带泛青。
const FOG_R = 112, FOG_G = 133, FOG_B = 138;

// alpha 曲线：v=1 在雾带顶部（0），v=0 在底部（最浓）。
const TOP_ALPHA = 0.0;
const BOTTOM_ALPHA = 0.62;
const GAMMA = 1.35; // >1 表示「顶部衰减更快」，雾带主要压在靠近海面的那几度

const buf = buildVtfDXT5(W, H, (u, v) => {
  // v=0 是贴图顶部、v=1 是底部（buildVtfDXT5 内部再翻转成 VTF 的自下而上行序）
  // 【方向修正】第一版写成 t = 1 - v，实拍发现雾带浓的一头跑到墙顶（S2 里 y=470~515 一条灰带），
  //   说明「V=0 落在墙底」这一假设是反的；改成 t = v，浓端回到水线。
  const t = v;                            // t=1 → 顶部（稀），t=0 → 底部（浓）
  const a = BOTTOM_ALPHA * Math.pow(1 - t, GAMMA);
  return [FOG_R, FOG_G, FOG_B, Math.round(Math.max(0, Math.min(1, a)) * 255)];
}, { srgb: true });

const chk = validateVtfDXT5(buf, W, H);
if (!chk.ok) throw new Error("VTF 自检失败：" + chk.why);

// 材质：UnlitGeneric + $translucent（用贴图 alpha），不受光照也不吃 lightmap，
// 因此在海面上永远是我们算好的雾色，不会被 vrad 的冷暖光带跑。
const VMT = `// 【R487】海天雾带：半透明渐变面片专用材质，由 tool/r487_sea_haze.mjs 生成
// 关键点：$translucent 用贴图 alpha（贴图是 DXT5，alpha 存在独立 alpha block 里）；
//   $nocull 让内外两面都画；$ignorez 0 保持透视剔除正常。
//   注意：不要加 "$model" "1"——那是模型/VGUI 面板用的键，加了会把材质往 vgui 分支带。
"UnlitGeneric"
{
	"$basetexture"		"coord2map/sea_haze"
	"$translucent"		"1"
	"$nocull"		"1"
	"$vertexcolor"		"0"
	"$vertexalpha"		"0"
	"$ignorez"		"0"
}
`;

const GAME = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2";
const OUTS = [
  `${GAME}/left4dead2/materials/coord2map`,
  "C:/Users/<user>/Documents/agent-workspace/default-workspace/tool/generated/materials/coord2map",
];

for (const dir of OUTS) {
  mkdirSync(dir, { recursive: true });
  writeFileSync(join(dir, "sea_haze.vtf"), buf);
  writeFileSync(join(dir, "sea_haze.vmt"), VMT, "utf8");
  console.log(`[sea_haze] ${dir}  vtf=${buf.length} B  vmt=${VMT.length} B`);
}

// 采样自检：把顶部/中部/底部三段的 alpha 打出来，方便在报告里引用
const at = (t) => Math.round(BOTTOM_ALPHA * Math.pow(1 - t, GAMMA) * 255);
console.log(`[sea_haze] alpha  底部=${at(0)}  半高=${at(0.5)}  顶部=${at(1)}  (0-255)`);
