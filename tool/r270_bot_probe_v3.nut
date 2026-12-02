// R270 V2 临时 BOT 测法复核探针（只用于 _r270_bot_probe_v2.bsp，不属于正式地图）。
// V2 修正 V1 的两个污染源：
//   A) 只登记 team=2 的幸存者，Tank/Spitter 等不再被误记成 BOT；
//   B) 禁用 maze_boss_trigger/maze_tank_spawn/maze_witch_spawn，并持续清特殊感染者。
// 其余目标不变：主机先在北侧地面，12 秒后移到 U 台南横台，记录 NAV area ID。
// 正式 VMF/BSP/NAV 一字节不动；本脚本只读 NAV、记录位置和少量运行时状态。

Msg("R270_SCRIPT_LOAD\n");

// 中央庭院 panic 触发器被主机上台时会刷尸群，先禁用。
try { EntFire("maze_center_panic", "Disable"); Msg("R270_DISABLE_CENTER_PANIC\n"); }
catch (e) { Msg("R270_DISABLE_CENTER_PANIC_FAIL\n"); }

// 南侧 y2440 的 maze_boss_trigger 会在 BOT 跑出庭院后召 Tank/Witch；
// V2 直接禁触发器并杀掉两个 info_zombie_spawn，避免 Tank 抓 host 造成假失败。
try { EntFire("maze_boss_trigger", "Disable"); Msg("R270_DISABLE_BOSS_TRIGGER\n"); }
catch (e) { Msg("R270_DISABLE_BOSS_TRIGGER_FAIL\n"); }
try { EntFire("maze_tank_spawn", "Kill"); Msg("R270_KILL_TANK_SPAWN\n"); }
catch (e) { Msg("R270_KILL_TANK_SPAWN_FAIL\n"); }
try { EntFire("maze_witch_spawn", "Kill"); Msg("R270_KILL_WITCH_SPAWN\n"); }
catch (e) { Msg("R270_KILL_WITCH_SPAWN_FAIL\n"); }

// 关闭所有换关触发器，确保 60 秒窗口内不会离开本图。
local chg = null;
local chg_count = 0;
while ((chg = Entities.FindByClassname(chg, "trigger_changelevel")) != null)
{
    try { EntFireByHandle(chg, "Disable", "", 0, null, null); chg_count++; }
    catch (e) { }
}
Msg("R270_DISABLE_CHANGELEVEL n=" + chg_count + "\n");
try { EntFire("maze_exit_cmd", "Disable"); Msg("R270_DISABLE_EXIT_CMD\n"); }
catch (e) { Msg("R270_DISABLE_EXIT_CMD_FAIL\n"); }

self.ValidateScriptScope();

host <- null;
tick <- 0.0;
next_log <- 0.0;
next_clean <- 0.0;
last_count <- 0;
nav_count_last <- -1;
nav_ready_at <- -1.0;
first_bot_at <- -1.0;
full_team_at <- -1.0;
phase <- "ground";
phase_logged <- false;
nav_logged <- false;
bots <- [];
infected_killed <- 0;

// 主机先在北侧空地，BOT 从这里起步；12 秒后主机移到 U 台南横台 z32。
host_ground <- Vector(1920, 1450, 0.0313);
host_deck <- Vector(1920, 1680, 32);
host_angle_ground <- QAngle(8, 90, 0);
host_angle_deck <- QAngle(12, 90, 0);

// 三个 BOT 都从北侧 z0 地面起步，避免把“出生点无 NAV”误判成寻路失败。
// x1800/1920/2040 都在 y1320 的开放地面，避开 U 台两侧的实体墙。
bot_spawns <- [
    Vector(1800, 1320, 0.0313),
    Vector(1920, 1300, 0.0313),
    Vector(2040, 1320, 0.0313),
];

// 精确查询失败时用最近面兜底；R267 已证实最近面在探针点略高时可用。
function NavAreaAt(pos)
{
    local a = null;
    try { a = NavMesh.GetNavArea(pos, 0); } catch (e) { a = null; }
    if (a == null)
    {
        try { a = NavMesh.GetNearestNavArea(pos, 300, false, true); } catch (e) { a = null; }
    }
    return a;
}

function AreaId(pos)
{
    local a = NavAreaAt(pos);
    if (a == null)
        return -1;
    try { return a.GetID(); } catch (e) { return -1; }
}

function AreaCenterText(a)
{
    local c = null;
    try { c = a.GetCenter(); } catch (e) { c = null; }
    if (c == null)
        return "null";
    return c.x + "," + c.y + "," + c.z;
}

function NavAreaLog(tag, pos)
{
    local a = NavAreaAt(pos);
    if (a == null)
    {
        Msg("R270_NAVAREA tag=" + tag + " null\n");
        return;
    }
    Msg("R270_NAVAREA tag=" + tag + " id=" + a.GetID() + " c=" + AreaCenterText(a) + "\n");
}

function NavPathLog(tag, apos, bpos)
{
    local a = NavAreaAt(apos);
    local b = NavAreaAt(bpos);
    local path = {};
    local ok = false;
    if (a != null && b != null)
    {
        try { ok = NavMesh.GetNavAreasFromBuildPath(a, b, bpos, 8000, 2, false, path); }
        catch (e) { ok = false; }
    }
    Msg("R270_NAVPATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
        + " ok=" + ok + " count=" + path.len() + "\n");
    foreach (idx, area in path)
    {
        local aid = -1;
        try { aid = area.GetID(); } catch (e) { aid = -1; }
        Msg("R270_NAVPATH_AREA tag=" + tag + " idx=" + idx + " id=" + aid
            + " c=" + AreaCenterText(area) + "\n");
    }
}

// 只把 team=2 的幸存者当成 BOT；Tank/Spitter 等 team=3 不参与 BOT 统计。
function IsSurvivor(q)
{
    try { return q.GetTeam() == 2; } catch (e) { return true; }
}

function ClearInfected()
{
    local e = null;
    local n = 0;
    while ((e = Entities.FindByClassname(e, "infected")) != null)
    {
        try { EntFireByHandle(e, "Kill", "", 0, null, null); n++; }
        catch (err) { }
    }
    // V1 只清普通感染者，Tank/Spitter 留在场上；V2 把特殊感染者一起清掉。
    local classes = ["witch", "tank", "spitter", "boomer", "smoker", "hunter", "jockey", "charger"];
    foreach (cls in classes)
    {
        local s = null;
        local sn = 0;
        while ((s = Entities.FindByClassname(s, cls)) != null)
        {
            try { EntFireByHandle(s, "Kill", "", 0, null, null); sn++; }
            catch (err) { }
        }
        if (sn > 0)
            Msg("R270_SPECIAL_KILL cls=" + cls + " n=" + sn + "\n");
        n = n + sn;
    }
    infected_killed = infected_killed + n;
}

function BotStableIndex(q)
{
    foreach (rec in bots)
    {
        if (rec.ent == q)
            return rec.idx + 1;
    }
    return -1;
}

self.GetScriptScope().Think <- function()
{
    tick = tick + 0.25;

    local all = [];
    local p = null;
    while ((p = Entities.FindByClassname(p, "player")) != null)
    {
        if (IsSurvivor(p))
            all.append(p);
    }

    local lsh = null;
    try { lsh = GetListenServerHost(); } catch (e) { lsh = null; }
    if (lsh != null)
        host = lsh;
    else if (host == null && all.len() > 0)
        host = all[0];

    // BOT 与主机都保持满血；host 另有 god 1，不从脚本依赖无敌。
    foreach (q in all)
        q.SetHealth(100);

    local nav_count = -1;
    try { nav_count = NavMesh.GetNavAreaCount(); } catch (e) { nav_count = -1; }
    if (nav_count != nav_count_last)
    {
        Msg("R270_NAVCOUNT n=" + nav_count + "\n");
        nav_count_last = nav_count;
    }
    if (nav_count > 20 && nav_ready_at < 0)
    {
        nav_ready_at = tick;
        Msg("R270_NAV_READY t=" + tick + " n=" + nav_count + "\n");
    }

    if (all.len() > last_count)
        Msg("R270_SURVIVOR_COUNT n=" + all.len() + " t=" + tick + "\n");
    last_count = all.len();

    // 登记 BOT：每个个体只分配一次出生点，之后不再每 tick 强制 SetOrigin，
    // 避免重复 R266 的“测试器自己把 BOT 按在原地”的变量。
    if (host != null)
    {
        foreach (q in all)
        {
            if (q == host)
                continue;
            local known = false;
            foreach (rec in bots)
            {
                if (rec.ent == q)
                    known = true;
            }
            if (!known)
            {
                local idx = bots.len();
                local spawn = bot_spawns[idx % bot_spawns.len()];
                q.SetOrigin(spawn);
                q.SetVelocity(Vector(0, 0, 0));
                q.SetHealth(100);
                local rec = {
                    ent = q,
                    idx = idx,
                    spawn = spawn,
                    born = tick,
                    released = true,
                };
                bots.append(rec);
                Msg("R270_BOT_NEW idx=" + idx + " t=" + tick
                    + " spawn=" + spawn.x + "," + spawn.y + "," + spawn.z
                    + " aid=" + AreaId(spawn) + "\n");
                if (first_bot_at < 0)
                {
                    first_bot_at = tick;
                    Msg("R270_BOT_SEEN t=" + tick + "\n");
                }
                if (bots.len() >= 3 && full_team_at < 0)
                {
                    full_team_at = tick;
                    Msg("R270_FULL_TEAM t=" + tick + " bots=" + bots.len() + "\n");
                }
            }
        }
    }

    // 主机第一阶段钉在北侧地面，给 BOT 一个可跟随的目标；
    // 12 秒后切到台面，BOT 才开始真正的“上坡”测试。
    if (host != null)
    {
        if (tick >= 12.0 && phase == "ground")
        {
            phase = "deck";
            Msg("R270_PHASE t=" + tick + " phase=deck\n");
            phase_logged = true;
        }
        local hp = (phase == "ground") ? host_ground : host_deck;
        local ha = (phase == "ground") ? host_angle_ground : host_angle_deck;
        // V2 不再每 tick 强制 SetOrigin：只在偏离目标超过 4 单位时拉回，
        // 避免像 V1/R266 那样把 host 变成每 tick 瞬移的“假移动目标”。
        local o = host.GetOrigin();
        if (o.x < hp.x - 4.0 || o.x > hp.x + 4.0
            || o.y < hp.y - 4.0 || o.y > hp.y + 4.0
            || o.z < hp.z - 4.0 || o.z > hp.z + 4.0)
        {
            host.SetOrigin(hp);
            host.SetVelocity(Vector(0, 0, 0));
        }
        host.SetAngles(ha);
        host.SnapEyeAngles(ha);
        host.SetHealth(100);
    }

    // 每 2 秒清一次普通/特殊感染者；V2 的 boss 触发器已禁，仍持续兜底。
    if (tick >= next_clean)
    {
        ClearInfected();
        Msg("R270_CLEAN t=" + tick + " killed_total=" + infected_killed + "\n");
        next_clean = tick + 2.0;
    }

    // NAV 查询放在 BOT 出现后 2 秒，避免地图 NAV 尚未就绪的空结果。
    if (!nav_logged && nav_ready_at >= 0 && first_bot_at >= 0 && tick >= first_bot_at + 2)
    {
        nav_logged = true;
        Msg("R270_NAVPATH_COUNT n=" + nav_count + "\n");
        NavAreaLog("ground_center", host_ground);
        NavAreaLog("ground_bot0", bot_spawns[0]);
        NavAreaLog("ground_bot1", bot_spawns[1]);
        NavAreaLog("ground_bot2", bot_spawns[2]);
        NavAreaLog("ramp_low", Vector(1925, 1587.5, 8.0));
        NavAreaLog("ramp_mid", Vector(1925, 1600.0, 16.0));
        NavAreaLog("ramp_high", Vector(1925, 1625.0, 24.0));
        NavAreaLog("deck", Vector(1925, 1662.5, 32.0));
        NavAreaLog("deck_edge", Vector(1842, 1630, 32.0));
        NavAreaLog("host_deck", host_deck);
        NavPathLog("ground_center_to_deck", host_ground, host_deck);
        NavPathLog("ground_bot0_to_deck", bot_spawns[0], host_deck);
        NavPathLog("ground_bot1_to_deck", bot_spawns[1], host_deck);
        NavPathLog("ground_bot2_to_deck", bot_spawns[2], host_deck);
        NavPathLog("ground_center_to_ramp_low", host_ground, Vector(1925, 1587.5, 8.0));
    }

    if (!phase_logged && tick >= 12.0)
    {
        phase_logged = true;
        Msg("R270_PHASE t=" + tick + " phase=" + phase + "\n");
    }

    // 每秒记录一次；i 用 BOT 登记 idx，避免玩家数组顺序漂移。
    if (tick >= next_log)
    {
        local i = 0;
        foreach (q in all)
        {
            local o = q.GetOrigin();
            local tag = (q == host) ? "HOST" : "BOT";
            local stable = (q == host) ? 0 : BotStableIndex(q);
            if (stable < 0)
                stable = i;
            local aid = AreaId(o);
            local v = Vector(0, 0, 0);
            try { v = q.GetVelocity(); } catch (e) { v = Vector(0, 0, 0); }
            Msg("R270_POS t=" + tick + " i=" + stable + " " + tag
                + " aid=" + aid + " x=" + o.x + " y=" + o.y + " z=" + o.z
                + " vx=" + v.x + " vy=" + v.y + " vz=" + v.z
                + " phase=" + phase + "\n");
            i++;
        }
        next_log = tick + 1.0;
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R270_THINK_START\n");
