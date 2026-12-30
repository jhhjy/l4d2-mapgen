// metro_gameplay.nut —— R661 地铁机关层：枢纽 B2「应急供电闸」守点
// 三关共用逐字节同一份脚本；坐标从 VMF 的 metro_mech_zone 实体读取，不依赖关卡名。
// 机制链：玩家踏入 B2 供电闸区 -> 警铃/震屏/提示 -> 16 秒守点 + 第 1/8 秒两波 ForcePanicEvent
//         -> 守满后 ForceSpawn 奖励箱（步枪+弹药+急救包+燃烧瓶，仅发一次）。
// 防软锁：离开供电区连续 6 秒自动复位回待机（8 秒冷却后可无限重试）；
//         奖励只发一次；不生成任何阻挡几何，主路径与 NAV 连通不受影响。
// 代码与注释全部中文；游戏内 say 文案用 ASCII 以免控制台编码乱码。

// ---- 运行时读取的坐标（首帧由 metro_mech_zone 实体写入）----
R661_BX <- 0.0;             // B2 供电闸中心 X
R661_BY <- 0.0;             // B2 供电闸中心 Y
R661_FLOOR_Z <- -544.0;     // B2 站厅地面 Z（由 zone.z - 36 反推）
R661_ZONE_HALF_X <- 120.0;  // 触发/守点区 X 半宽
R661_ZONE_HALF_Y <- 110.0;  // 触发/守点区 Y 半宽
R661_ZONE_TOL <- 70.0;      // 只认 B2 层，避免与 B3/B1 高度误触
R661_HOLD_NEED <- 16.0;     // 守点总时长（秒）
R661_LEAVE_RESET <- 6.0;    // 连续离开多少秒判定复位
R661_RETRY_CD <- 8.0;       // 复位后的重试冷却（秒）
R661_REWARD_RADIUS <- 160.0;

// ---- 运行时状态 ----
R661_READY <- false;        // 首帧坐标是否初始化完成
R661_STATE <- "IDLE";       // IDLE / ACTIVE / DONE
R661_LAST <- 0.0;
R661_HOLD <- 0.0;
R661_OUTSIDE_SINCE <- -1.0;
R661_RETRY_AT <- 0.0;
R661_WAVES <- 0;
R661_WAVE1_CHECK <- -1.0;
R661_WAVE2_CHECK <- -1.0;
R661_VERIFY_AT <- -1.0;
R661_VERIFY_DONE <- false;
R661_RESET_COUNT <- 0;

// 通过 point_servercommand 发送服务器提示；EntFire 必须正好 5 个参数
function R661_MetroSay(text)
{
	EntFire("metro_mech_cmd", "Command", "say " + text, 0, null);
}

// 直接把 m_clrRender 写成 RGBA 小端打包整型（alpha 固定 255）。
// 源码依据（R656 实机排查）：Color*Value 输入会把 alpha 清零导致精灵完全透明；
// 因此必须用 NetProps 直接写 m_clrRender，并同步写回 m_nBrightness=255。
// 255<<24 超有符号 int32，用等价偏移 -16777216 表示 0xFF000000。
// 【R694 安全加固】把颜色通道限制在 0..255：打包公式 r+g*256+b*65536-16777216
// 只对 0..255 整数恒正确，越界会进位串色甚至借位清掉 alpha 导致精灵隐身。
function R661_ClampByte(v)
{
	local n = v;
	if (n < 0) n = 0;
	if (n > 255) n = 255;
	return n;
}

function R661_SetSpriteRGBA(entName, r, g, b)
{
	local cr = R661_ClampByte(r);
	local cg = R661_ClampByte(g);
	local cb = R661_ClampByte(b);
	local packed = cr + cg * 256 + cb * 65536 - 16777216;
	local e = Entities.FindByName(null, entName);
	if (e != null)
	{
		NetProps.SetPropInt(e, "m_clrRender", packed);
		NetProps.SetPropInt(e, "m_nBrightness", 255);
	}
	else
	{
		// 兜底：实体缺失时仍按旧输入路径尝试改色（使用已 clamp 的通道值），不中断状态机
		EntFire(entName, "ColorRedValue", cr.tostring(), 0, null);
		EntFire(entName, "ColorGreenValue", cg.tostring(), 0, null);
		EntFire(entName, "ColorBlueValue", cb.tostring(), 0, null);
	}
}

// 切换供电闸信标灯颜色：琥珀=待机，红=守点，绿=完成
function R661_MetroBeacon(r, g, b)
{
	R661_SetSpriteRGBA("metro_mech_beacon", r, g, b);
}

// 返回供电闸守点区内的任意一名存活玩家；无则返回 null
function R661_PlayerInZone()
{
	local p = null;
	local z0 = R661_FLOOR_Z + 36.0;   // 玩家原点约在脚底上方 36u
	while ((p = Entities.FindByClassname(p, "player")) != null)
	{
		local hp = 100;
		try { hp = p.GetHealth(); } catch (eHp) { hp = 100; }
		if (hp <= 0) continue;
		local o = p.GetOrigin();
		if (o.x >= R661_BX - R661_ZONE_HALF_X && o.x <= R661_BX + R661_ZONE_HALF_X
			&& o.y >= R661_BY - R661_ZONE_HALF_Y && o.y <= R661_BY + R661_ZONE_HALF_Y
			&& o.z >= z0 - R661_ZONE_TOL && o.z <= z0 + R661_ZONE_TOL)
		{
			return p;
		}
	}
	return null;
}

// 统计奖励点附近的实际补给实体数，用于实机日志自证奖励已生成
function R661_CountReward()
{
	local classes = ["weapon_rifle", "weapon_ammo_spawn", "weapon_first_aid_kit_spawn", "weapon_molotov_spawn", "weapon_molotov", "weapon_first_aid_kit"];
	local total = 0;
	foreach (cls in classes)
	{
		local e = null;
		while ((e = Entities.FindByClassname(e, cls)) != null)
		{
			local o = e.GetOrigin();
			local dx = o.x - R661_BX;
			local dy = o.y - R661_BY;
			if (dx * dx + dy * dy <= R661_REWARD_RADIUS * R661_REWARD_RADIUS
				&& o.z >= R661_FLOOR_Z - 40.0 && o.z <= R661_FLOOR_Z + 120.0)
			{
				total++;
			}
		}
	}
	return total;
}

// 统计当前普通感染者数量：波次后 6 秒采样（导演生成有 1~4 秒延迟，R656 已实机校准）
function R661_CountInfected()
{
	local n = 0;
	local e = null;
	while ((e = Entities.FindByClassname(e, "infected")) != null) n++;
	return n;
}

// 引擎回调必须写成可变参数（零参会报参数个数错误）
function OnPostSpawn(...)
{
	R661_READY = false;
	R661_STATE = "IDLE";
	R661_LAST = Time();
	R661_HOLD = 0.0;
	R661_OUTSIDE_SINCE = -1.0;
	R661_RETRY_AT = 0.0;
	R661_WAVES = 0;
	R661_WAVE1_CHECK = -1.0;
	R661_WAVE2_CHECK = -1.0;
	R661_VERIFY_AT = -1.0;
	R661_VERIFY_DONE = false;
	R661_RESET_COUNT = 0;
	AddThinkToEnt(self, "R661_MetroThink");
	printl("[R661][METRO] script_loaded");
}

// 主循环：每 0.15 秒推进一次状态
function R661_MetroThink(...)
{
	local now = Time();
	if (!R661_READY)
	{
		local zone = Entities.FindByName(null, "metro_mech_zone");
		if (zone == null)
		{
			// 实体尚未完成装配时短暂等待，不消耗状态机时间
			return 0.15;
		}
		local zo = zone.GetOrigin();
		R661_BX = zo.x;
		R661_BY = zo.y;
		R661_FLOOR_Z = zo.z - 36.0;
		R661_READY = true;
		R661_LAST = now;
		R661_MetroBeacon(255, 160, 48);   // 待机琥珀色
		printl("[R661][METRO] state=IDLE ready=1 center=" + R661_BX.tostring() + "," + R661_BY.tostring() + "," + R661_FLOOR_Z.tostring() + " hold=" + R661_HOLD_NEED.tostring());
		return 0.2;
	}
	local dt = now - R661_LAST;
	if (dt < 0.0) dt = 0.0;
	if (dt > 0.6) dt = 0.2;              // 掉帧保护，防止单帧把计时器推飞
	R661_LAST = now;

	// 波次实证：触发后 6 秒记录普通感染者数量
	if (R661_WAVE1_CHECK > 0.0 && now >= R661_WAVE1_CHECK)
	{
		R661_WAVE1_CHECK = -1.0;
		printl("[R661][METRO] wave=1 infected=" + R661_CountInfected().tostring());
	}
	if (R661_WAVE2_CHECK > 0.0 && now >= R661_WAVE2_CHECK)
	{
		R661_WAVE2_CHECK = -1.0;
		printl("[R661][METRO] wave=2 infected=" + R661_CountInfected().tostring());
	}

	if (R661_STATE == "DONE")
	{
		if (!R661_VERIFY_DONE && R661_VERIFY_AT > 0.0 && now >= R661_VERIFY_AT)
		{
			R661_VERIFY_DONE = true;
			local n = R661_CountReward();
			printl("[R661][METRO] state=DONE reward_spawn_requested=1 reward_entities=" + n.tostring() + " result=" + (n >= 4 ? "PASS" : "FAIL"));
		}
		return 0.25;
	}

	if (R661_STATE == "IDLE")
	{
		if (now < R661_RETRY_AT) return 0.2;
		if (R661_PlayerInZone() != null)
		{
			R661_STATE = "ACTIVE";
			R661_HOLD = 0.0;
			R661_OUTSIDE_SINCE = -1.0;
			R661_WAVES = 0;
			R661_MetroBeacon(255, 72, 48);   // 激活红色
			EntFire("metro_mech_alarm", "PlaySound", "", 0, null);
			EntFire("metro_mech_shake", "StartShake", "", 0, null);
			R661_MetroSay("[METRO] Emergency power relay armed! Hold B2 for 16s for the cache.");
			printl("[R661][METRO] state=ACTIVE hold=0 waves=0");
		}
		return 0.15;
	}

	// ACTIVE：区内有人才累计守点时间；所有人连续离开 6 秒则复位
	if (R661_PlayerInZone() != null)
	{
		R661_HOLD += dt;
		R661_OUTSIDE_SINCE = -1.0;
	}
	else
	{
		if (R661_OUTSIDE_SINCE < 0.0)
		{
			R661_OUTSIDE_SINCE = now;
		}
		else if (now - R661_OUTSIDE_SINCE >= R661_LEAVE_RESET)
		{
			R661_STATE = "IDLE";
			R661_HOLD = 0.0;
			R661_OUTSIDE_SINCE = -1.0;
			R661_RETRY_AT = now + R661_RETRY_CD;
			R661_RESET_COUNT++;
			R661_MetroBeacon(255, 160, 48);
			R661_MetroSay("[METRO] Relay tripped. Reset in 8s - return to retry.");
			printl("[R661][METRO] state=RESET reason=left_zone resets=" + R661_RESET_COUNT.tostring());
			return 0.2;
		}
	}

	// 第 1 秒与第 8 秒两波强制事件（官方 info_director 的 ForcePanicEvent 输入，必定放行）
	if (R661_WAVES < 1 && R661_HOLD >= 1.0)
	{
		R661_WAVES = 1;
		EntFire("director", "ForcePanicEvent", "", 0, null);
		R661_WAVE1_CHECK = now + 6.0;
		R661_MetroSay("[METRO] Wave incoming! Stay in the relay zone.");
		printl("[R661][METRO] wave=1 fired hold=" + R661_HOLD.tostring());
	}
	if (R661_WAVES < 2 && R661_HOLD >= 8.0)
	{
		R661_WAVES = 2;
		EntFire("director", "ForcePanicEvent", "", 0, null);
		EntFire("metro_mech_shake", "StartShake", "", 0, null);
		R661_WAVE2_CHECK = now + 6.0;
		printl("[R661][METRO] wave=2 fired hold=" + R661_HOLD.tostring());
	}

	// 守满 16 秒：一次 ForceSpawn 投放奖励箱；状态置 DONE 后永久不再触发
	if (R661_HOLD >= R661_HOLD_NEED)
	{
		R661_STATE = "DONE";
		R661_OUTSIDE_SINCE = -1.0;
		EntFire("metro_mech_maker", "ForceSpawn", "", 0, null);
		EntFire("metro_mech_bell", "PlaySound", "", 0, null);
		R661_MetroBeacon(96, 255, 120);
		R661_MetroSay("[METRO] Power restored! Emergency cache unlocked.");
		R661_VERIFY_AT = now + 0.8;
		printl("[R661][METRO] state=DONE hold=" + R661_HOLD.tostring() + " waves=" + R661_WAVES.tostring());
	}
	return 0.15;
}
