// outdoor_gameplay.nut —— R697 户外双战役机关层：路线中段「野地应急气象站」守点
// island / wheat 两个战役共 6 张图逐字节共用本脚本；中心坐标运行时从
// VMF 的 outdoor_mech_zone 点实体读取，不依赖关卡名。
// 【R719】新增守点安全闸：按运行时锚点匹配 island/wheat 六图的 0x40 盒表，全员离开后再放波。
// 【R720】所有 player 遍历统一执行 R720_IsLiveSurvivor（IsSurvivor 主口径 + GetTeam 兜底）。
// 【R721】helper 兜底首次诊断日志；ACTIVE/RESET 清零 R719_SAFE_SINCE 防跨回合跳过 0.5s 稳定窗。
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

// 返回守点区内的任意一名存活玩家；无则返回 null
function R697_PlayerInZone()
{
	local p = null;
	local z0 = R697_FLOOR_Z + 36.0;   // 玩家原点约在脚底上方 36u
	while ((p = Entities.FindByClassname(p, "player")) != null)
	{
		// 【R720】旧 GetTeam()!=2 在本机因接口不可用退化成放行；改用 IsSurvivor 主口径 + GetTeam 兜底
		if (!R720_IsLiveSurvivor(p)) continue;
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


// 【R719 通用 0x40 安全闸】官方 ForcePanicEvent 在任意存活幸存者处于 SPAWN_FINALE(0x40) 区时会走空
// battlefield 刷怪集，导致 Empty spawn area set 刷屏、pending 不清并整回合停刷。这里复用 R718
// 已验证的轴对齐盒点检（x/y 闭区间，z 下容差 24、上容差 72，覆盖台阶/跳跃与玩家原点偏移），
// 仅在持有 0x40 盒表的地图上启用；c1/c2 等无 0x40 图直接放行（trigger_finale 开关或空表）。
R719_Z_TOL_DOWN <- 24.0;
R719_Z_TOL_UP <- 72.0;
R719_WAVE_GAP <- 3.05;       // 官方 StartPanicEvent 3.0s 节流 + 0.05s 余量
R719_SAFE_SETTLE <- 0.5;     // 全员离开 0x40 后需连续安全 0.5s 再放波，等引擎 lastKnownArea 刷新，防传送/切区同帧误判
R719_SAFE_SINCE <- -1.0;     // 当前连续安全的起始时刻（-1=不满足）
R719_LAST_WAVE_AT <- -100.0; // 上一波真正送入导演的时刻（OnPostSpawn 重置）
R719_GUARD_TABLES <- [
    [2.8, -45.6, 736.1, [
        [2225.0, 2350.0, 1625.0, 1750.0, 528.031, 578.829]
], "island_c1"],
    [-406.4, 1489.3, 701.8, [
        [-3050.0, -3025.0, -225.0, -150.0, 676.031, 677.661],
        [-3050.0, -2975.0, -150.0, -50.0, 676.031, 677.661],
        [-3150.0, -3100.0, -125.0, -25.0, 676.322, 697.173]
], "island_c2"],
    [-334.1, 1611.9, 664.5, [
        [-4025.0, -3925.0, 75.0, 125.0, 1177.031, 1177.031],
        [-4000.0, -3925.0, 50.0, 75.0, 1177.031, 1177.031]
], "island_c3"],
    [236.7, -535.5, 375.9, [
        [3300.0, 3525.0, 250.0, 550.0, 544.274, 606.176],
        [3275.0, 3375.0, 125.0, 225.0, 556.031, 556.036]
], "wheat_c1"],
    [-305.1, 1161.5, 310.6, [
        [2875.0, 3175.0, 2700.0, 3025.0, 487.031, 489.465]
], "wheat_c2"],
    [373.1, 622.2, 333.5, [
        [3250.0, 3525.0, -225.0, -125.0, 508.031, 509.725],
        [3250.0, 3600.0, -125.0, 50.0, 508.031, 509.725]
], "wheat_c3"]
];

R719_GUARD_BOXES <- [];

// 【R719】按守点锚点中心（运行时由 *_mech_zone 读取）选择当前地图的 0x40 盒表。
// 不依赖关卡名接口：每张图的守点锚点坐标唯一，容差 2u 吸收 VMF/运行时浮点舍入；
// 若未来地图挪动锚点导致无表匹配，则记录 NO_TABLE 并退化为旧行为（不压制波次），避免误伤新图。
function R719_SelectGuardTable()
{
	local n = R719_GUARD_TABLES.len();
	for (local i = 0; i < n; i++)
	{
		local r = R719_GUARD_TABLES[i];
		local dx = R697_BX - r[0];
		local dy = R697_BY - r[1];
		local dz = R697_FLOOR_Z - r[2];
		if (dx > -2.0 && dx < 2.0 && dy > -2.0 && dy < 2.0 && dz > -2.0 && dz < 2.0)
		{
			R719_GUARD_BOXES = r[3];
			printl("[R719][GUARD] selected=" + r[4].tostring() + " boxes=" + R719_GUARD_BOXES.len().tostring());
			return;
		}
	}
	R719_GUARD_BOXES = [];
	printl("[R719][GUARD] selected=NO_TABLE bx=" + R697_BX.tostring() + " by=" + R697_BY.tostring() + " floor_z=" + R697_FLOOR_Z.tostring());
}

// 玩家原点是否落入任一 0x40 覆盖盒
function R719_PointInDangerBox(o)
{
	local n = R719_GUARD_BOXES.len();
	for (local i = 0; i < n; i++)
	{
		local b = R719_GUARD_BOXES[i];
		if (o.x >= b[0] && o.x <= b[1] && o.y >= b[2] && o.y <= b[3]
			&& o.z >= b[4] - R719_Z_TOL_DOWN && o.z <= b[5] + R719_Z_TOL_UP)
		{
			return true;
		}
	}
	return false;
}

// 全员（仅存活幸存者 team=2，排除共用 player 类名的特感）是否都在 0x40 危险区之外
function R719_AllSurvivorsOutsideDanger()
{
	if (R719_GUARD_BOXES.len() == 0) return true;
	local p = null;
	while ((p = Entities.FindByClassname(p, "player")) != null)
	{
		// 【R720】统一走 R720_IsLiveSurvivor：IsSurvivor 主口径 + GetTeam 兜底
		if (!R720_IsLiveSurvivor(p)) continue;
		if (R719_PointInDangerBox(p.GetOrigin())) return false;
	}
	return true;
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
	R719_LAST_WAVE_AT = -100.0;
	R719_SAFE_SINCE = -1.0;
	AddThinkToEnt(self, "R697_OutdoorThink");
	printl("[R697][OUTDOOR] script_loaded r719_guard=0x40boxes wave_gap=3.05 settle=0.5 r720_survivor=1 r721_fix=1");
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
		R719_SelectGuardTable();
		R697_READY = true;
		R697_LAST = now;
		R697_BASE_REWARD = R697_CountReward();
		R697_OutdoorBeacon(255, 160, 48);   // 待机琥珀色
		printl("[R697][OUTDOOR] state=IDLE ready=1 center=" + R697_BX.tostring() + "," + R697_BY.tostring() + "," + R697_FLOOR_Z.tostring() + " hold=" + R697_HOLD_NEED.tostring() + " base_reward=" + R697_BASE_REWARD.tostring() + " guard_boxes=" + R719_GUARD_BOXES.len().tostring());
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
			R719_SAFE_SINCE = -1.0;   // 【R721】新回合重新累计 0.5s 安全稳定窗，避免沿用旧时间戳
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
			R719_SAFE_SINCE = -1.0;   // 【R721】复位时清掉上一回合安全起始时刻
			R697_RETRY_AT = now + R697_RETRY_CD;
			R697_RESET_COUNT++;
			R697_OutdoorBeacon(255, 160, 48);
			R697_OutdoorSay("[OUTDOOR] Signal lost. Station resets in 8s - return to retry.");
			printl("[R697][OUTDOOR] state=RESET reason=left_zone resets=" + R697_RESET_COUNT.tostring());
			return 0.2;
		}
	}

	// 【R719 安全闸】第 1 秒与第 8 秒两波 ForcePanicEvent：仅当全员都不在 0x40 危险区时放行；
	// 两波之间至少隔 R719_WAVE_GAP（3.05s），同一 tick 用 else-if 只发一波，避免导演节流吞第 2 波。
	local r719SafeNow = R719_AllSurvivorsOutsideDanger();
	if (r719SafeNow)
	{
		if (R719_SAFE_SINCE < 0.0) R719_SAFE_SINCE = now;
	}
	else
	{
		R719_SAFE_SINCE = -1.0;
	}
	local r719Settled = r719SafeNow && R719_SAFE_SINCE >= 0.0 && (now - R719_SAFE_SINCE) >= R719_SAFE_SETTLE;
	local r719GapOk = (now - R719_LAST_WAVE_AT) >= R719_WAVE_GAP;
	if (r719Settled && r719GapOk)
	{
		if (R697_WAVES < 1 && R697_HOLD >= 1.0)
		{
			R697_WAVES = 1;
			R719_LAST_WAVE_AT = now;
			EntFire("director", "ForcePanicEvent", "", 0, null);
			R697_WAVE1_CHECK = now + 6.0;
			R697_OutdoorSay("[OUTDOOR] Wave incoming! Stay in the station zone.");
			printl("[R697][OUTDOOR] wave=1 fired hold=" + R697_HOLD.tostring());
		}
		else if (R697_WAVES < 2 && R697_HOLD >= 8.0)
		{
			R697_WAVES = 2;
			R719_LAST_WAVE_AT = now;
			EntFire("director", "ForcePanicEvent", "", 0, null);
			EntFire("outdoor_mech_shake", "StartShake", "", 0, null);
			R697_WAVE2_CHECK = now + 6.0;
			printl("[R697][OUTDOOR] wave=2 fired hold=" + R697_HOLD.tostring());
		}
	}

	// 守满 16 秒：一次 ForceSpawn 投放补给箱；状态置 DONE 后永久不再触发。
	// 【R719】若第 1 波刚在 16 秒前 3.05 秒内补发，最多再等 R719_WAVE_GAP 把第 2 波按节流间隔真实送出；
	// 若队友始终留在 0x40 危险区导致波次被压，到 16+3.05s 仍照常发奖励并如实记录 waves 数。
	if (R697_HOLD >= R697_HOLD_NEED)
	{
		local r719WaitWave2 = (R697_WAVES == 1 && (now - R719_LAST_WAVE_AT) < R719_WAVE_GAP && R697_HOLD < R697_HOLD_NEED + R719_WAVE_GAP);
		if (!r719WaitWave2)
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
	}
	return 0.15;
}
