// city_gameplay.nut —— R696 城市双战役机关层：街道中段「应急信号塔」守点
// city / highrise 两个战役共 6 张图逐字节共用本脚本；中心坐标运行时从
// VMF 的 city_mech_zone 点实体读取，不依赖关卡名。
// 【R719】新增守点安全闸：带 city_c3/highrise_c3 的 0x40 静态盒表，并用 trigger_finale 存在性旁路 c1/c2。
// 【R720】所有 player 遍历统一执行 R720_IsLiveSurvivor（IsSurvivor 主口径 + GetTeam 兜底）。
// 【R721】helper 兜底首次诊断日志；ACTIVE/RESET 清零 R719_SAFE_SINCE 防跨回合跳过 0.5s 稳定窗。
// 机制链：玩家踏入信号塔守点区 -> 报警/震屏/提示 -> 16 秒守点，
//         第 1/8 秒各触发一波 ForcePanicEvent -> 守满后 ForceSpawn 4 件套奖励箱。
// 防软锁：全员连续离开 6 秒复位回待机（8 秒冷却后可无限重试）；奖励只发一次；
//         全部为点实体与 VScript，不新增任何阻挡几何，主路径与 NAV 不受影响。
// 代码与注释全部中文；游戏内 say 文案用 ASCII，避免控制台编码乱码。

// ---- 运行时读取的坐标（首帧由 city_mech_zone 点实体写入）----
R696_BX <- 0.0;             // 守点中心 X
R696_BY <- 0.0;             // 守点中心 Y
R696_FLOOR_Z <- 0.0;        // 守点区地面 Z（由 zone.z - 36 反推，玩家原点约在脚底上方 36u）
R696_ZONE_R <- 120.0;       // 触发/守点区圆形半径（直径 240u，落在车道半宽内，路缘可绕行、斜街不误扩）
R696_ZONE_TOL <- 100.0;     // 高度容差，兼容城市道路小坡度与路缘台阶，避免误触屋顶/地下
R696_HOLD_NEED <- 16.0;     // 守点总时长（秒）
R696_LEAVE_RESET <- 6.0;    // 连续离开多少秒判定复位
R696_RETRY_CD <- 8.0;       // 复位后的重试冷却（秒）
R696_REWARD_RADIUS <- 360.0; // 奖励统计半径，覆盖 4 件奖励实际落点

// ---- 运行时状态 ----
R696_READY <- false;        // 首帧坐标是否初始化完成
R696_STATE <- "IDLE";       // IDLE / ACTIVE / DONE / DISABLED
R696_LAST <- 0.0;
R696_HOLD <- 0.0;
R696_OUTSIDE_SINCE <- -1.0;
R696_RETRY_AT <- 0.0;
R696_WAVES <- 0;
R696_WAVE1_CHECK <- -1.0;
R696_WAVE2_CHECK <- -1.0;
R696_VERIFY_AT <- -1.0;
R696_VERIFY_DONE <- false;
R696_RESET_COUNT <- 0;
R696_BASE_REWARD <- 0;      // 首帧奖励点附近既有可拾取物基线，用于证明新增 4 件奖励
R696_WAIT_START <- -1.0;    // 等待 city_mech_zone 装配的起始时间，超时则禁用本机关

// 通过 point_servercommand 发送服务器提示；EntFire 必须正好 5 个参数
function R696_CitySay(text)
{
	EntFire("city_mech_cmd", "Command", "say " + text, 0, null);
}

// 直接把 m_clrRender 写成 RGBA 小端打包整型（alpha 固定 255）。
// 源码依据（R656 实机排查）：Color*Value 输入会把 alpha 清零导致精灵完全透明；
// 因此必须用 NetProps 直接写 m_clrRender，并同步写回 m_nBrightness=255。
// 255<<24 超有符号 int32，用等价偏移 -16777216 表示 0xFF000000。
// 【R694 安全加固】把颜色通道限制在 0..255：打包公式越界会进位串色甚至清掉 alpha。
function R696_ClampByte(v)
{
	local n = v;
	if (n < 0) n = 0;
	if (n > 255) n = 255;
	return n;
}

function R696_SetSpriteRGBA(entName, r, g, b)
{
	local cr = R696_ClampByte(r);
	local cg = R696_ClampByte(g);
	local cb = R696_ClampByte(b);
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

// 切换信号塔信标灯颜色：琥珀=待机，红=守点，绿=完成
function R696_CityBeacon(r, g, b)
{
	R696_SetSpriteRGBA("city_mech_beacon", r, g, b);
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
function R696_PlayerInZone()
{
	local p = null;
	local z0 = R696_FLOOR_Z + 36.0;   // 玩家原点约在脚底上方 36u
	while ((p = Entities.FindByClassname(p, "player")) != null)
	{
		// 【R720】守点/复位只认存活幸存者，排除共用 player 类名的特感/Tank
		if (!R720_IsLiveSurvivor(p)) continue;
		local o = p.GetOrigin();
		local dx = o.x - R696_BX;
		local dy = o.y - R696_BY;
		if (dx * dx + dy * dy <= R696_ZONE_R * R696_ZONE_R
			&& o.z >= z0 - R696_ZONE_TOL && o.z <= z0 + R696_ZONE_TOL)
		{
			return p;
		}
	}
	return null;
}

// 统计奖励点附近的补给实体数（生成器与导演池各类补给形式都计入）
function R696_CountReward()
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
			local dx = o.x - R696_BX;
			local dy = o.y - R696_BY;
			if (dx * dx + dy * dy <= R696_REWARD_RADIUS * R696_REWARD_RADIUS
				&& o.z >= R696_FLOOR_Z - 80.0 && o.z <= R696_FLOOR_Z + 200.0)
			{
				total++;
			}
		}
	}
	return total;
}

// 统计当前普通感染者数量：波次后 6 秒采样（导演生成有 1~4 秒延迟，R656 已实机校准）
function R696_CountInfected()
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
    [3450.0, 4075.0, 3225.0, 3250.0, 463.031, 483.031],
    [3450.0, 4125.0, 1425.0, 1700.0, 463.031, 483.031],
    [3450.0, 4150.0, 3250.0, 3275.0, 463.031, 483.031],
    [3450.0, 4775.0, 1700.0, 2125.0, 463.031, 483.031],
    [3450.0, 4925.0, 3275.0, 3350.0, 463.031, 483.031],
    [3700.0, 4775.0, 2125.0, 2225.0, 463.031, 483.031],
    [3725.0, 3775.0, 3125.0, 3150.0, 463.031, 483.031],
    [3850.0, 4775.0, 2225.0, 2275.0, 463.031, 483.031],
    [3900.0, 4775.0, 2275.0, 2300.0, 463.031, 483.031],
    [3950.0, 4775.0, 2300.0, 2325.0, 463.031, 483.031],
    [4025.0, 4775.0, 2325.0, 2350.0, 463.031, 483.031],
    [4100.0, 4775.0, 2350.0, 2375.0, 463.031, 483.031],
    [4150.0, 4775.0, 2375.0, 2400.0, 463.031, 483.031],
    [4225.0, 4925.0, 3250.0, 3275.0, 463.031, 483.031],
    [4250.0, 4925.0, 3225.0, 3250.0, 463.031, 483.031],
    [4275.0, 4425.0, 3100.0, 3150.0, 463.031, 483.031],
    [4300.0, 4425.0, 3025.0, 3100.0, 463.031, 483.031],
    [4325.0, 4425.0, 2975.0, 3025.0, 463.031, 483.031],
    [4350.0, 4425.0, 2900.0, 2975.0, 463.031, 483.031],
    [4375.0, 4425.0, 2825.0, 2900.0, 463.031, 483.031],
    [4400.0, 4425.0, 2800.0, 2825.0, 463.031, 483.031],
    [4400.0, 4775.0, 2400.0, 2475.0, 463.031, 483.031],
    [4400.0, 4775.0, 2775.0, 2800.0, 463.031, 483.031],
    [4425.0, 4775.0, 2475.0, 2500.0, 463.031, 483.031],
    [4425.0, 4775.0, 2700.0, 2775.0, 463.031, 483.031],
    [4450.0, 4775.0, 2625.0, 2700.0, 463.031, 483.031],
    [4475.0, 4775.0, 2575.0, 2625.0, 463.031, 483.031],
    [4500.0, 4775.0, 2500.0, 2575.0, 463.031, 483.031],
    [4625.0, 4650.0, 2800.0, 2825.0, 463.031, 483.031],
    [4850.0, 4925.0, 2100.0, 3225.0, 463.031, 483.031],
    [3700.0, 3825.0, 3050.0, 3075.0, 483.031, 501.031],
    [3725.0, 3750.0, 3000.0, 3025.0, 483.031, 501.031],
    [3725.0, 3825.0, 3025.0, 3050.0, 483.031, 501.031],
    [3750.0, 4350.0, 2825.0, 2850.0, 483.031, 501.031],
    [3775.0, 4350.0, 2725.0, 2750.0, 483.031, 501.031],
    [3775.0, 4350.0, 2800.0, 2825.0, 483.031, 501.031],
    [3775.0, 4375.0, 2750.0, 2800.0, 483.031, 501.031],
    [3800.0, 3825.0, 2350.0, 2375.0, 483.031, 501.031],
    [3800.0, 3925.0, 2325.0, 2350.0, 483.031, 501.031],
    [3800.0, 3950.0, 2675.0, 2725.0, 483.031, 501.031],
    [3800.0, 4350.0, 2850.0, 2875.0, 483.031, 501.031],
    [3825.0, 3950.0, 2600.0, 2675.0, 483.031, 501.031],
    [3825.0, 3950.0, 3075.0, 3100.0, 483.031, 501.031],
    [3825.0, 4025.0, 3100.0, 3125.0, 483.031, 501.031],
    [3850.0, 3875.0, 2300.0, 2325.0, 483.031, 501.031],
    [3875.0, 3950.0, 2575.0, 2600.0, 483.031, 501.031],
    [3875.0, 4000.0, 2350.0, 2375.0, 483.031, 501.031],
    [3875.0, 4075.0, 2375.0, 2400.0, 483.031, 501.031],
    [3875.0, 4325.0, 2875.0, 2900.0, 483.031, 501.031],
    [3900.0, 4025.0, 3125.0, 3150.0, 483.031, 501.031],
    [3950.0, 4325.0, 2900.0, 2925.0, 483.031, 501.031],
    [4000.0, 4025.0, 2425.0, 2450.0, 483.031, 501.031],
    [4000.0, 4075.0, 2400.0, 2425.0, 483.031, 501.031],
    [4025.0, 4325.0, 2925.0, 2950.0, 483.031, 501.031],
    [4075.0, 4125.0, 2425.0, 2450.0, 483.031, 501.031],
    [4075.0, 4300.0, 2950.0, 2975.0, 483.031, 501.031],
    [4100.0, 4125.0, 2400.0, 2425.0, 483.031, 501.031],
    [4150.0, 4300.0, 2975.0, 3000.0, 483.031, 501.031],
    [4175.0, 4200.0, 3225.0, 3250.0, 483.031, 501.031],
    [4225.0, 4275.0, 3000.0, 3025.0, 483.031, 501.031],
    [4400.0, 4450.0, 2550.0, 2600.0, 483.031, 501.031],
    [4400.0, 4475.0, 2525.0, 2550.0, 483.031, 501.031],
    [4475.0, 4775.0, 2850.0, 3150.0, 483.031, 501.031],
    [4625.0, 4650.0, 2825.0, 2850.0, 483.031, 501.031],
    [3825.0, 3875.0, 2350.0, 2375.0, 483.272, 501.031],
    [4025.0, 4075.0, 3125.0, 3150.0, 483.532, 501.031],
    [4025.0, 4075.0, 2425.0, 2450.0, 483.553, 501.031],
    [3825.0, 3875.0, 3050.0, 3075.0, 483.826, 501.031],
    [3750.0, 3800.0, 2325.0, 2350.0, 484.468, 501.031],
    [3950.0, 4000.0, 2400.0, 2425.0, 484.75, 501.031],
    [3625.0, 3775.0, 2625.0, 2775.0, 488.031, 489.031],
    [3675.0, 3825.0, 2600.0, 2625.0, 489.031, 501.031],
    [3675.0, 3850.0, 2575.0, 2600.0, 489.031, 501.031],
    [3675.0, 3875.0, 2550.0, 2575.0, 489.031, 501.031],
    [3700.0, 3750.0, 2800.0, 2825.0, 489.031, 501.031],
    [3725.0, 3750.0, 2500.0, 2525.0, 489.031, 501.031],
    [3725.0, 3775.0, 2775.0, 2800.0, 489.031, 501.031],
    [3725.0, 3825.0, 2525.0, 2550.0, 489.031, 501.031],
    [3775.0, 3800.0, 2675.0, 2725.0, 489.031, 501.031],
    [3775.0, 3825.0, 2625.0, 2675.0, 489.031, 501.031],
    [4075.0, 4100.0, 3125.0, 3150.0, 491.273, 501.031],
    [3875.0, 3900.0, 3050.0, 3075.0, 491.567, 501.031],
    [3725.0, 3750.0, 2325.0, 2350.0, 492.211, 501.031],
    [3925.0, 3950.0, 2400.0, 2425.0, 492.492, 501.031],
    [3950.0, 3975.0, 3075.0, 3100.0, 492.751, 501.031],
    [3750.0, 3775.0, 3000.0, 3025.0, 493.045, 501.031],
    [3850.0, 3875.0, 2375.0, 2400.0, 493.688, 501.031],
    [4025.0, 4050.0, 3100.0, 3125.0, 493.948, 501.031],
    [3825.0, 3850.0, 3025.0, 3050.0, 494.241, 501.031],
    [3775.0, 3800.0, 2350.0, 2375.0, 494.885, 501.031],
    [4100.0, 4125.0, 3125.0, 3150.0, 495.144, 501.031],
    [3975.0, 4000.0, 2425.0, 2450.0, 495.166, 501.031],
    [3900.0, 3925.0, 3050.0, 3075.0, 495.425, 501.031],
    [4375.0, 4400.0, 2575.0, 2600.0, 495.729, 501.031],
    [3800.0, 3925.0, 2400.0, 2525.0, 496.362, 501.031],
    [3975.0, 4100.0, 2975.0, 3100.0, 496.622, 501.031],
    [3775.0, 3800.0, 3000.0, 3025.0, 496.915, 501.031],
    [3825.0, 3850.0, 2375.0, 2400.0, 497.559, 501.031],
    [4050.0, 4075.0, 3100.0, 3125.0, 497.819, 501.031],
    [3850.0, 3975.0, 2925.0, 3050.0, 498.111, 501.031],
    [3725.0, 3775.0, 2350.0, 2375.0, 498.755, 501.031],
    [3950.0, 3975.0, 2425.0, 2450.0, 499.015, 501.031],
    [4125.0, 4175.0, 3125.0, 3150.0, 499.015, 501.031],
    [3925.0, 3975.0, 3050.0, 3075.0, 499.296, 501.031],
    [3725.0, 3850.0, 2875.0, 3000.0, 499.589, 501.031],
    [4300.0, 4375.0, 2575.0, 2600.0, 499.589, 501.031],
    [3800.0, 3850.0, 3000.0, 3025.0, 500.785, 501.031],
    [3675.0, 3800.0, 2400.0, 2500.0, 501.031, 501.031],
    [3675.0, 3825.0, 2375.0, 2400.0, 501.031, 501.031],
    [3725.0, 3750.0, 2825.0, 2850.0, 501.031, 501.031],
    [3725.0, 3800.0, 2850.0, 2875.0, 501.031, 501.031],
    [3750.0, 3800.0, 2500.0, 2525.0, 501.031, 501.031],
    [3825.0, 3950.0, 2525.0, 2550.0, 501.031, 501.031],
    [3850.0, 3875.0, 2875.0, 2900.0, 501.031, 501.031],
    [3850.0, 3950.0, 2900.0, 2925.0, 501.031, 501.031],
    [3875.0, 3950.0, 2550.0, 2575.0, 501.031, 501.031],
    [3925.0, 3950.0, 2425.0, 2525.0, 501.031, 501.031],
    [3975.0, 4025.0, 2925.0, 2950.0, 501.031, 501.031],
    [3975.0, 4075.0, 2950.0, 2975.0, 501.031, 501.031],
    [4075.0, 4250.0, 3100.0, 3125.0, 501.031, 501.031],
    [4100.0, 4150.0, 2975.0, 3000.0, 501.031, 501.031],
    [4100.0, 4225.0, 3000.0, 3025.0, 501.031, 501.031],
    [4100.0, 4250.0, 3075.0, 3100.0, 501.031, 501.031],
    [4100.0, 4275.0, 3025.0, 3075.0, 501.031, 501.031],
    [4175.0, 4250.0, 3125.0, 3150.0, 501.031, 501.031],
    [4300.0, 4400.0, 2675.0, 2725.0, 501.031, 501.031],
    [4300.0, 4425.0, 2600.0, 2675.0, 501.031, 501.031],
    [4350.0, 4400.0, 2725.0, 2750.0, 501.031, 501.031],
    [3750.0, 3825.0, 2250.0, 2300.0, 512.784, 512.784],
    [4150.0, 4375.0, 2425.0, 2450.0, 548.947, 548.947],
    [4300.0, 4375.0, 2450.0, 2550.0, 548.947, 548.947],
    [3975.0, 4275.0, 2475.0, 2700.0, 574.092, 574.092]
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
	R696_READY = false;
	R696_STATE = "IDLE";
	R696_LAST = Time();
	R696_HOLD = 0.0;
	R696_OUTSIDE_SINCE = -1.0;
	R696_RETRY_AT = 0.0;
	R696_WAVES = 0;
	R696_WAVE1_CHECK = -1.0;
	R696_WAVE2_CHECK = -1.0;
	R696_VERIFY_AT = -1.0;
	R696_VERIFY_DONE = false;
	R696_RESET_COUNT = 0;
	R696_BASE_REWARD = 0;
	R696_WAIT_START = -1.0;
	R719_LAST_WAVE_AT = -100.0;
	R719_SAFE_SINCE = -1.0;
	AddThinkToEnt(self, "R696_CityThink");
	printl("[R696][CITY] script_loaded r719_guard=0x40boxes wave_gap=3.05 settle=0.5 r720_survivor=1 r721_fix=1");
}

// 主循环：每 0.15 秒推进一次状态
function R696_CityThink(...)
{
	local now = Time();
	if (!R696_READY)
	{
		local zone = Entities.FindByName(null, "city_mech_zone");
		if (zone == null)
		{
			// 首帧等待世界实体装配；连续 10 秒仍找不到锚点则禁用本机关，避免空转
			if (R696_WAIT_START < 0.0) R696_WAIT_START = now;
			if (now - R696_WAIT_START >= 10.0)
			{
				R696_READY = true;
				R696_STATE = "DISABLED";
				R696_LAST = now;
				printl("[R696][CITY] state=DISABLED reason=missing_zone");
			}
			return 0.15;
		}
		R696_WAIT_START = -1.0;
		local zo = zone.GetOrigin();
		R696_BX = zo.x;
		R696_BY = zo.y;
		R696_FLOOR_Z = zo.z - 36.0;
		R696_READY = true;
		R696_LAST = now;
		R696_BASE_REWARD = R696_CountReward();
		R696_CityBeacon(255, 160, 48);   // 待机琥珀色
		printl("[R696][CITY] state=IDLE ready=1 center=" + R696_BX.tostring() + "," + R696_BY.tostring() + "," + R696_FLOOR_Z.tostring() + " hold=" + R696_HOLD_NEED.tostring() + " base_reward=" + R696_BASE_REWARD.tostring() + " guard_boxes=" + R719_GUARD_BOXES.len().tostring());
		return 0.2;
	}
	local dt = now - R696_LAST;
	if (dt < 0.0) dt = 0.0;
	if (dt > 0.6) dt = 0.2;              // 掉帧保护，防止单帧把计时器推飞
	R696_LAST = now;

	// 波次实证：触发后 6 秒记录普通感染者数量
	if (R696_WAVE1_CHECK > 0.0 && now >= R696_WAVE1_CHECK)
	{
		R696_WAVE1_CHECK = -1.0;
		printl("[R696][CITY] wave=1 infected=" + R696_CountInfected().tostring());
	}
	if (R696_WAVE2_CHECK > 0.0 && now >= R696_WAVE2_CHECK)
	{
		R696_WAVE2_CHECK = -1.0;
		printl("[R696][CITY] wave=2 infected=" + R696_CountInfected().tostring());
	}

	if (R696_STATE == "DISABLED") return 0.5;

	if (R696_STATE == "DONE")
	{
		if (!R696_VERIFY_DONE && R696_VERIFY_AT > 0.0 && now >= R696_VERIFY_AT)
		{
			R696_VERIFY_DONE = true;
			local total = R696_CountReward();
			local delta = total - R696_BASE_REWARD;
			printl("[R696][CITY] state=DONE reward_spawn_requested=1 reward_entities=" + delta.tostring() + " nearby_total=" + total.tostring() + " result=" + (delta >= 4 ? "PASS" : "FAIL"));
		}
		return 0.25;
	}

	if (R696_STATE == "IDLE")
	{
		if (now < R696_RETRY_AT) return 0.2;
		if (R696_PlayerInZone() != null)
		{
			R696_STATE = "ACTIVE";
			R696_HOLD = 0.0;
			R696_OUTSIDE_SINCE = -1.0;
			R696_WAVES = 0;
			R719_SAFE_SINCE = -1.0;   // 【R721】新回合重新累计 0.5s 安全稳定窗，避免沿用旧时间戳
			R696_CityBeacon(255, 72, 48);   // 激活红色
			EntFire("city_mech_alarm", "PlaySound", "", 0, null);
			EntFire("city_mech_shake", "StartShake", "", 0, null);
			R696_CitySay("[CITY] Emergency signal tower armed! Hold the street for 16s for the cache.");
			printl("[R696][CITY] state=ACTIVE hold=0 waves=0");
		}
		return 0.15;
	}

	// ACTIVE：区内有人才累计守点时间；所有人连续离开 6 秒则复位
	if (R696_PlayerInZone() != null)
	{
		R696_HOLD += dt;
		R696_OUTSIDE_SINCE = -1.0;
	}
	else
	{
		if (R696_OUTSIDE_SINCE < 0.0)
		{
			R696_OUTSIDE_SINCE = now;
		}
		else if (now - R696_OUTSIDE_SINCE >= R696_LEAVE_RESET)
		{
			R696_STATE = "IDLE";
			R696_HOLD = 0.0;
			R696_OUTSIDE_SINCE = -1.0;
			R719_SAFE_SINCE = -1.0;   // 【R721】复位时清掉上一回合安全起始时刻
			R696_RETRY_AT = now + R696_RETRY_CD;
			R696_RESET_COUNT++;
			R696_CityBeacon(255, 160, 48);
			R696_CitySay("[CITY] Signal lost. Tower resets in 8s - return to retry.");
			printl("[R696][CITY] state=RESET reason=left_zone resets=" + R696_RESET_COUNT.tostring());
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
		if (R696_WAVES < 1 && R696_HOLD >= 1.0)
		{
			R696_WAVES = 1;
			R719_LAST_WAVE_AT = now;
			EntFire("director", "ForcePanicEvent", "", 0, null);
			R696_WAVE1_CHECK = now + 6.0;
			R696_CitySay("[CITY] Wave incoming! Stay in the signal zone.");
			printl("[R696][CITY] wave=1 fired hold=" + R696_HOLD.tostring());
		}
		else if (R696_WAVES < 2 && R696_HOLD >= 8.0)
		{
			R696_WAVES = 2;
			R719_LAST_WAVE_AT = now;
			EntFire("director", "ForcePanicEvent", "", 0, null);
			EntFire("city_mech_shake", "StartShake", "", 0, null);
			R696_WAVE2_CHECK = now + 6.0;
			printl("[R696][CITY] wave=2 fired hold=" + R696_HOLD.tostring());
		}
	}

	// 守满 16 秒：一次 ForceSpawn 投放奖励箱；状态置 DONE 后永久不再触发。
	// 【R719】若第 1 波刚在 16 秒前 3.05 秒内补发，最多再等 R719_WAVE_GAP 把第 2 波按节流间隔真实送出；
	// 若队友始终留在 0x40 危险区导致波次被压，到 16+3.05s 仍照常发奖励并如实记录 waves 数。
	if (R696_HOLD >= R696_HOLD_NEED)
	{
		local r719WaitWave2 = (R696_WAVES == 1 && (now - R719_LAST_WAVE_AT) < R719_WAVE_GAP && R696_HOLD < R696_HOLD_NEED + R719_WAVE_GAP);
		if (!r719WaitWave2)
		{
			R696_STATE = "DONE";
			R696_OUTSIDE_SINCE = -1.0;
			EntFire("city_mech_maker", "ForceSpawn", "", 0, null);
			EntFire("city_mech_bell", "PlaySound", "", 0, null);
			R696_CityBeacon(96, 255, 120);
			R696_CitySay("[CITY] Signal locked! Emergency cache unlocked.");
			R696_VERIFY_AT = now + 0.8;
			printl("[R696][CITY] state=DONE hold=" + R696_HOLD.tostring() + " waves=" + R696_WAVES.tostring());
		}
	}
	return 0.15;
}
