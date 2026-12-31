// bridge_gameplay.nut —— R698 桥类战役机关层：桥面中段「检修闸应急守点」
// 【R699】主题差异化升级：信标改桥面检修专属冷色三态（冰青蓝待机/检修红守点/青绿完成），
//         配合 VMF 内改名的单次触发音效（klaxon1.wav 激活 / hydraulic_1.wav 完成，spawnflags=48）；
//         每次换色额外打印 [R698][BRIDGE] beacon state=<IDLE|ACTIVE|RESET|DONE> packed=<int32> 供实机逐态断言。
// bridge c1/c2/c3 三张图逐字节共用本脚本；守点中心坐标在运行时从 VMF 的
// bridge_mech_zone 点实体读取，不写死关卡名与坐标。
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

// 返回守点区内的任意一名存活幸存者；无则返回 null
function R698_PlayerInZone()
{
	local p = null;
	local z0 = R698_FLOOR_Z + 36.0;   // 玩家原点约在脚底上方 36u
	while ((p = Entities.FindByClassname(p, "player")) != null)
	{
		local hp = 100;
		try { hp = p.GetHealth(); } catch (eHp) { hp = 100; }
		if (hp <= 0) continue;
		// 【R697 修正复用】L4D2 中特感/感染者也共用 player 类名；守点只认幸存者团队（team=2），
		// 否则尸潮中的 Charger/Spitter 等闯入圆区会被误当成玩家，阻止离区 RESET 或误触发机关。
		// 沿用 R275 实机验证过的 GetTeam() 接口；查询异常时保守按幸存者处理，保持兼容。
		local team = 2;
		try { team = p.GetTeam(); } catch (eTeam) { team = 2; }
		if (team != 2) continue;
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
	AddThinkToEnt(self, "R698_BridgeThink");
	printl("[R698][BRIDGE] script_loaded");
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
		R698_READY = true;
		R698_LAST = now;
		R698_BASE_REWARD = R698_CountReward();
		R698_BridgeBeacon(64, 192, 255, "IDLE");   // R699 待机冰青蓝（桥面检修冷色主题，packed=-16320）
		printl("[R698][BRIDGE] state=IDLE ready=1 center=" + R698_BX.tostring() + "," + R698_BY.tostring() + "," + R698_FLOOR_Z.tostring() + " hold=" + R698_HOLD_NEED.tostring() + " base_reward=" + R698_BASE_REWARD.tostring());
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
			R698_RETRY_AT = now + R698_RETRY_CD;
			R698_RESET_COUNT++;
			R698_BridgeBeacon(64, 192, 255, "RESET");    // R699 复位回待机冰青蓝
			R698_BridgeSay("[BRIDGE] Gate signal lost. Service gate resets in 8s - return to retry.");
			printl("[R698][BRIDGE] state=RESET reason=left_zone resets=" + R698_RESET_COUNT.tostring());
			return 0.2;
		}
	}

	// 第 1 秒与第 8 秒两波强制事件（官方 info_director 的 ForcePanicEvent 输入，必定放行）
	if (R698_WAVES < 1 && R698_HOLD >= 1.0)
	{
		R698_WAVES = 1;
		EntFire("director", "ForcePanicEvent", "", 0, null);
		R698_WAVE1_CHECK = now + 6.0;
		R698_BridgeSay("[BRIDGE] Horde on the bridge! Stay inside the service gate zone.");
		printl("[R698][BRIDGE] wave=1 fired hold=" + R698_HOLD.tostring());
	}
	if (R698_WAVES < 2 && R698_HOLD >= 8.0)
	{
		R698_WAVES = 2;
		EntFire("director", "ForcePanicEvent", "", 0, null);
		EntFire("bridge_mech_shake", "StartShake", "", 0, null);
		R698_WAVE2_CHECK = now + 6.0;
		printl("[R698][BRIDGE] wave=2 fired hold=" + R698_HOLD.tostring());
	}

	// 守满 16 秒：一次 ForceSpawn 投放 4 件套补给；状态置 DONE 后永久不再触发
	if (R698_HOLD >= R698_HOLD_NEED)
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
	return 0.15;
}
