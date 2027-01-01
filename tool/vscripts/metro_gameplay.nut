// metro_gameplay.nut —— R661 地铁机关层：枢纽 B2「应急供电闸」守点
// 三关共用逐字节同一份脚本；坐标从 VMF 的 metro_mech_zone 实体读取，不依赖关卡名。
// 【R719】新增守点安全闸：带 metro_c3 的 0x40 静态盒表，并用 trigger_finale 存在性旁路 c1/c2。
// 【R720】统一 IsSurvivor 过滤；补齐锚点缺失 10s DISABLED 兜底与 BASE_REWARD 奖励基线自证。
// 【R721】helper 兜底首次诊断日志；ACTIVE/RESET 清零 R719_SAFE_SINCE 防跨回合跳过 0.5s 稳定窗。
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
R661_STATE <- "IDLE";       // IDLE / ACTIVE / DONE / DISABLED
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
R661_BASE_REWARD <- 0;      // 【R720】首帧奖励点附近既有可拾取物基线，用于证明新增 4 件奖励
R661_WAIT_START <- -1.0;    // 【R720】等待 metro_mech_zone 装配的起始时间，10s 超时禁用本机关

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

// 返回供电闸守点区内的任意一名存活玩家；无则返回 null
function R661_PlayerInZone()
{
	local p = null;
	local z0 = R661_FLOOR_Z + 36.0;   // 玩家原点约在脚底上方 36u
	while ((p = Entities.FindByClassname(p, "player")) != null)
	{
		// 【R720】守点/复位只认存活幸存者，排除共用 player 类名的特感/Tank
		if (!R720_IsLiveSurvivor(p)) continue;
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
R719_GUARD_BOXES <- [
    [3500.0, 4350.0, 2875.0, 2950.0, -767.969, -745.969],
    [3500.0, 4625.0, 2850.0, 2875.0, -767.969, -745.969],
    [3850.0, 4050.0, 2225.0, 2300.0, -767.969, -745.969],
    [3875.0, 4025.0, 2300.0, 2375.0, -767.969, -745.969],
    [3875.0, 4050.0, 1900.0, 2225.0, -767.969, -745.969],
    [4375.0, 4600.0, 2900.0, 2925.0, -767.969, -745.969],
    [4375.0, 4625.0, 2875.0, 2900.0, -767.969, -745.969],
    [4525.0, 4575.0, 2800.0, 2850.0, -767.969, -745.969],
    [4550.0, 4575.0, 2925.0, 2950.0, -767.969, -745.969],
    [4775.0, 4975.0, 2850.0, 2950.0, -767.969, -745.969],
    [4600.0, 4775.0, 2900.0, 2925.0, -765.969, -763.969],
    [4625.0, 4775.0, 2850.0, 2900.0, -765.969, -763.969],
    [4350.0, 4375.0, 2875.0, 2925.0, -763.969, -763.969],
    [4525.0, 4575.0, 2775.0, 2800.0, -756.969, -734.969],
    [4550.0, 4575.0, 2725.0, 2775.0, -756.969, -734.969],
    [4400.0, 4725.0, 2975.0, 3300.0, -747.969, -747.969],
    [4550.0, 4575.0, 2950.0, 2975.0, -747.969, -747.969],
    [3875.0, 4025.0, 2375.0, 2425.0, -745.969, -723.969],
    [3925.0, 4025.0, 2425.0, 2450.0, -745.969, -723.969],
    [4025.0, 4050.0, 2425.0, 2450.0, -734.969, -723.969],
    [4500.0, 4600.0, 2675.0, 2725.0, -734.969, -723.969],
    [3500.0, 3675.0, 3275.0, 3325.0, -723.969, -717.969],
    [3500.0, 4050.0, 3125.0, 3275.0, -723.969, -717.969],
    [3600.0, 3675.0, 2475.0, 2525.0, -723.969, -717.969],
    [3600.0, 4050.0, 2525.0, 2750.0, -723.969, -717.969],
    [3600.0, 4050.0, 3050.0, 3125.0, -723.969, -717.969],
    [3625.0, 4350.0, 3000.0, 3025.0, -723.969, -717.969],
    [3650.0, 3850.0, 2325.0, 2475.0, -723.969, -717.969],
    [3650.0, 3850.0, 3325.0, 3350.0, -723.969, -717.969],
    [3650.0, 4800.0, 3450.0, 3475.0, -723.969, -717.969],
    [3725.0, 3850.0, 2475.0, 2525.0, -723.969, -717.969],
    [3725.0, 3850.0, 3275.0, 3325.0, -723.969, -717.969],
    [3825.0, 3850.0, 3350.0, 3375.0, -723.969, -717.969],
    [3825.0, 4050.0, 3375.0, 3425.0, -723.969, -717.969],
    [3825.0, 4675.0, 3425.0, 3450.0, -723.969, -717.969],
    [3900.0, 4000.0, 2750.0, 2775.0, -723.969, -717.969],
    [3900.0, 4000.0, 3025.0, 3050.0, -723.969, -717.969],
    [3900.0, 4050.0, 2500.0, 2525.0, -723.969, -717.969],
    [3900.0, 4050.0, 3350.0, 3375.0, -723.969, -717.969],
    [3925.0, 3975.0, 2775.0, 2825.0, -723.969, -717.969],
    [3925.0, 4050.0, 2450.0, 2475.0, -723.969, -717.969],
    [3925.0, 4050.0, 3275.0, 3350.0, -723.969, -717.969],
    [3925.0, 4300.0, 2475.0, 2500.0, -723.969, -717.969],
    [4050.0, 4825.0, 2325.0, 2375.0, -723.969, -717.969],
    [4100.0, 4300.0, 2450.0, 2475.0, -723.969, -717.969],
    [4100.0, 4325.0, 2425.0, 2450.0, -723.969, -717.969],
    [4100.0, 4325.0, 2500.0, 2525.0, -723.969, -717.969],
    [4100.0, 4350.0, 3050.0, 3350.0, -723.969, -717.969],
    [4100.0, 4425.0, 2725.0, 2750.0, -723.969, -717.969],
    [4100.0, 4500.0, 2675.0, 2725.0, -723.969, -717.969],
    [4100.0, 4675.0, 3350.0, 3425.0, -723.969, -717.969],
    [4100.0, 4825.0, 2375.0, 2425.0, -723.969, -717.969],
    [4100.0, 4950.0, 2525.0, 2675.0, -723.969, -717.969],
    [4150.0, 4250.0, 2750.0, 2775.0, -723.969, -717.969],
    [4150.0, 4250.0, 3025.0, 3050.0, -723.969, -717.969],
    [4175.0, 4225.0, 2775.0, 2825.0, -723.969, -717.969],
    [4225.0, 4350.0, 2975.0, 3000.0, -723.969, -717.969],
    [4375.0, 4775.0, 2425.0, 2525.0, -723.969, -717.969],
    [4475.0, 4500.0, 2725.0, 2775.0, -723.969, -717.969],
    [4600.0, 4950.0, 2675.0, 2725.0, -723.969, -717.969],
    [4625.0, 4675.0, 2725.0, 2750.0, -723.969, -717.969],
    [4725.0, 4750.0, 2725.0, 2775.0, -723.969, -717.969],
    [4775.0, 4875.0, 2975.0, 3025.0, -723.969, -717.969],
    [4775.0, 4875.0, 3050.0, 3275.0, -723.969, -717.969],
    [3625.0, 3925.0, 2775.0, 2825.0, -720.969, -717.969],
    [3650.0, 4225.0, 2975.0, 3000.0, -720.969, -717.969],
    [3975.0, 4175.0, 2775.0, 2825.0, -720.969, -717.969],
    [4225.0, 4500.0, 2775.0, 2825.0, -720.969, -717.969],
    [4600.0, 4875.0, 2775.0, 2825.0, -720.969, -717.969]
];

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
	if (Entities.FindByClassname(null, "trigger_finale") == null) return true;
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
	R661_BASE_REWARD = 0;
	R661_WAIT_START = -1.0;
	R719_LAST_WAVE_AT = -100.0;
	R719_SAFE_SINCE = -1.0;
	AddThinkToEnt(self, "R661_MetroThink");
	printl("[R661][METRO] script_loaded r719_guard=0x40boxes wave_gap=3.05 settle=0.5 r720_survivor=1 r721_fix=1");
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
			// 【R720】首帧等待世界实体装配；连续 10 秒仍找不到锚点则禁用本机关，避免永久静默空转
			if (R661_WAIT_START < 0.0) R661_WAIT_START = now;
			if (now - R661_WAIT_START >= 10.0)
			{
				R661_READY = true;
				R661_STATE = "DISABLED";
				R661_LAST = now;
				printl("[R661][METRO] state=DISABLED reason=missing_zone");
			}
			return 0.15;
		}
		R661_WAIT_START = -1.0;
		local zo = zone.GetOrigin();
		R661_BX = zo.x;
		R661_BY = zo.y;
		R661_FLOOR_Z = zo.z - 36.0;
		R661_READY = true;
		R661_LAST = now;
		// 【R720】首帧采集奖励基线，避免附近既有补给把 4 件奖励自证顶成假 PASS
		R661_BASE_REWARD = R661_CountReward();
		R661_MetroBeacon(255, 160, 48);   // 待机琥珀色
		printl("[R661][METRO] state=IDLE ready=1 center=" + R661_BX.tostring() + "," + R661_BY.tostring() + "," + R661_FLOOR_Z.tostring() + " hold=" + R661_HOLD_NEED.tostring() + " base_reward=" + R661_BASE_REWARD.tostring() + " guard_boxes=" + R719_GUARD_BOXES.len().tostring());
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

	if (R661_STATE == "DISABLED") return 0.5;

	if (R661_STATE == "DONE")
	{
		if (!R661_VERIFY_DONE && R661_VERIFY_AT > 0.0 && now >= R661_VERIFY_AT)
		{
			R661_VERIFY_DONE = true;
			// 【R720】奖励自证改用相对基线的增量 delta（与 city/outdoor 同口径），并保留 nearby_total 便于核对
			local total = R661_CountReward();
			local delta = total - R661_BASE_REWARD;
			printl("[R661][METRO] state=DONE reward_spawn_requested=1 reward_entities=" + delta.tostring() + " nearby_total=" + total.tostring() + " result=" + (delta >= 4 ? "PASS" : "FAIL"));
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
			R719_SAFE_SINCE = -1.0;   // 【R721】新回合重新累计 0.5s 安全稳定窗，避免沿用旧时间戳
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
			R719_SAFE_SINCE = -1.0;   // 【R721】复位时清掉上一回合安全起始时刻
			R661_RETRY_AT = now + R661_RETRY_CD;
			R661_RESET_COUNT++;
			R661_MetroBeacon(255, 160, 48);
			R661_MetroSay("[METRO] Relay tripped. Reset in 8s - return to retry.");
			printl("[R661][METRO] state=RESET reason=left_zone resets=" + R661_RESET_COUNT.tostring());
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
		if (R661_WAVES < 1 && R661_HOLD >= 1.0)
		{
			R661_WAVES = 1;
			R719_LAST_WAVE_AT = now;
			EntFire("director", "ForcePanicEvent", "", 0, null);
			R661_WAVE1_CHECK = now + 6.0;
			R661_MetroSay("[METRO] Wave incoming! Stay in the relay zone.");
			printl("[R661][METRO] wave=1 fired hold=" + R661_HOLD.tostring());
		}
		else if (R661_WAVES < 2 && R661_HOLD >= 8.0)
		{
			R661_WAVES = 2;
			R719_LAST_WAVE_AT = now;
			EntFire("director", "ForcePanicEvent", "", 0, null);
			EntFire("metro_mech_shake", "StartShake", "", 0, null);
			R661_WAVE2_CHECK = now + 6.0;
			printl("[R661][METRO] wave=2 fired hold=" + R661_HOLD.tostring());
		}
	}

	// 守满 16 秒：一次 ForceSpawn 投放奖励箱；状态置 DONE 后永久不再触发。
	// 【R719】若第 1 波刚在 16 秒前 3.05 秒内补发，最多再等 R719_WAVE_GAP 把第 2 波按节流间隔真实送出；
	// 若队友始终留在 0x40 危险区导致波次被压，到 16+3.05s 仍照常发奖励并如实记录 waves 数。
	if (R661_HOLD >= R661_HOLD_NEED)
	{
		local r719WaitWave2 = (R661_WAVES == 1 && (now - R719_LAST_WAVE_AT) < R719_WAVE_GAP && R661_HOLD < R661_HOLD_NEED + R719_WAVE_GAP);
		if (!r719WaitWave2)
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
	}
	return 0.15;
}
