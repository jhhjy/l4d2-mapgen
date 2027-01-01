// tool/lib/mechanisms.mjs —— R656 机关与可玩性层（VScript 模板）
//
// 设计依据（官方源码 / 官方脚本学习结论，详见 reports/r656_gameplay_mechanisms.md）：
//   1) 官方救援关用「阶段推进 + 明确提示 + 有限波次 + 事件后奖励」组织玩法；
//   2) 官方导演实体 info_director 提供输入 ForcePanicEvent（必定放行），
//      比旧代码里不存在的 console 命令 director_force_panic 更可靠；
//   3) 机关必须有有限状态机、超时/离开复位、永久奖励只发一次与无阻断路径，
//      才能同时满足可玩性与防软锁要求。
//
// 本模块只生成 scripts/vscripts/gameplay_mech.nut 文本；同一类型（cruise / skyisle）
// 三关必须写入完全相同的脚本字节，以满足打包 staging 的同名冲突校验。
// 全部代码与注释使用中文；玩家提示统一走 point_servercommand 的 say 命令与警报音效。

/**
 * 生成邮轮（cruise c1-c3）「中央走廊应急信标守点」VScript。
 *
 * 机制链：
 *   进入二层中央走廊信标区 → 警铃 + 震屏 + 提示 → 16 秒守点，
 *   第 1/8 秒各触发一次 ForcePanicEvent 施压 → 守满后 ForceSpawn 奖励箱，
 *   奖励只能拿一次（DONE）；离开信标区 6 秒则暂停并复位（8 秒冷却后可重试），
 *   不增加任何阻挡几何，主路径与 NAV 不受影响。
 * 三关脚本使用同一坐标（Z_D1=208 中央走廊中心 0,0），故可逐字节共用。
 *
 * @returns {string} UTF-8 Squirrel 源码
 */
export function cruiseMechanismNut() {
  return `// gameplay_mech.nut —— R656 邮轮机关层：中央走廊「应急信标守点」
// 三关共用逐字节同一份脚本；所有坐标与时间常量固定，不依赖关卡名。
// 机制：进入信标区 -> 16 秒守点 + 两波 ForcePanicEvent -> 奖励箱（仅一次）。
// 【R721】奖励自证改基线差值（READY 帧采样 R656_BASE_REWARD），并补 0.5s 安全稳定窗。
// 反软锁：离开 6 秒暂停并复位（8 秒冷却），可无限重试；全程不生成阻挡几何。

// ---- 固定参数（与 gen_cruise.mjs 中 VMF 实体坐标保持一致）----
R656_CX <- 0.0;
R656_CY <- 0.0;
R656_FLOOR_Z <- 208.0;      // 二层甲板面；玩家原点在脚底上方约 36u
R656_BOX_X <- 120.0;        // 中央走廊纵向半宽
R656_BOX_Y <- 72.0;         // 走廊横向半宽（略放 8u 容错）
R656_BOX_Z <- 60.0;         // 只认二层，避免上下层误触
R656_HOLD_NEED <- 16.0;     // 守点总时长（秒）
R656_LEAVE_RESET <- 6.0;    // 连续离开多少秒判定失败复位
R656_RETRY_CD <- 8.0;       // 复位后的冷却时间
R656_REWARD_RADIUS <- 120.0;
R656_SAFE_SETTLE <- 0.5;    // 【R721】全员离开 0x40 后连续安全 0.5s 再放波（与四静态守点脚本统一）

// ---- 运行时状态 ----
R656_READY <- false;
R656_STATE <- "IDLE";       // IDLE / ACTIVE / DONE
R656_LAST <- 0.0;
R656_HOLD <- 0.0;
R656_OUTSIDE_SINCE <- -1.0;
R656_RETRY_AT <- 0.0;
R656_WAVES <- 0;
R656_LAST_WAVE_AT <- -100.0; // 上一波实际发出时刻，用于错开导演 3 秒节流
R656_SAFE_SINCE <- -1.0;     // 【R721】当前连续安全起始时刻（-1=不满足 0.5s 稳定窗）
R656_BASE_REWARD <- 0;       // 【R721】READY 帧奖励半径内既有可拾取物基线，用于 delta 自证
R656_WAVE1_CHECK <- -1.0;
R656_WAVE2_CHECK <- -1.0;
R656_VERIFY_AT <- -1.0;
R656_VERIFY_DONE <- false;
R656_RESET_COUNT <- 0;

// 【R720/R721 统一幸存者过滤】本机 L4D2 的 player 实体不暴露 GetTeam()（R719 探针 diag team=-999），
// 且特感/Tank 与幸存者共用 player 类名；这里以源码已绑定的 IsSurvivor() 为主口径，
// 仅在接口异常时退回 GetTeam()==2，两者都不可用时保守按幸存者处理，避免误过滤真实玩家。
R720_FALLBACK_WARNED <- false;   // 【R721】survivor_filter_fallback 诊断日志只打印一次
function R720_IsLiveSurvivor(p)
{
	local hp = 100;
	try { hp = p.GetHealth(); } catch (eHp) { hp = 100; }
	if (hp <= 0) return false;
	local gotSv = false;
	local sv = true;
	try { sv = p.IsSurvivor(); gotSv = true; } catch (eSv) { gotSv = false; }
	if (gotSv) return sv ? true : false;
	// 【R721】IsSurvivor 接口不可用时只首次写诊断日志，既不刷屏，也不静默走 GetTeam 兜底
	if (!R720_FALLBACK_WARNED)
	{
		R720_FALLBACK_WARNED = true;
		printl("[R720][WARN] survivor_filter_fallback using GetTeam==2");
	}
	local team = 2;
	try { team = p.GetTeam(); } catch (eTeam) { team = 2; }
	return team == 2;
}

// 通过 point_servercommand 发送服务器提示；EntFire 必须正好 5 个参数
function R656_CruiseSay(text)
{
	EntFire("cruise_mech_cmd", "Command", "say " + text, 0, null);
}

// 切换信标颜色：不能走 ColorRedValue 等输入。
// 源码证据（sprite.h L165 / baseentity.h L2618-2621）：Color*Value -> SetColor -> SetRenderColor
// -> m_clrRender.Init(r,g,b) 会把 alpha 一并清零，精灵随即完全透明（R656 实机排查根因）。
// 这里直接把 m_clrRender 写成 RGBA 小端打包整型（r + g*256 + b*65536 + 255*16777216），
// 因为 255<<24 超过有符号 int32，改用等价的 -16777216 偏移，确保 alpha 恒为 255。
// 【R694 安全加固】把颜色通道值限制在 0..255：R693 学习线复核位打包公式
// r+g*256+b*65536-16777216 仅对 0..255 整数恒正确；越界值如 256 会进位串色，
// 甚至让 alpha 变成 0 使精灵完全隐身。Squirrel 侧无隐式 clamp，必须在写 NetProps 前显式截断。
function R656_ClampByte(v)
{
	local n = v;
	if (n < 0) n = 0;
	if (n > 255) n = 255;
	return n;
}

function R656_SetSpriteRGBA(entName, r, g, b)
{
	local cr = R656_ClampByte(r);
	local cg = R656_ClampByte(g);
	local cb = R656_ClampByte(b);
	local packed = cr + cg * 256 + cb * 65536 - 16777216;
	local e = Entities.FindByName(null, entName);
	if (e != null)
	{
		NetProps.SetPropInt(e, "m_clrRender", packed);
		// 实测 br(m_nBrightness)=0：CSprite::Spawn 里 SetBrightness(GetRenderAlpha()) 取到 0，
		// 客户端 DrawModel 用 brightness*instance.m_nAlpha 算最终 alpha，亮度为 0 同样不可见；
		// 这里把 m_nBrightness 也显式写回 255，与 RGBA 的 alpha 双保险。
		NetProps.SetPropInt(e, "m_nBrightness", 255);
	}
	else
	{
		// 兜底：实体未找到时仍按旧输入路径改色（不中断机关状态机），同样使用已 clamp 的通道值
		EntFire(entName, "ColorRedValue", cr.tostring(), 0, null);
		EntFire(entName, "ColorGreenValue", cg.tostring(), 0, null);
		EntFire(entName, "ColorBlueValue", cb.tostring(), 0, null);
	}
}

// 切换邮轮中央走廊信标灯颜色（r/g/b 为 0..255 整数）
function R656_CruiseBeacon(r, g, b)
{
	R656_SetSpriteRGBA("cruise_mech_beacon", r, g, b);
}

// 返回信标区内的任意一名存活玩家；无则返回 null
function R656_CruisePlayerInZone()
{
	local p = null;
	local z0 = R656_FLOOR_Z + 36.0;
	while ((p = Entities.FindByClassname(p, "player")) != null)
	{
		// 【R720】守点/复位只认存活幸存者，排除共用 player 类名的特感/Tank
		if (!R720_IsLiveSurvivor(p)) continue;
		local o = p.GetOrigin();
		if (o.x >= R656_CX - R656_BOX_X && o.x <= R656_CX + R656_BOX_X
			&& o.y >= R656_CY - R656_BOX_Y && o.y <= R656_CY + R656_BOX_Y
			&& o.z >= z0 - R656_BOX_Z && o.z <= z0 + R656_BOX_Z)
		{
			return p;
		}
	}
	return null;
}

// 【R718 精确安全闸 / R720 85 盒精确表】R718 只读学习线发现：旧版「x>=600」半平面闸在 c3 会漏掉 20 个 0x40 区
// （引擎给整个 NAV 区上色，199 个 FINALE 区实际 x 范围 -425..2075，最近漏网区距守点中心仅 270u）。
// R720 按 R719 学习线复核结果把 81 盒换成 85 盒：5u 网格 345754 点校验 0 漏 0 多，面积 8,530,000 对账相等。
// 每项 [x0,x1,y0,y1,zlo,zhi]；o.z 直接取玩家原点（站立时等于 NAV 地面 z，向上 72u 覆盖跳跃、向下 24u 覆盖台阶），
// 玩家落入任一盒即视为在 FINALE 危险区。
R656_FINALE_BOXES <- [
	[-425, 2075, -500, 750, 0.031, 0.031],
	[550, 2075, -625, -500, 0.031, 0.031],
	[575, 1350, -650, -625, 0.031, 0.031],
	[575, 2075, -725, -650, 0.031, 0.031],
	[1375, 2075, -650, -625, 0.031, 0.031],
	[225, 1850, 150, 750, 208.031, 208.031],
	[450, 1025, -700, -650, 208.031, 208.031],
	[450, 1825, -725, -700, 208.031, 208.031],
	[450, 1825, -650, -150, 208.031, 208.031],
	[825, 925, -75, -25, 208.031, 208.031],
	[825, 1775, -25, 50, 208.031, 208.031],
	[825, 1825, -150, -75, 208.031, 208.031],
	[825, 1850, 100, 150, 208.031, 208.031],
	[1050, 1825, -700, -650, 208.031, 208.031],
	[1225, 1325, 50, 100, 208.031, 208.031],
	[575, 625, 100, 125, 304.031, 368.031],
	[575, 675, -125, -75, 304.031, 368.031],
	[575, 675, -25, 50, 304.031, 368.031],
	[625, 675, 100, 125, 336.031, 368.031],
	[675, 775, -125, -75, 368.031, 416.031],
	[675, 775, -25, 50, 368.031, 416.031],
	[675, 775, 100, 125, 368.031, 416.031],
	[750, 775, -50, -25, 400.031, 416.031],
	[750, 775, 75, 100, 400.031, 416.031],
	[-25, 1825, 325, 750, 416.031, 432.031],
	[375, 1100, -575, -550, 416.031, 432.031],
	[375, 1125, -550, -325, 416.031, 432.031],
	[375, 1825, -675, -575, 416.031, 432.031],
	[550, 1825, -725, -675, 416.031, 432.031],
	[775, 1825, -125, 125, 416.031, 432.031],
	[800, 1125, -325, -275, 416.031, 432.031],
	[800, 1150, -275, -250, 416.031, 432.031],
	[800, 1825, -250, -125, 416.031, 432.031],
	[800, 1825, 125, 325, 416.031, 432.031],
	[1125, 1150, -575, -550, 416.031, 432.031],
	[1575, 1825, -575, -250, 416.031, 432.031],
	[1125, 1225, -550, -275, 432.031, 480.031],
	[1225, 1250, -550, -275, 480.031, 496.031],
	[1250, 1350, -550, -275, 496.031, 544.031],
	[1350, 1475, -550, -275, 544.031, 608.031],
	[1475, 1550, -550, -275, 608.031, 640.031],
	[350, 625, -275, -75, 640.031, 656.031],
	[350, 675, -62.5, 25, 640.031, 656.031],
	[350, 687.5, -75, -62.5, 640.031, 656.031],
	[525, 625, -300, -275, 640.031, 656.031],
	[575, 625, -650, -600, 640.031, 656.031],
	[575, 625, -450, -325, 640.031, 656.031],
	[575, 625, 75, 225, 640.031, 656.031],
	[575, 625, 350, 450, 640.031, 656.031],
	[575, 625, 625, 650, 640.031, 656.031],
	[575, 675, 25, 62.5, 640.031, 656.031],
	[575, 687.5, 62.5, 75, 640.031, 656.031],
	[662.5, 700, -87.5, -75, 640.031, 656.031],
	[662.5, 700, 75, 87.5, 640.031, 656.031],
	[675, 700, -100, -87.5, 640.031, 656.031],
	[675, 700, 87.5, 100, 640.031, 656.031],
	[675, 725, -125, -100, 640.031, 656.031],
	[675, 725, 100, 125, 640.031, 656.031],
	[675, 1075, -450, -225, 640.031, 656.031],
	[675, 1150, -650, -600, 640.031, 656.031],
	[675, 1150, 625, 650, 640.031, 656.031],
	[675, 1675, -225, -125, 640.031, 656.031],
	[675, 1675, 125, 450, 640.031, 656.031],
	[725, 875, -600, -450, 640.031, 656.031],
	[725, 875, 450, 625, 640.031, 656.031],
	[875, 1675, -125, -100, 640.031, 656.031],
	[875, 1675, 100, 125, 640.031, 656.031],
	[900, 1675, -100, -75, 640.031, 656.031],
	[900, 1675, 75, 100, 640.031, 656.031],
	[925, 1675, -75, 75, 640.031, 656.031],
	[1050, 1075, -600, -450, 640.031, 656.031],
	[1050, 1125, 575, 600, 640.031, 656.031],
	[1050, 1150, 600, 625, 640.031, 656.031],
	[1050, 1200, 450, 575, 640.031, 656.031],
	[1150, 1200, 575, 600, 640.031, 656.031],
	[1325, 1625, -650, -600, 640.031, 656.031],
	[1325, 1625, 625, 650, 640.031, 656.031],
	[1375, 1600, 575, 600, 640.031, 656.031],
	[1375, 1625, 600, 625, 640.031, 656.031],
	[1375, 1675, 450, 575, 640.031, 656.031],
	[1550, 1675, -550, -275, 640.031, 656.031],
	[1575, 1675, -575, -550, 640.031, 656.031],
	[1575, 1675, -275, -225, 640.031, 656.031],
	[1575, 1725, -600, -575, 640.031, 656.031],
	[1625, 1725, 575, 600, 640.031, 656.031]
];
R656_Z_TOL_DOWN <- 24.0;    // 向下容差：覆盖下台阶/落在边缘
R656_Z_TOL_UP <- 72.0;      // 向上容差：覆盖跳跃时原点抬升，避免空中漏判
R656_WAVE_GAP <- 3.05;      // 官方 StartPanicEvent 3.0s 节流 + 0.05s 余量，保证延迟补发两波都真正到达导演

// 检查玩家原点是否落入任一 0x40 覆盖盒（仅由 R656_CruiseAllOutsideFinale 调用）
function R656_PointInFinaleBox(o)
{
	local i = 0;
	local n = R656_FINALE_BOXES.len();
	for (i = 0; i < n; i++)
	{
		local b = R656_FINALE_BOXES[i];
		if (o.x >= b[0] && o.x <= b[1] && o.y >= b[2] && o.y <= b[3]
			&& o.z >= b[4] - R656_Z_TOL_DOWN && o.z <= b[5] + R656_Z_TOL_UP)
		{
			return true;
		}
	}
	return false;
}

// 【R716 安全闸 / R718 精准化】c3 的 SPAWN_FINALE(0x40) 区覆盖船体多个甲板层：终局前只要任一存活幸存者在该区，
// 官方 ForcePanicEvent 也会被判定成 crescendo→battlefield panic（本图无 SPAWN_BATTLEFIELD 区，
// 刷怪集会为空并刷屏 "Empty spawn area set"，且 pending 永不清导致整关停刷）。开波前检查全员都不在 0x40 区；
// 若有队友提前跑进前部/终局区域，则暂缓该波（守点计时与 16s 奖励不受影响），等全员回到安全区再放。
// R718：先用 trigger_finale 存在性做地图级开关，只有 cruise_c3 启用 85 盒精确判定；c1/c2 没有 0x40 区直接放行，
// 避免队友在普通前部站位被误判成危险区而压掉守点波次。
function R656_CruiseAllOutsideFinale()
{
	if (Entities.FindByClassname(null, "trigger_finale") == null) return true;
	local p = null;
	while ((p = Entities.FindByClassname(p, "player")) != null)
	{
		// 【R720】只检查存活幸存者；特感/Tank 进入 0x40 不应压住波次
		if (!R720_IsLiveSurvivor(p)) continue;
		if (R656_PointInFinaleBox(p.GetOrigin())) return false;
	}
	return true;
}

// 统计奖励点附近的可拾取实体数，用于实机自证奖励确实生成
function R656_CruiseCountReward()
{
	local classes = ["weapon_rifle", "weapon_ammo_spawn", "weapon_first_aid_kit_spawn", "weapon_pipe_bomb_spawn", "weapon_first_aid_kit", "weapon_pipe_bomb"];
	local total = 0;
	foreach (cls in classes)
	{
		local e = null;
		while ((e = Entities.FindByClassname(e, cls)) != null)
		{
			local o = e.GetOrigin();
			local dx = o.x - R656_CX;
			local dy = o.y - R656_CY;
			if (dx * dx + dy * dy <= R656_REWARD_RADIUS * R656_REWARD_RADIUS
				&& o.z >= R656_FLOOR_Z - 40.0 && o.z <= R656_FLOOR_Z + 100.0)
			{
				total++;
			}
		}
	}
	return total;
}

// 延迟 6 秒统计普通感染者数量，提供波次真实生效的日志证据
// （R656 实机校准：导演 SpawnMegaMob 随机延迟 2~4 秒 + 初始延迟 1~2 秒，
//  2.5/4 秒采样都可能早于感染者落地，6 秒可稳定观测；第 1 波 6 秒采样在 hold=7，
//  早于第 2 波 hold=8 的触发点，两波样本互不干扰）
function R656_CruiseCountInfected()
{
	local n = 0;
	local e = null;
	while ((e = Entities.FindByClassname(e, "infected")) != null) n++;
	return n;
}

// 引擎回调必须写成可变参数（官方 VScript 约定，零参会报参数个数错误）
function OnPostSpawn(...)
{
	R656_READY = false;
	R656_STATE = "IDLE";
	R656_LAST = Time();
	R656_HOLD = 0.0;
	R656_OUTSIDE_SINCE = -1.0;
	R656_RETRY_AT = 0.0;
	R656_WAVES = 0;
	R656_LAST_WAVE_AT = -100.0;
	R656_SAFE_SINCE = -1.0;
	R656_BASE_REWARD = 0;
	R656_WAVE1_CHECK = -1.0;
	R656_WAVE2_CHECK = -1.0;
	R656_VERIFY_AT = -1.0;
	R656_VERIFY_DONE = false;
	R656_RESET_COUNT = 0;
	AddThinkToEnt(self, "R656_CruiseThink");
	printl("[R656][CRUISE] script_loaded r718_guard=0x40boxes boxes=85 wave_gap=3.05 r720_survivor=1 r721_fix=1");
}

// 主循环：每 0.15 秒推进一次状态；首帧等世界实体装配完成再初始化信标颜色
function R656_CruiseThink(...)
{
	local now = Time();
	if (!R656_READY)
	{
		R656_READY = true;
		R656_LAST = now;
		R656_BASE_REWARD = R656_CruiseCountReward();   // 【R721】首帧采样既有补给基线
		R656_CruiseBeacon(255, 160, 48);   // 待机琥珀色
		printl("[R656][CRUISE] state=IDLE ready=1 center=0,0,208 hold=" + R656_HOLD_NEED.tostring() + " base_reward=" + R656_BASE_REWARD.tostring());
		return 0.2;
	}
	local dt = now - R656_LAST;
	if (dt < 0.0) dt = 0.0;
	if (dt > 0.6) dt = 0.2;              // 掉帧保护，防止单帧把计时器推飞
	R656_LAST = now;

	// 波次实证：普通感染者数量在波次触发后 6 秒写入日志
	if (R656_WAVE1_CHECK > 0.0 && now >= R656_WAVE1_CHECK)
	{
		R656_WAVE1_CHECK = -1.0;
		printl("[R656][CRUISE] wave=1 infected=" + R656_CruiseCountInfected().tostring());
	}
	if (R656_WAVE2_CHECK > 0.0 && now >= R656_WAVE2_CHECK)
	{
		R656_WAVE2_CHECK = -1.0;
		printl("[R656][CRUISE] wave=2 infected=" + R656_CruiseCountInfected().tostring());
	}

	if (R656_STATE == "DONE")
	{
		if (!R656_VERIFY_DONE && R656_VERIFY_AT > 0.0 && now >= R656_VERIFY_AT)
		{
			R656_VERIFY_DONE = true;
			local total = R656_CruiseCountReward();
			local delta = total - R656_BASE_REWARD;
			printl("[R656][CRUISE] state=DONE reward_spawn_requested=1 reward_entities=" + delta.tostring() + " nearby_total=" + total.tostring() + " result=" + (delta >= 4 ? "PASS" : "FAIL"));
		}
		return 0.25;
	}

	if (R656_STATE == "IDLE")
	{
		if (now < R656_RETRY_AT) return 0.2;
		if (R656_CruisePlayerInZone() != null)
		{
			R656_STATE = "ACTIVE";
			R656_HOLD = 0.0;
			R656_OUTSIDE_SINCE = -1.0;
			R656_WAVES = 0;
			R656_LAST_WAVE_AT = -100.0;
			R656_SAFE_SINCE = -1.0;   // 【R721】新回合重新累计 0.5s 安全稳定窗
			R656_CruiseBeacon(255, 72, 48);   // 激活红色
			EntFire("cruise_mech_alarm", "PlaySound", "", 0, null);
			EntFire("cruise_mech_shake", "StartShake", "", 0, null);
			R656_CruiseSay("[CRUISE] Emergency beacon armed! Hold the central corridor 16s for an airdrop.");
			printl("[R656][CRUISE] state=ACTIVE hold=0 waves=0");
		}
		return 0.15;
	}

	// ACTIVE：有人在区内才累计守点时间；所有人连续离开 6 秒则复位
	if (R656_CruisePlayerInZone() != null)
	{
		R656_HOLD += dt;
		R656_OUTSIDE_SINCE = -1.0;
	}
	else
	{
		if (R656_OUTSIDE_SINCE < 0.0)
		{
			R656_OUTSIDE_SINCE = now;
		}
		else if (now - R656_OUTSIDE_SINCE >= R656_LEAVE_RESET)
		{
			R656_STATE = "IDLE";
			R656_HOLD = 0.0;
			R656_OUTSIDE_SINCE = -1.0;
			R656_RETRY_AT = now + R656_RETRY_CD;
			R656_SAFE_SINCE = -1.0;   // 【R721】复位清掉上一回合安全起始时刻
			R656_RESET_COUNT++;
			R656_CruiseBeacon(255, 160, 48);
			R656_CruiseSay("[CRUISE] Signal lost. Beacon resets in 8s - return to retry.");
			printl("[R656][CRUISE] state=RESET reason=left_zone resets=" + R656_RESET_COUNT.tostring());
			return 0.2;
		}
	}

	// 第 1 秒与第 8 秒两波强制事件（官方 info_director 的 ForcePanicEvent 输入）；
	// R716：仅当全员都不在 FINALE 区时才放波，避免空 battlefield 刷怪集。
	// R718：补发两波之间至少隔 R656_WAVE_GAP（3.05s），避免延迟到 hold>=8 才首次放波时两波同 tick
	// 触发被导演 StartPanicEvent 的 3 秒节流吞掉第二波；同一 tick 用 else-if 保证只发一波。
	local r656SafeNow = R656_CruiseAllOutsideFinale();
	if (r656SafeNow)
	{
		if (R656_SAFE_SINCE < 0.0) R656_SAFE_SINCE = now;
	}
	else
	{
		R656_SAFE_SINCE = -1.0;
	}
	local r656Settled = r656SafeNow && R656_SAFE_SINCE >= 0.0 && (now - R656_SAFE_SINCE) >= R656_SAFE_SETTLE;
	local r656GapOk = (now - R656_LAST_WAVE_AT) >= R656_WAVE_GAP;
	if (r656Settled && r656GapOk)
	{
		if (R656_WAVES < 1 && R656_HOLD >= 1.0)
		{
			R656_WAVES = 1;
			R656_LAST_WAVE_AT = now;
			EntFire("director", "ForcePanicEvent", "", 0, null);
			R656_WAVE1_CHECK = now + 6.0;
			R656_CruiseSay("[CRUISE] Wave incoming! Stay on station.");
			printl("[R656][CRUISE] wave=1 fired hold=" + R656_HOLD.tostring());
		}
		else if (R656_WAVES < 2 && R656_HOLD >= 8.0)
		{
			R656_WAVES = 2;
			R656_LAST_WAVE_AT = now;
			EntFire("director", "ForcePanicEvent", "", 0, null);
			EntFire("cruise_mech_shake", "StartShake", "", 0, null);
			R656_WAVE2_CHECK = now + 6.0;
			printl("[R656][CRUISE] wave=2 fired hold=" + R656_HOLD.tostring());
		}
	}

	// 守满 16 秒：一次 ForceSpawn 投放奖励箱，状态置 DONE 后永久不再触发。
	// 若第 1 波刚在 16 秒前 3 秒内补发，最多再等 R656_WAVE_GAP 把第 2 波按节流间隔真实送出后再结算；
	// 若队友始终留在 FINALE 区导致波次被压，到 16+3.05s 仍照常发奖励并如实记录 waves 数。
	if (R656_HOLD >= R656_HOLD_NEED)
	{
		local r656WaitWave2 = (R656_WAVES == 1 && (now - R656_LAST_WAVE_AT) < R656_WAVE_GAP && R656_HOLD < R656_HOLD_NEED + R656_WAVE_GAP);
		if (!r656WaitWave2)
		{
			R656_STATE = "DONE";
			R656_OUTSIDE_SINCE = -1.0;
			EntFire("cruise_mech_maker", "ForceSpawn", "", 0, null);
			EntFire("cruise_mech_bell", "PlaySound", "", 0, null);
			R656_CruiseBeacon(96, 255, 120);
			R656_CruiseSay("[CRUISE] Airdrop secured! Supply cache deployed.");
			R656_VERIFY_AT = now + 0.8;
			printl("[R656][CRUISE] state=DONE hold=" + R656_HOLD.tostring() + " waves=" + R656_WAVES.tostring());
		}
	}
	return 0.15;
}
`;
}

/**
 * 生成天空岛（skyisle c1-c3）「三印朝圣」VScript。
 *
 * 机制链：
 *   按东 → 北 → 西顺序踏入顶层神殿外围三枚信标（半径 130u）；
 *   第 2 印触发第一波 ForcePanicEvent，第 3 印触发第二波；
 *   第 3 印需原地守 5 秒（离开清空进度可重来），30 秒总时限内完成即可；
 *   超时全部信标复位回东印待机，可重新开始；完成后 ForceSpawn 奖励箱且只发一次。
 *   三关脚本固定同一顶层坐标 (0,0,288)，逐字节一致，不新增任何阻挡几何。
 *
 * @returns {string} UTF-8 Squirrel 源码
 */
export function skyisleMechanismNut() {
  return `// gameplay_mech.nut —— R656 天空岛机关层：顶层神殿「三印朝圣」
// 三关共用逐字节同一份脚本；顺序为东印 -> 北印 -> 西印。
// 机制：顺序触发 + 两波 ForcePanicEvent + 西印守 5 秒 -> 奖励箱（仅一次）。
// 【R721】奖励自证改基线差值（READY 帧采样 R656_BASE_REWARD）。
// 反软锁：总时限 30 秒超时自动复位，可无限重开；不在任何位置生成阻挡几何。

// ---- 固定参数（与 gen_skyisle.mjs 中 VMF 实体坐标保持一致）----
R656_SKY_FLOOR <- 288.0;     // 第三层台地顶面
R656_SKY_RADIUS <- 130.0;    // 单枚信标触发半径
R656_SKY_ZTOL <- 60.0;       // 玩家原点与楼层高度容差
R656_SKY_HOLD <- 5.0;        // 西印最终守点时长
R656_SKY_LIMIT <- 30.0;      // 从东印启动到完成的时限
R656_SKY_REWARD_X <- 0.0;    // 奖励落点：神殿南侧石板步道，三关均无刷体碰撞
R656_SKY_REWARD_Y <- -300.0;
R656_SKY_REWARD_R <- 92.0;
R656_BASE_REWARD <- 0;       // 【R721】READY 帧奖励半径内既有可拾取物基线，用于 delta 自证

// 三枚信标坐标：东 (420,0) / 北 (0,420) / 西 (-420,0)，均落在已验证补给点上
R656_SKY_SEALS <- [
	Vector(420.0, 0.0, 288.0),
	Vector(0.0, 420.0, 288.0),
	Vector(-420.0, 0.0, 288.0)
];

// ---- 运行时状态 ----
R656_READY <- false;
R656_STATE <- "IDLE";        // IDLE / S1 / S2 / S3 / DONE
R656_LAST <- 0.0;
R656_DEADLINE <- 0.0;
R656_HOLD <- 0.0;
R656_HOLD_PAUSED_LOGGED <- false;
R656_WAVES <- 0;
R656_WAVE1_CHECK <- -1.0;
R656_WAVE2_CHECK <- -1.0;
R656_VERIFY_AT <- -1.0;
R656_VERIFY_DONE <- false;
R656_RESET_COUNT <- 0;

// 【R720/R721 统一幸存者过滤】本机 L4D2 的 player 实体不暴露 GetTeam()（R719 探针 diag team=-999），
// 且特感/Tank 与幸存者共用 player 类名；这里以源码已绑定的 IsSurvivor() 为主口径，
// 仅在接口异常时退回 GetTeam()==2，两者都不可用时保守按幸存者处理，避免误过滤真实玩家。
R720_FALLBACK_WARNED <- false;   // 【R721】survivor_filter_fallback 诊断日志只打印一次
function R720_IsLiveSurvivor(p)
{
	local hp = 100;
	try { hp = p.GetHealth(); } catch (eHp) { hp = 100; }
	if (hp <= 0) return false;
	local gotSv = false;
	local sv = true;
	try { sv = p.IsSurvivor(); gotSv = true; } catch (eSv) { gotSv = false; }
	if (gotSv) return sv ? true : false;
	// 【R721】IsSurvivor 接口不可用时只首次写诊断日志，既不刷屏，也不静默走 GetTeam 兜底
	if (!R720_FALLBACK_WARNED)
	{
		R720_FALLBACK_WARNED = true;
		printl("[R720][WARN] survivor_filter_fallback using GetTeam==2");
	}
	local team = 2;
	try { team = p.GetTeam(); } catch (eTeam) { team = 2; }
	return team == 2;
}

// 通过 point_servercommand 发送服务器提示；EntFire 必须正好 5 个参数
function R656_SkySay(text)
{
	EntFire("sky_mech_cmd", "Command", "say " + text, 0, null);
}

// 直接把 m_clrRender 写成 RGBA 小端打包整型（alpha 固定 255）。
// 源码依据（sprite.h L165 / baseentity.h L2618-2621）：Color*Value 输入 -> SetColor ->
// SetRenderColor -> m_clrRender.Init(r,g,b) 会把 alpha 一并清零，精灵变成完全透明。
// 255<<24 超出有符号 int32，故用等价偏移 -16777216（即 0xFF000000 的有符号值）。
// 【R694 安全加固】同邮轮模板：先显式把 r/g/b 截断到 0..255 再位打包，
// 避免越界输入进位串色或把 alpha 借位成 0 导致信标隐身（Squirrel 侧无隐式 clamp）。
function R656_SkyClampByte(v)
{
	local n = v;
	if (n < 0) n = 0;
	if (n > 255) n = 255;
	return n;
}

function R656_SetSpriteRGBA(entName, r, g, b)
{
	local cr = R656_SkyClampByte(r);
	local cg = R656_SkyClampByte(g);
	local cb = R656_SkyClampByte(b);
	local packed = cr + cg * 256 + cb * 65536 - 16777216;
	local e = Entities.FindByName(null, entName);
	if (e != null)
	{
		NetProps.SetPropInt(e, "m_clrRender", packed);
		// 实测 br(m_nBrightness)=0：CSprite::Spawn 里 SetBrightness(GetRenderAlpha()) 取到 0，
		// 客户端 DrawModel 用 brightness*instance.m_nAlpha 算最终 alpha，亮度为 0 同样不可见；
		// 这里把 m_nBrightness 也显式写回 255，与 RGBA 的 alpha 双保险。
		NetProps.SetPropInt(e, "m_nBrightness", 255);
	}
	else
	{
		// 兜底：实体未找到时退回旧输入路径，不中断机关状态机，同样使用已 clamp 的通道值
		EntFire(entName, "ColorRedValue", cr.tostring(), 0, null);
		EntFire(entName, "ColorGreenValue", cg.tostring(), 0, null);
		EntFire(entName, "ColorBlueValue", cb.tostring(), 0, null);
	}
}

// 设置第 idx 枚信标的 RGB 颜色（索引 0..2）
// 必须走 NetProps 直接写 m_clrRender：Color*Value 输入的 SetRenderColor 会把 alpha 清零，
// 导致精灵透明（源码依据见上方 R656_SetSpriteRGBA 注释）。
function R656_SkySealColor(idx, r, g, b)
{
	local nm = "sky_mech_seal_" + idx.tostring();
	R656_SetSpriteRGBA(nm, r, g, b);
}

// 初始配色：东印蓝色（当前目标），北/西印琥珀（未激活）
function R656_SkyInitColors()
{
	R656_SkySealColor(0, 64, 196, 255);
	R656_SkySealColor(1, 255, 160, 48);
	R656_SkySealColor(2, 255, 160, 48);
}

// 判断是否有存活玩家处于第 idx 枚信标内
function R656_SkySealHasPlayer(idx)
{
	local c = R656_SKY_SEALS[idx];
	local z0 = R656_SKY_FLOOR + 36.0;
	local p = null;
	while ((p = Entities.FindByClassname(p, "player")) != null)
	{
		// 【R720】信标触发/西印守点只认存活幸存者，排除特感/Tank 误触发
		if (!R720_IsLiveSurvivor(p)) continue;
		local o = p.GetOrigin();
		local dx = o.x - c.x;
		local dy = o.y - c.y;
		if (dx * dx + dy * dy <= R656_SKY_RADIUS * R656_SKY_RADIUS
			&& o.z >= z0 - R656_SKY_ZTOL && o.z <= z0 + R656_SKY_ZTOL)
		{
			return p;
		}
	}
	return null;
}

// 统计奖励点附近的可拾取实体数，用于实机自证奖励确实生成
function R656_SkyCountReward()
{
	local classes = ["weapon_rifle_ak47", "weapon_ammo_spawn", "weapon_first_aid_kit_spawn", "weapon_pipe_bomb_spawn", "weapon_first_aid_kit", "weapon_pipe_bomb"];
	local total = 0;
	foreach (cls in classes)
	{
		local e = null;
		while ((e = Entities.FindByClassname(e, cls)) != null)
		{
			local o = e.GetOrigin();
			local dx = o.x - R656_SKY_REWARD_X;
			local dy = o.y - R656_SKY_REWARD_Y;
			if (dx * dx + dy * dy <= R656_SKY_REWARD_R * R656_SKY_REWARD_R
				&& o.z >= R656_SKY_FLOOR - 40.0 && o.z <= R656_SKY_FLOOR + 100.0)
			{
				total++;
			}
		}
	}
	return total;
}

// 统计普通感染者数量，验证 Director 波次确实生成了感染者
function R656_SkyCountInfected()
{
	local n = 0;
	local e = null;
	while ((e = Entities.FindByClassname(e, "infected")) != null) n++;
	return n;
}

// 引擎回调必须写成可变参数
function OnPostSpawn(...)
{
	R656_READY = false;
	R656_STATE = "IDLE";
	R656_LAST = Time();
	R656_DEADLINE = 0.0;
	R656_HOLD = 0.0;
	R656_HOLD_PAUSED_LOGGED = false;
	R656_WAVES = 0;
	R656_WAVE1_CHECK = -1.0;
	R656_WAVE2_CHECK = -1.0;
	R656_VERIFY_AT = -1.0;
	R656_VERIFY_DONE = false;
	R656_RESET_COUNT = 0;
	R656_BASE_REWARD = 0;
	AddThinkToEnt(self, "R656_SkyThink");
	printl("[R656][SKY] script_loaded r720_survivor=1 r721_fix=1");
}

// 超时复位：全部信标回到「东印蓝、其余琥珀」的初始状态，可重新开始
function R656_SkyReset(now, reason)
{
	R656_STATE = "IDLE";
	R656_DEADLINE = 0.0;
	R656_HOLD = 0.0;
	R656_HOLD_PAUSED_LOGGED = false;
	R656_RESET_COUNT++;
	R656_SkyInitColors();
	R656_SkySay("[SKYISLE] The trial fades. Touch the east seal to restart.");
	printl("[R656][SKY] state=RESET reason=" + reason + " resets=" + R656_RESET_COUNT.tostring());
}

// 主循环：每 0.15 秒检查信标触发与最终守点
function R656_SkyThink(...)
{
	local now = Time();
	if (!R656_READY)
	{
		R656_READY = true;
		R656_LAST = now;
		R656_BASE_REWARD = R656_SkyCountReward();   // 【R721】首帧采样既有补给基线
		R656_SkyInitColors();
		printl("[R656][SKY] state=IDLE ready=1 seals=3 limit=" + R656_SKY_LIMIT.tostring() + " hold=" + R656_SKY_HOLD.tostring() + " base_reward=" + R656_BASE_REWARD.tostring());
		return 0.2;
	}
	local dt = now - R656_LAST;
	if (dt < 0.0) dt = 0.0;
	if (dt > 0.6) dt = 0.2;
	R656_LAST = now;

	// 波次实证日志（与当前状态解耦，保证完成瞬间也能落日志）
	if (R656_WAVE1_CHECK > 0.0 && now >= R656_WAVE1_CHECK)
	{
		R656_WAVE1_CHECK = -1.0;
		printl("[R656][SKY] wave=1 infected=" + R656_SkyCountInfected().tostring());
	}
	if (R656_WAVE2_CHECK > 0.0 && now >= R656_WAVE2_CHECK)
	{
		R656_WAVE2_CHECK = -1.0;
		printl("[R656][SKY] wave=2 infected=" + R656_SkyCountInfected().tostring());
	}

	if (R656_STATE == "DONE")
	{
		if (!R656_VERIFY_DONE && R656_VERIFY_AT > 0.0 && now >= R656_VERIFY_AT)
		{
			R656_VERIFY_DONE = true;
			local total = R656_SkyCountReward();
			local delta = total - R656_BASE_REWARD;
			printl("[R656][SKY] state=DONE reward_spawn_requested=1 reward_entities=" + delta.tostring() + " nearby_total=" + total.tostring() + " result=" + (delta >= 4 ? "PASS" : "FAIL"));
		}
		return 0.25;
	}

	// 非 IDLE 阶段都有总时限；超时立即复位并允许重开
	if (R656_STATE != "IDLE" && now > R656_DEADLINE)
	{
		R656_SkyReset(now, "timeout");
		return 0.2;
	}

	if (R656_STATE == "IDLE")
	{
		if (R656_SkySealHasPlayer(0) != null)
		{
			R656_STATE = "S1";
			R656_DEADLINE = now + R656_SKY_LIMIT;
			R656_HOLD = 0.0;
			R656_HOLD_PAUSED_LOGGED = false;
			R656_WAVES = 0;
			R656_SkySealColor(0, 96, 255, 120);   // 东印完成变绿
			R656_SkySealColor(1, 64, 196, 255);   // 北印成为当前目标（蓝）
			EntFire("sky_mech_alarm", "PlaySound", "", 0, null);
			R656_SkySay("[SKYISLE] Seal 1/3 awakened! Reach the north seal within 30s.");
			printl("[R656][SKY] state=S1 seal=1 waves=0 deadline_set=1");
		}
		return 0.15;
	}

	if (R656_STATE == "S1")
	{
		if (R656_SkySealHasPlayer(1) != null)
		{
			R656_STATE = "S2";
			R656_WAVES = 1;
			R656_SkySealColor(1, 96, 255, 120);
			R656_SkySealColor(2, 64, 196, 255);   // 西印成为当前目标
			EntFire("sky_mech_alarm", "PlaySound", "", 0, null);
			EntFire("sky_mech_shake", "StartShake", "", 0, null);
			EntFire("director", "ForcePanicEvent", "", 0, null);
			R656_WAVE1_CHECK = now + 6.0;
			R656_SkySay("[SKYISLE] Seal 2/3 awakened! Horde inbound - reach the west seal!");
			printl("[R656][SKY] state=S2 seal=2 waves=1");
		}
		return 0.15;
	}

	if (R656_STATE == "S2")
	{
		if (R656_SkySealHasPlayer(2) != null)
		{
			R656_STATE = "S3";
			R656_WAVES = 2;
			R656_HOLD = 0.0;
			R656_HOLD_PAUSED_LOGGED = false;
			R656_SkySealColor(2, 255, 210, 64);   // 西印守点中（黄）
			EntFire("sky_mech_alarm", "PlaySound", "", 0, null);
			EntFire("sky_mech_shake", "StartShake", "", 0, null);
			EntFire("director", "ForcePanicEvent", "", 0, null);
			R656_WAVE2_CHECK = now + 6.0;
			R656_SkySay("[SKYISLE] Final seal! Hold the west seal 5 seconds!");
			printl("[R656][SKY] state=S3 seal=3 waves=2 hold=0");
		}
		return 0.15;
	}

	if (R656_STATE == "S3")
	{
		if (R656_SkySealHasPlayer(2) != null)
		{
			R656_HOLD += dt;
		}
		else
		{
			// 离开西印时守点进度清零，但总时限仍在，玩家可立刻回来重守
			if (R656_HOLD > 0.0 && !R656_HOLD_PAUSED_LOGGED)
			{
				R656_HOLD_PAUSED_LOGGED = true;
				printl("[R656][SKY] hold=reset reason=left_west_seal");
			}
			R656_HOLD = 0.0;
		}
		if (R656_HOLD >= R656_SKY_HOLD)
		{
			R656_STATE = "DONE";
			R656_SkySealColor(2, 96, 255, 120);
			EntFire("sky_mech_maker", "ForceSpawn", "", 0, null);
			EntFire("sky_mech_bell", "PlaySound", "", 0, null);
			R656_SkySay("[SKYISLE] Trial complete! Supply cache manifested on the temple path.");
			R656_VERIFY_AT = now + 0.8;
			printl("[R656][SKY] state=DONE seal=3 waves=" + R656_WAVES.tostring() + " hold=" + R656_HOLD.tostring());
		}
	}
	return 0.15;
}
`;
}
