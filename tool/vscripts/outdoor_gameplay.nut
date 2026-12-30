// outdoor_gameplay.nut —— R697 户外双战役机关层：路线中段「野地应急气象站」守点
// island / wheat 两个战役共 6 张图逐字节共用本脚本；中心坐标运行时从
// VMF 的 outdoor_mech_zone 点实体读取，不依赖关卡名，也不写死任何地图坐标。
// 机制链：玩家踏入气象站守点区 -> 报警/震屏/提示 -> 16 秒守点，
//         第 1/8 秒各触发一波 ForcePanicEvent -> 守满后 ForceSpawn 4 件套补给箱。
// 防软锁：全员连续离开 6 秒复位回待机（8 秒冷却后可无限重试）；补给只发一次；
//         全部为点实体与 VScript，不新增任何阻挡几何，主路径与 NAV 不受影响。
// 代码与注释全部中文；游戏内 say 文案用 ASCII，避免控制台编码乱码。

// ---- 运行时读取的坐标（首帧由 outdoor_mech_zone 点实体写入）----
R697_BX <- 0.0;             // 守点中心 X
R697_BY <- 0.0;             // 守点中心 Y
R697_FLOOR_Z <- 0.0;        // 守点区地面 Z（由 zone.z - 36 反推，玩家原点约在脚底上方 36u）
R697_ZONE_R <- 120.0;       // 触发/守点区圆形半径（直径 240u，落在 45m 宽道路走廊内，路缘可绕行）
R697_ZONE_TOL <- 100.0;     // 高度容差，兼容海岛/麦田地形起伏，避免误触高台/水田下层
R697_HOLD_NEED <- 16.0;     // 守点总时长（秒）
R697_LEAVE_RESET <- 6.0;    // 连续离开多少秒判定复位
R697_RETRY_CD <- 8.0;       // 复位后的重试冷却（秒）
R697_REWARD_RADIUS <- 360.0; // 奖励统计半径，覆盖 4 件奖励实际落点

// ---- 运行时状态 ----
R697_READY <- false;        // 首帧坐标是否初始化完成
R697_STATE <- "IDLE";       // IDLE / ACTIVE / DONE / DISABLED
R697_LAST <- 0.0;
R697_HOLD <- 0.0;
R697_OUTSIDE_SINCE <- -1.0;
R697_RETRY_AT <- 0.0;
R697_WAVES <- 0;
R697_WAVE1_CHECK <- -1.0;
R697_WAVE2_CHECK <- -1.0;
R697_VERIFY_AT <- -1.0;
R697_VERIFY_DONE <- false;
R697_RESET_COUNT <- 0;
R697_BASE_REWARD <- 0;      // 首帧补给点附近既有可拾取物基线，用于证明新增 4 件奖励
R697_WAIT_START <- -1.0;    // 等待 outdoor_mech_zone 装配的起始时间，超时则禁用本机关

// 通过 point_servercommand 发送服务器提示；EntFire 必须正好 5 个参数
function R697_OutdoorSay(text)
{
	EntFire("outdoor_mech_cmd", "Command", "say " + text, 0, null);
}

// 直接把 m_clrRender 写成 RGBA 小端打包整型（alpha 固定 255）。
// 源码依据（R656 实机排查）：Color*Value 输入会把 alpha 清零导致精灵完全透明；
// 因此必须用 NetProps 直接写 m_clrRender，并同步写回 m_nBrightness=255。
// 255<<24 超有符号 int32，用等价偏移 -16777216 表示 0xFF000000。
// 【R694 安全加固】把颜色通道限制在 0..255：打包公式越界会进位串色甚至清掉 alpha。
function R697_ClampByte(v)
{
	local n = v;
	if (n < 0) n = 0;
	if (n > 255) n = 255;
	return n;
}

function R697_SetSpriteRGBA(entName, r, g, b)
{
	local cr = R697_ClampByte(r);
	local cg = R697_ClampByte(g);
	local cb = R697_ClampByte(b);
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

// 切换气象站信标灯颜色：琥珀=待机，红=守点，绿=完成
function R697_OutdoorBeacon(r, g, b)
{
	R697_SetSpriteRGBA("outdoor_mech_beacon", r, g, b);
}

// 返回守点区内的任意一名存活玩家；无则返回 null
function R697_PlayerInZone()
{
	local p = null;
	local z0 = R697_FLOOR_Z + 36.0;   // 玩家原点约在脚底上方 36u
	while ((p = Entities.FindByClassname(p, "player")) != null)
	{
		local hp = 100;
		try { hp = p.GetHealth(); } catch (eHp) { hp = 100; }
		if (hp <= 0) continue;
		// 【R697 修正】L4D2 中特感/感染者也共用 player 类名；守点只认幸存者团队（team=2），
		// 否则尸潮中的 Charger/Spitter 等闯入圆区会被误当成玩家，阻止离区 RESET 或误触发机关。
		// 沿用 R275 实机验证过的 GetTeam() 接口；查询异常时保守按幸存者处理，保持兼容。
		local team = 2;
		try { team = p.GetTeam(); } catch (eTeam) { team = 2; }
		if (team != 2) continue;
		local o = p.GetOrigin();
		local dx = o.x - R697_BX;
		local dy = o.y - R697_BY;
		if (dx * dx + dy * dy <= R697_ZONE_R * R697_ZONE_R
			&& o.z >= z0 - R697_ZONE_TOL && o.z <= z0 + R697_ZONE_TOL)
		{
			return p;
		}
	}
	return null;
}

// 统计气象站附近既有可拾取补给数（生成器与导演池各类补给形式都计入）
function R697_CountReward()
{
	local classes = ["weapon_autoshotgun", "weapon_rifle", "weapon_ammo_spawn", "weapon_ammo",
		"weapon_first_aid_kit_spawn", "weapon_first_aid_kit",
		"weapon_pipe_bomb_spawn", "weapon_pipe_bomb"];
	local total = 0;
	foreach (cls in classes)
	{
		local e = null;
		while ((e = Entities.FindByClassname(e, cls)) != null)
		{
			local o = e.GetOrigin();
			local dx = o.x - R697_BX;
			local dy = o.y - R697_BY;
			if (dx * dx + dy * dy <= R697_REWARD_RADIUS * R697_REWARD_RADIUS
				&& o.z >= R697_FLOOR_Z - 80.0 && o.z <= R697_FLOOR_Z + 200.0)
			{
				total++;
			}
		}
	}
	return total;
}

// 统计当前普通感染者数量：波次后 6 秒采样（导演生成有 1~4 秒延迟，沿用 R696 实机校准）
function R697_CountInfected()
{
	local n = 0;
	local e = null;
	while ((e = Entities.FindByClassname(e, "infected")) != null) n++;
	return n;
}

// 引擎回调必须写成可变参数（零参会报参数个数错误）
function OnPostSpawn(...)
{
	R697_READY = false;
	R697_STATE = "IDLE";
	R697_LAST = Time();
	R697_HOLD = 0.0;
	R697_OUTSIDE_SINCE = -1.0;
	R697_RETRY_AT = 0.0;
	R697_WAVES = 0;
	R697_WAVE1_CHECK = -1.0;
	R697_WAVE2_CHECK = -1.0;
	R697_VERIFY_AT = -1.0;
	R697_VERIFY_DONE = false;
	R697_RESET_COUNT = 0;
	R697_BASE_REWARD = 0;
	R697_WAIT_START = -1.0;
	AddThinkToEnt(self, "R697_OutdoorThink");
	printl("[R697][OUTDOOR] script_loaded");
}

// 主循环：每 0.15 秒推进一次状态
function R697_OutdoorThink(...)
{
	local now = Time();
	if (!R697_READY)
	{
		local zone = Entities.FindByName(null, "outdoor_mech_zone");
		if (zone == null)
		{
			// 首帧等待世界实体装配；连续 10 秒仍找不到锚点则禁用本机关，避免空转
			if (R697_WAIT_START < 0.0) R697_WAIT_START = now;
			if (now - R697_WAIT_START >= 10.0)
			{
				R697_READY = true;
				R697_STATE = "DISABLED";
				R697_LAST = now;
				printl("[R697][OUTDOOR] state=DISABLED reason=missing_zone");
			}
			return 0.15;
		}
		R697_WAIT_START = -1.0;
		local zo = zone.GetOrigin();
		R697_BX = zo.x;
		R697_BY = zo.y;
		R697_FLOOR_Z = zo.z - 36.0;
		R697_READY = true;
		R697_LAST = now;
		R697_BASE_REWARD = R697_CountReward();
		R697_OutdoorBeacon(255, 160, 48);   // 待机琥珀色
		printl("[R697][OUTDOOR] state=IDLE ready=1 center=" + R697_BX.tostring() + "," + R697_BY.tostring() + "," + R697_FLOOR_Z.tostring() + " hold=" + R697_HOLD_NEED.tostring() + " base_reward=" + R697_BASE_REWARD.tostring());
		return 0.2;
	}
	local dt = now - R697_LAST;
	if (dt < 0.0) dt = 0.0;
	if (dt > 0.6) dt = 0.2;              // 掉帧保护，防止单帧把计时器推飞
	R697_LAST = now;

	// 波次实证：触发后 6 秒记录普通感染者数量
	if (R697_WAVE1_CHECK > 0.0 && now >= R697_WAVE1_CHECK)
	{
		R697_WAVE1_CHECK = -1.0;
		printl("[R697][OUTDOOR] wave=1 infected=" + R697_CountInfected().tostring());
	}
	if (R697_WAVE2_CHECK > 0.0 && now >= R697_WAVE2_CHECK)
	{
		R697_WAVE2_CHECK = -1.0;
		printl("[R697][OUTDOOR] wave=2 infected=" + R697_CountInfected().tostring());
	}

	if (R697_STATE == "DISABLED") return 0.5;

	if (R697_STATE == "DONE")
	{
		if (!R697_VERIFY_DONE && R697_VERIFY_AT > 0.0 && now >= R697_VERIFY_AT)
		{
			R697_VERIFY_DONE = true;
			local total = R697_CountReward();
			local delta = total - R697_BASE_REWARD;
			printl("[R697][OUTDOOR] state=DONE reward_spawn_requested=1 reward_entities=" + delta.tostring() + " nearby_total=" + total.tostring() + " result=" + (delta >= 4 ? "PASS" : "FAIL"));
		}
		return 0.25;
	}

	if (R697_STATE == "IDLE")
	{
		if (now < R697_RETRY_AT) return 0.2;
		if (R697_PlayerInZone() != null)
		{
			R697_STATE = "ACTIVE";
			R697_HOLD = 0.0;
			R697_OUTSIDE_SINCE = -1.0;
			R697_WAVES = 0;
			R697_OutdoorBeacon(255, 72, 48);   // 激活红色
			EntFire("outdoor_mech_alarm", "PlaySound", "", 0, null);
			EntFire("outdoor_mech_shake", "StartShake", "", 0, null);
			R697_OutdoorSay("[OUTDOOR] Emergency weather station armed! Hold the clearing for 16s for the supply drop.");
			printl("[R697][OUTDOOR] state=ACTIVE hold=0 waves=0");
		}
		return 0.15;
	}

	// ACTIVE：区内有人才累计守点时间；所有人连续离开 6 秒则复位
	if (R697_PlayerInZone() != null)
	{
		R697_HOLD += dt;
		R697_OUTSIDE_SINCE = -1.0;
	}
	else
	{
		if (R697_OUTSIDE_SINCE < 0.0)
		{
			R697_OUTSIDE_SINCE = now;
		}
		else if (now - R697_OUTSIDE_SINCE >= R697_LEAVE_RESET)
		{
			R697_STATE = "IDLE";
			R697_HOLD = 0.0;
			R697_OUTSIDE_SINCE = -1.0;
			R697_RETRY_AT = now + R697_RETRY_CD;
			R697_RESET_COUNT++;
			R697_OutdoorBeacon(255, 160, 48);
			R697_OutdoorSay("[OUTDOOR] Signal lost. Station resets in 8s - return to retry.");
			printl("[R697][OUTDOOR] state=RESET reason=left_zone resets=" + R697_RESET_COUNT.tostring());
			return 0.2;
		}
	}

	// 第 1 秒与第 8 秒两波强制事件（官方 info_director 的 ForcePanicEvent 输入，必定放行）
	if (R697_WAVES < 1 && R697_HOLD >= 1.0)
	{
		R697_WAVES = 1;
		EntFire("director", "ForcePanicEvent", "", 0, null);
		R697_WAVE1_CHECK = now + 6.0;
		R697_OutdoorSay("[OUTDOOR] Wave incoming! Stay in the station zone.");
		printl("[R697][OUTDOOR] wave=1 fired hold=" + R697_HOLD.tostring());
	}
	if (R697_WAVES < 2 && R697_HOLD >= 8.0)
	{
		R697_WAVES = 2;
		EntFire("director", "ForcePanicEvent", "", 0, null);
		EntFire("outdoor_mech_shake", "StartShake", "", 0, null);
		R697_WAVE2_CHECK = now + 6.0;
		printl("[R697][OUTDOOR] wave=2 fired hold=" + R697_HOLD.tostring());
	}

	// 守满 16 秒：一次 ForceSpawn 投放补给箱；状态置 DONE 后永久不再触发
	if (R697_HOLD >= R697_HOLD_NEED)
	{
		R697_STATE = "DONE";
		R697_OUTSIDE_SINCE = -1.0;
		EntFire("outdoor_mech_maker", "ForceSpawn", "", 0, null);
		EntFire("outdoor_mech_bell", "PlaySound", "", 0, null);
		R697_OutdoorBeacon(96, 255, 120);
		R697_OutdoorSay("[OUTDOOR] Signal locked! Weather cache unlocked.");
		R697_VERIFY_AT = now + 0.8;
		printl("[R697][OUTDOOR] state=DONE hold=" + R697_HOLD.tostring() + " waves=" + R697_WAVES.tostring());
	}
	return 0.15;
}
