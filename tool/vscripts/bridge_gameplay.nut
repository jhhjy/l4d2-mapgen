// bridge_gameplay.nut —— R698 桥类战役机关层：桥面中段「检修闸应急守点」
// 【R699】主题差异化升级：信标改桥面检修专属冷色三态（冰青蓝待机/检修红守点/青绿完成），
//         配合 VMF 内改名的单次触发音效（klaxon1.wav 激活 / hydraulic_1.wav 完成，spawnflags=48）；
//         每次换色额外打印 [R698][BRIDGE] beacon state=<IDLE|ACTIVE|RESET|DONE> packed=<int32> 供实机逐态断言。
// bridge c1/c2/c3 三张图逐字节共用本脚本；守点中心坐标在运行时从 VMF 的
// bridge_mech_zone 点实体读取，不写死关卡名与坐标。
// 【R719】新增守点安全闸：按运行时锚点匹配 bridge c1/c2/c3 的 0x40 盒表，全员离开后再放波。
// 【R720】所有 player 遍历统一执行 R720_IsLiveSurvivor（IsSurvivor 主口径 + GetTeam 兜底）。
// 【R721】helper 兜底首次诊断日志；ACTIVE/RESET 清零 R719_SAFE_SINCE 防跨回合跳过 0.5s 稳定窗。
// 机制链：玩家踏入守点区 -> 警报/震屏/提示 -> 16 秒守点，
//         第 1/8 秒各触发一波 ForcePanicEvent -> 守满后 ForceSpawn 4 件套补给。
// 防软锁：全员连续离开 6 秒复位回待机（8 秒冷却后可无限重试）；补给只发一次；
//         全部为点实体与 VScript，不新增任何阻挡几何，主路径与 NAV 不受影响。
// 代码与注释全部中文；游戏内 say 文案用 ASCII，避免控制台编码乱码。

// ---- 运行时读取的坐标（首帧由 bridge_mech_zone 点实体写入）----
R698_BX <- 0.0;              // 守点中心 X
R698_BY <- 0.0;              // 守点中心 Y
R698_FLOOR_Z <- 0.0;         // 守点区甲板面 Z（由 zone.z - 36 反推，玩家原点约在脚底上方 36u）
R698_ZONE_R <- 120.0;        // 触发/守点区圆形半径（直径 240u，落在桥面安全带内，主路两侧可绕行）
R698_ZONE_TOL <- 100.0;      // 高度容差，兼容桥面与坡道衔接处的小范围高差
R698_HOLD_NEED <- 16.0;      // 守点总时长（秒）
R698_LEAVE_RESET <- 6.0;     // 连续离开多少秒判定复位
R698_RETRY_CD <- 8.0;        // 复位后的重试冷却（秒）

// ---- 运行时状态 ----
R698_READY <- false;         // 首帧坐标是否初始化完成
R698_STATE <- "IDLE";        // IDLE / ACTIVE / DONE / DISABLED
R698_LAST <- 0.0;
R698_HOLD <- 0.0;
R698_OUTSIDE_SINCE <- -1.0;
R698_RETRY_AT <- 0.0;
R698_WAVES <- 0;
R698_WAVE1_CHECK <- -1.0;
R698_WAVE2_CHECK <- -1.0;
R698_VERIFY_AT <- -1.0;
R698_VERIFY_DONE <- false;
R698_RESET_COUNT <- 0;
R698_BASE_REWARD <- 0;       // 首帧守点区附近既有可拾取物基线，用于证明新增 4 件奖励
R698_WAIT_START <- -1.0;     // 等待 bridge_mech_zone 装配的起始时间，超时则禁用本机关

// 通过 point_servercommand 发送服务器提示；EntFire 必须正好 5 个参数
function R698_BridgeSay(text)
{
	EntFire("bridge_mech_cmd", "Command", "say " + text, 0, null);
}

// 把 m_clrRender 写成 RGBA 小端打包整型（alpha 固定 255）。
// 源码依据（R656 实机排查）：Color*Value 输入会把 alpha 清零导致精灵完全透明；
// 因此必须用 NetProps 直接写 m_clrRender，并同步写回 m_nBrightness=255。
// 255<<24 超有符号 int32，用等价偏移 -16777216 表示 0xFF000000。
// 把颜色通道限制在 0..255：打包公式越界会进位串色甚至清掉 alpha。
function R698_ClampByte(v)
{
	local n = v;
	if (n < 0) n = 0;
	if (n > 255) n = 255;
	return n;
}

function R698_SetSpriteRGBA(entName, r, g, b)
{
	local cr = R698_ClampByte(r);
	local cg = R698_ClampByte(g);
	local cb = R698_ClampByte(b);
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
	return packed;
}

// 切换检修闸信标灯颜色：冰青蓝=待机，检修红=守点，青绿=完成
// 【R699】新增状态标签 stateTag 并打印运行时打包值，供实机探针与控制台日志逐态断言（不改信号灯写入路径）
function R698_BridgeBeacon(r, g, b, stateTag)
{
	local packed = R698_SetSpriteRGBA("bridge_mech_beacon", r, g, b);
	printl("[R698][BRIDGE] beacon state=" + stateTag + " packed=" + packed.tostring());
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

// 返回守点区内的任意一名存活幸存者；无则返回 null
function R698_PlayerInZone()
{
	local p = null;
	local z0 = R698_FLOOR_Z + 36.0;   // 玩家原点约在脚底上方 36u
	while ((p = Entities.FindByClassname(p, "player")) != null)
	{
		// 【R720】旧 GetTeam()!=2 在本机因接口不可用退化成放行；改用 IsSurvivor 主口径 + GetTeam 兜底
		if (!R720_IsLiveSurvivor(p)) continue;
		local o = p.GetOrigin();
		local dx = o.x - R698_BX;
		local dy = o.y - R698_BY;
		if (dx * dx + dy * dy <= R698_ZONE_R * R698_ZONE_R
			&& o.z >= z0 - R698_ZONE_TOL && o.z <= z0 + R698_ZONE_TOL)
		{
			return p;
		}
	}
	return null;
}

// 统计按名生成的四件奖励实体（point_template 的 ForceSpawn 克隆体保留 targetname）。
// 【R698 实机修正】旧口径按“锚点 360u 内的通用 weapon_* 类名”统计，桥头堡 c1 的既有步枪缓存
// 会被队友拾取后带回守点区，导致 4 件奖励被误计成 5 件；改为逐件按 targetname 点名核对，
// 既不受队友搬运既有武器影响，也能直接证明四件奖励各自真实落地。
function R698_CountReward()
{
	local total = 0;
	for (local k = 1; k <= 4; k++)
	{
		local nm = "bridge_mech_reward_" + k.tostring();
		if (Entities.FindByName(null, nm) != null) total++;
	}
	return total;
}

// 分件打印奖励落地明细：按 1..4 点名输出 found/missing，供 console 验收逐件核对
function R698_RewardBreakdown()
{
	local parts = "";
	for (local k = 1; k <= 4; k++)
	{
		local nm = "bridge_mech_reward_" + k.tostring();
		if (parts != "") parts += ",";
		parts += nm + "=" + (Entities.FindByName(null, nm) != null ? "found" : "missing");
	}
	return parts;
}

// 统计当前普通感染者数量：波次后 6 秒采样（导演生成有 1~4 秒延迟，沿用 R696 实机校准）
function R698_CountInfected()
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
    [5100.0, 224.0, 0.0, [
        [8175.0, 8625.0, 25.0, 500.0, 0.031, 0.031]
], "bridge_c1"],
    [4920.0, 224.0, 0.0, [
        [8900.0, 9125.0, 50.0, 300.0, 0.031, 0.031],
        [9175.0, 9200.0, 100.0, 225.0, 0.031, 0.031]
], "bridge_c2"],
    [5700.0, 224.0, 0.0, [
        [8800.0, 9125.0, 125.0, 475.0, 0.031, 0.031],
        [9025.0, 9125.0, 25.0, 125.0, 0.031, 0.031],
        [9175.0, 9200.0, 100.0, 225.0, 0.031, 0.031]
], "bridge_c3"]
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
		local dx = R698_BX - r[0];
		local dy = R698_BY - r[1];
		local dz = R698_FLOOR_Z - r[2];
		if (dx > -2.0 && dx < 2.0 && dy > -2.0 && dy < 2.0 && dz > -2.0 && dz < 2.0)
		{
			R719_GUARD_BOXES = r[3];
			printl("[R719][GUARD] selected=" + r[4].tostring() + " boxes=" + R719_GUARD_BOXES.len().tostring());
			return;
		}
	}
	R719_GUARD_BOXES = [];
	printl("[R719][GUARD] selected=NO_TABLE bx=" + R698_BX.tostring() + " by=" + R698_BY.tostring() + " floor_z=" + R698_FLOOR_Z.tostring());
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
	R698_READY = false;
	R698_STATE = "IDLE";
	R698_LAST = Time();
	R698_HOLD = 0.0;
	R698_OUTSIDE_SINCE = -1.0;
	R698_RETRY_AT = 0.0;
	R698_WAVES = 0;
	R698_WAVE1_CHECK = -1.0;
	R698_WAVE2_CHECK = -1.0;
	R698_VERIFY_AT = -1.0;
	R698_VERIFY_DONE = false;
	R698_RESET_COUNT = 0;
	R698_BASE_REWARD = 0;
	R698_WAIT_START = -1.0;
	R719_LAST_WAVE_AT = -100.0;
	R719_SAFE_SINCE = -1.0;
	AddThinkToEnt(self, "R698_BridgeThink");
	printl("[R698][BRIDGE] script_loaded r719_guard=0x40boxes wave_gap=3.05 settle=0.5 r720_survivor=1 r721_fix=1");
	printl("[R698][BRIDGE] theme=bridge_gate beacon_idle=64,192,255 beacon_active=255,48,32 beacon_done=64,255,200 alarm=klaxon1 bell=hydraulic_1");
}

// 主循环：每 0.15 秒推进一次状态
function R698_BridgeThink(...)
{
	local now = Time();
	if (!R698_READY)
	{
		local zone = Entities.FindByName(null, "bridge_mech_zone");
		if (zone == null)
		{
			// 首帧等待世界实体装配；连续 10 秒仍找不到锚点则禁用本机关，避免空转
			if (R698_WAIT_START < 0.0) R698_WAIT_START = now;
			if (now - R698_WAIT_START >= 10.0)
			{
				R698_READY = true;
				R698_STATE = "DISABLED";
				R698_LAST = now;
				printl("[R698][BRIDGE] state=DISABLED reason=missing_zone");
			}
			return 0.15;
		}
		R698_WAIT_START = -1.0;
		local zo = zone.GetOrigin();
		R698_BX = zo.x;
		R698_BY = zo.y;
		R698_FLOOR_Z = zo.z - 36.0;
		R719_SelectGuardTable();
		R698_READY = true;
		R698_LAST = now;
		R698_BASE_REWARD = R698_CountReward();
		R698_BridgeBeacon(64, 192, 255, "IDLE");   // R699 待机冰青蓝（桥面检修冷色主题，packed=-16320）
		printl("[R698][BRIDGE] state=IDLE ready=1 center=" + R698_BX.tostring() + "," + R698_BY.tostring() + "," + R698_FLOOR_Z.tostring() + " hold=" + R698_HOLD_NEED.tostring() + " base_reward=" + R698_BASE_REWARD.tostring() + " guard_boxes=" + R719_GUARD_BOXES.len().tostring());
		return 0.2;
	}
	local dt = now - R698_LAST;
	if (dt < 0.0) dt = 0.0;
	if (dt > 0.6) dt = 0.2;              // 掉帧保护，防止单帧把计时器推飞
	R698_LAST = now;

	// 波次实证：触发后 6 秒记录普通感染者数量
	if (R698_WAVE1_CHECK > 0.0 && now >= R698_WAVE1_CHECK)
	{
		R698_WAVE1_CHECK = -1.0;
		printl("[R698][BRIDGE] wave=1 infected=" + R698_CountInfected().tostring());
	}
	if (R698_WAVE2_CHECK > 0.0 && now >= R698_WAVE2_CHECK)
	{
		R698_WAVE2_CHECK = -1.0;
		printl("[R698][BRIDGE] wave=2 infected=" + R698_CountInfected().tostring());
	}

	if (R698_STATE == "DISABLED") return 0.5;

	if (R698_STATE == "DONE")
	{
		if (!R698_VERIFY_DONE && R698_VERIFY_AT > 0.0 && now >= R698_VERIFY_AT)
		{
			R698_VERIFY_DONE = true;
			local total = R698_CountReward();
			local delta = total - R698_BASE_REWARD;
			printl("[R698][BRIDGE] state=DONE reward_spawn_requested=1 reward_entities=" + delta.tostring() + " nearby_total=" + total.tostring() + " breakdown=" + R698_RewardBreakdown() + " result=" + (delta >= 4 ? "PASS" : "FAIL"));
		}
		return 0.25;
	}

	if (R698_STATE == "IDLE")
	{
		if (now < R698_RETRY_AT) return 0.2;
		if (R698_PlayerInZone() != null)
		{
			R698_STATE = "ACTIVE";
			R698_HOLD = 0.0;
			R698_OUTSIDE_SINCE = -1.0;
			R698_WAVES = 0;
			R719_SAFE_SINCE = -1.0;   // 【R721】新回合重新累计 0.5s 安全稳定窗，避免沿用旧时间戳
			R698_BridgeBeacon(255, 48, 32, "ACTIVE");   // R699 激活检修红
			EntFire("bridge_mech_alarm", "PlaySound", "", 0, null);
			EntFire("bridge_mech_shake", "StartShake", "", 0, null);
			R698_BridgeSay("[BRIDGE] Deck service gate armed! Hold the bridge deck for 16s for the emergency cache.");
			printl("[R698][BRIDGE] state=ACTIVE hold=0 waves=0");
		}
		return 0.15;
	}

	// ACTIVE：区内有人才累计守点时间；所有人连续离开 6 秒则复位
	if (R698_PlayerInZone() != null)
	{
		R698_HOLD += dt;
		R698_OUTSIDE_SINCE = -1.0;
	}
	else
	{
		if (R698_OUTSIDE_SINCE < 0.0)
		{
			R698_OUTSIDE_SINCE = now;
		}
		else if (now - R698_OUTSIDE_SINCE >= R698_LEAVE_RESET)
		{
			R698_STATE = "IDLE";
			R698_HOLD = 0.0;
			R698_OUTSIDE_SINCE = -1.0;
			R719_SAFE_SINCE = -1.0;   // 【R721】复位时清掉上一回合安全起始时刻
			R698_RETRY_AT = now + R698_RETRY_CD;
			R698_RESET_COUNT++;
			R698_BridgeBeacon(64, 192, 255, "RESET");    // R699 复位回待机冰青蓝
			R698_BridgeSay("[BRIDGE] Gate signal lost. Service gate resets in 8s - return to retry.");
			printl("[R698][BRIDGE] state=RESET reason=left_zone resets=" + R698_RESET_COUNT.tostring());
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
		if (R698_WAVES < 1 && R698_HOLD >= 1.0)
		{
			R698_WAVES = 1;
			R719_LAST_WAVE_AT = now;
			EntFire("director", "ForcePanicEvent", "", 0, null);
			R698_WAVE1_CHECK = now + 6.0;
			R698_BridgeSay("[BRIDGE] Horde on the bridge! Stay inside the service gate zone.");
			printl("[R698][BRIDGE] wave=1 fired hold=" + R698_HOLD.tostring());
		}
		else if (R698_WAVES < 2 && R698_HOLD >= 8.0)
		{
			R698_WAVES = 2;
			R719_LAST_WAVE_AT = now;
			EntFire("director", "ForcePanicEvent", "", 0, null);
			EntFire("bridge_mech_shake", "StartShake", "", 0, null);
			R698_WAVE2_CHECK = now + 6.0;
			printl("[R698][BRIDGE] wave=2 fired hold=" + R698_HOLD.tostring());
		}
	}

	// 守满 16 秒：一次 ForceSpawn 投放 4 件套补给；状态置 DONE 后永久不再触发。
	// 【R719】若第 1 波刚在 16 秒前 3.05 秒内补发，最多再等 R719_WAVE_GAP 把第 2 波按节流间隔真实送出；
	// 若队友始终留在 0x40 危险区导致波次被压，到 16+3.05s 仍照常发奖励并如实记录 waves 数。
	if (R698_HOLD >= R698_HOLD_NEED)
	{
		local r719WaitWave2 = (R698_WAVES == 1 && (now - R719_LAST_WAVE_AT) < R719_WAVE_GAP && R698_HOLD < R698_HOLD_NEED + R719_WAVE_GAP);
		if (!r719WaitWave2)
		{
			R698_STATE = "DONE";
			R698_OUTSIDE_SINCE = -1.0;
			EntFire("bridge_mech_maker", "ForceSpawn", "", 0, null);
			EntFire("bridge_mech_bell", "PlaySound", "", 0, null);
			R698_BridgeBeacon(64, 255, 200, "DONE");   // R699 完成青绿（区别于 city 完成绿 96,255,120）
			R698_BridgeSay("[BRIDGE] Service gate released! Emergency cache unlocked.");
			R698_VERIFY_AT = now + 0.8;
			printl("[R698][BRIDGE] state=DONE hold=" + R698_HOLD.tostring() + " waves=" + R698_WAVES.tostring());
		}
	}
	return 0.15;
}
