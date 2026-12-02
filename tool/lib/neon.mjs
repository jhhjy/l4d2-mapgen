// tool/lib/neon.mjs —— 霓虹招牌材质（VMT 代理，凯凯V2 P0-2）
//
// 思路：招牌用"自发光 + VMT 代理"做呼吸/闪烁，零实体开销（不需要 map logic）。
//
// 说明：真正装进游戏的 VMT 里用到的代理，必须确认 L4D2 引擎里存在。这里只使用
// Source 全系都有的核心代理 "Sine"（HL2/CS:S/TF2/L4D2 均可用），用不同周期/幅度
// 做出三种观感；GaussNoise / Clamp+LessEqual 组合在 L4D2 上无法离线验证，暂不冒险写入
// （详见回报说明），后续可在游戏内用 mat_reloadmaterial 验证后再补。

/** @typedef {{file: string, name: string, kind: string, vmt: string}} NeonMaterial */

const BASE = "coord2map/shopfront"; // 已由 gen-textures 生成的卷帘门贴图，任何情况下都存在

function vmt({ sinePeriod, sineMin, sineMax, tint = "[1 1 1]" }) {
  return `"LightmappedGeneric"
{
	"$basetexture" "${BASE}"
	"$selfillum" "1"
	"$color" "${tint}"
	"$color2" "${tint}"
	"$surfaceprop" "glass"
	"Proxies"
	{
		"Sine"
		{
			"resultVar" "$color2"
			"sinePeriod" "${sinePeriod}"
			"sineMin" "${sineMin}"
			"sineMax" "${sineMax}"
		}
	}
}
`;
}

/** 三种霓虹观感：呼吸灯 / 持续闪烁 / 慢脉冲 */
export const NEON_MATERIALS /** @type {NeonMaterial[]} */ = [
  {
    file: "neon_breath.vmt",
    name: "coord2map/neon_breath",
    kind: "breath",
    vmt: vmt({ sinePeriod: 3, sineMin: 0.35, sineMax: 1 }),
  },
  {
    file: "neon_flicker.vmt",
    name: "coord2map/neon_flicker",
    kind: "flicker",
    vmt: vmt({ sinePeriod: 0.22, sineMin: 0.05, sineMax: 1 }),
  },
  {
    file: "neon_pulse.vmt",
    name: "coord2map/neon_pulse",
    kind: "pulse",
    vmt: vmt({ sinePeriod: 1.1, sineMin: 0.15, sineMax: 1, tint: "[0.55 1 0.75]" }),
  },
  {
    // 【修正 103】亮灯窗：夜里要有"住户开灯"的暖白窗。
    // 用 UnlitGeneric 保证不吃 lightmap、恒定自发光，否则夜里还是一块暗玻璃。
    file: "window_lit.vmt",
    name: "coord2map/window_lit",
    kind: "lit",
    vmt: `"UnlitGeneric"
{
	"$basetexture" "tile/yellow02"
	"$color" "[1.35 1.12 0.72]"
	"$color2" "[1.35 1.12 0.72]"
	"$surfaceprop" "glass"
	"$nocull" "0"
}
`,
  },
];

export const neonMaterialNames = NEON_MATERIALS.map((m) => m.name);
