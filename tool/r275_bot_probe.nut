// R275 临时探针：maze_alone 低区入口 NAV 连通性 + 3-BOT CommandABot 导航回归。
// 只用于 _r275_bot_probe.bsp；正式 maze_alone 的 VMF/BSP/NAV 一字节不动。
// 要点：
//   1) 主机判定用 IsPlayerABot，避免 R265/R270 把真人误算成 BOT 的老坑；
//   2) 3 个目标 BOT 只登记一次出生点，登记后 8 秒显式 CommandABot 到台面；
//   3) 同时输出坡脚栅格 NAV area 与 6 条 BuildPath，区分“没连通”与“BOT 不听话”；
//   4) 禁用换关/特殊感染者，每 2 秒清一次普通感染者。

Msg("R275_SCRIPT_LOAD\n");

// 低区入口附近可能刷尸群的触发器，全部尝试禁用，失败不影响主判定。
try { EntFire("maze_center_panic", "Disable"); Msg("R275_DISABLE_CENTER_PANIC\n"); }
catch (e) { Msg("R275_DISABLE_CENTER_PANIC_FAIL\n"); }
try { EntFire("maze_boss_trigger", "Disable"); Msg("R275_DISABLE_BOSS_TRIGGER\n"); }
catch (e) { Msg("R275_DISABLE_BOSS_TRIGGER_FAIL\n"); }
try { EntFire("maze_tank_spawn", "Kill"); Msg("R275_KILL_TANK_SPAWN\n"); }
catch (e) { Msg("R275_KILL_TANK_SPAWN_FAIL\n"); }
try { EntFire("maze_witch_spawn", "Kill"); Msg("R275_KILL_WITCH_SPAWN\n"); }
catch (e) { Msg("R275_KILL_WITCH_SPAWN_FAIL\n"); }

// 关闭所有换关触发器，确保 90 秒窗口内不离开本图。
local chg = null;
local chg_count = 0;
while ((chg = Entities.FindByClassname(chg, "trigger_changelevel")) != null)
{
    try { EntFireByHandle(chg, "Disable", "", 0, null, null); chg_count++; }
    catch (e) { }
}
Msg("R275_DISABLE_CHANGELEVEL n=" + chg_count + "\n");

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
nav_logged <- false;
bots <- [];
infected_killed <- 0;
commands_issued <- false;

// 台面目标：R269 记录 deck 面中心 (2137.5,1925,192.031)；取 z193 作为 BOT 目标。
deck_target <- Vector(2137.5, 1925.0, 193.0);
// 主机站位：同一台面，朝西看坡口（yaw 297 指向 +x/-y，即坡脚方向）。
host_deck <- Vector(2142.0, 1925.0, 193.0);
host_angle <- QAngle(10, 297, 0);

// 三个 BOT 从低区东侧地面起步（R269 同点位），确保不是“出生点无 NAV”。
bot_spawns <- [
    Vector(2260, 1600, 1.0),
    Vector(2300, 1600, 1.0),
    Vector(2360, 1580, 1.0),
];

// 坡脚栅格：x2380 是坡体东端，往东是 z0 地面；用于确认 NAV 是否跨过 1 单位台阶。
foot_grid_x <- [2360.0, 2370.0, 2380.0, 2390.0, 2400.0, 2410.0];
foot_grid_y <- [1630.0, 1645.0, 1660.0, 1675.0];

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
        Msg("R275_NAVAREA tag=" + tag + " null\n");
        return;
    }
    Msg("R275_NAVAREA tag=" + tag + " id=" + a.GetID() + " c=" + AreaCenterText(a) + "\n");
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
    Msg("R275_NAVPATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
        + " ok=" + ok + " count=" + path.len()
        + " aid_a=" + (a != null ? a.GetID() : -1)
        + " aid_b=" + (b != null ? b.GetID() : -1) + "\n");
}

// 直接问两个 area 是否相邻连通；不同引擎版本方法名可能不同，失败只记 unknown。
function NavAdjLog(tag, apos, bpos)
{
    local a = NavAreaAt(apos);
    local b = NavAreaAt(bpos);
    if (a == null || b == null)
    {
        Msg("R275_ADJ tag=" + tag + " a=" + (a != null) + " b=" + (b != null) + " conn=unknown\n");
        return;
    }
    local conn = "unknown";
    try { conn = a.IsConnected(b, 0) ? "true" : "false"; }
    catch (e) { conn = "unknown"; }
    Msg("R275_ADJ tag=" + tag + " a=" + a.GetID() + " b=" + b.GetID() + " conn=" + conn + "\n");
}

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
            Msg("R275_SPECIAL_KILL cls=" + cls + " n=" + sn + "\n");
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

    // 先找真人；只有 listen host 本身不是 BOT 时才优先用它。
    local human = null;
    foreach (q in all)
    {
        local is_bot = true;
        try { is_bot = IsPlayerABot(q); } catch (e) { is_bot = true; }
        if (!is_bot)
        {
            human = q;
            break;
        }
    }
    local lsh_is_bot = true;
    if (lsh != null)
    {
        try { lsh_is_bot = IsPlayerABot(lsh); } catch (e) { lsh_is_bot = true; }
    }
    if (lsh != null && !lsh_is_bot)
        host = lsh;
    else if (human != null)
        host = human;
    else if (lsh != null)
        host = lsh;
    else if (host == null && all.len() > 0)
        host = all[0];

    local host_is_bot = true;
    if (host != null)
    {
        try { host_is_bot = IsPlayerABot(host); } catch (e) { host_is_bot = true; }
    }
    Msg("R275_HOST_DECISION lsh_bot=" + lsh_is_bot + " human=" + (human != null)
        + " host_bot=" + host_is_bot + "\n");

    // 本地玩家可能开局是旁观者；记录是否在幸存者数组里，避免把旁观者当队长。
    local host_in_survivors = false;
    foreach (q in all)
    {
        if (q == host)
            host_in_survivors = true;
    }
    Msg("R275_HOST_CONTEXT host_in_survivors=" + host_in_survivors
        + " survivors=" + all.len() + "\n");

    foreach (q in all)
        q.SetHealth(100);

    local nav_count = -1;
    try { nav_count = NavMesh.GetNavAreaCount(); } catch (e) { nav_count = -1; }
    if (nav_count != nav_count_last)
    {
        Msg("R275_NAVCOUNT n=" + nav_count + "\n");
        nav_count_last = nav_count;
    }
    if (nav_count > 20 && nav_ready_at < 0)
    {
        nav_ready_at = tick;
        Msg("R275_NAV_READY t=" + tick + " n=" + nav_count + "\n");
    }

    if (all.len() > last_count)
        Msg("R275_SURVIVOR_COUNT n=" + all.len() + " t=" + tick + "\n");
    last_count = all.len();

    // 登记 BOT：只设置一次出生点，之后不再强制 SetOrigin。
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
                local q_is_bot = true;
                try { q_is_bot = IsPlayerABot(q); } catch (e) { q_is_bot = true; }
                local rec = { ent = q, idx = idx, spawn = spawn, born = tick };
                bots.append(rec);
                Msg("R275_BOT_NEW idx=" + idx + " t=" + tick
                    + " spawn=" + spawn.x + "," + spawn.y + "," + spawn.z
                    + " aid=" + AreaId(spawn) + " bot=" + q_is_bot + "\n");
                if (first_bot_at < 0)
                {
                    first_bot_at = tick;
                    Msg("R275_BOT_SEEN t=" + tick + "\n");
                }
                if (bots.len() >= 3 && full_team_at < 0)
                {
                    full_team_at = tick;
                    Msg("R275_FULL_TEAM t=" + tick + " bots=" + bots.len() + "\n");
                }
            }
        }
    }

    // 主机钉在台面，给 BOT 一个可见的集合点视觉目标（BOT 实际按 CommandABot 走 NAV）。
    if (host != null)
    {
        host.SetOrigin(host_deck);
        host.SetVelocity(Vector(0, 0, 0));
        host.SetAngles(host_angle);
        host.SnapEyeAngles(host_angle);
        host.SetHealth(100);
    }

    // 3 个目标 BOT 登记后 8 秒显式下命令；目标点固定为 deck_target，不依赖主机是否旁观。
    if (!commands_issued && full_team_at >= 0 && tick >= full_team_at + 8)
    {
        commands_issued = true;
        foreach (rec in bots)
        {
            if (rec.idx >= 3)
                continue;
            local ok = false;
            try { ok = CommandABot({cmd = 1, pos = deck_target, bot = rec.ent}); }
            catch (e) { ok = false; }
            Msg("R275_BOT_CMD idx=" + rec.idx + " ok=" + ok + "\n");
        }
    }

    if (tick >= next_clean)
    {
        ClearInfected();
        Msg("R275_CLEAN t=" + tick + " killed_total=" + infected_killed + "\n");
        next_clean = tick + 2.0;
    }

    // NAV 审计：BOT 出现 2 秒后做一次，含坡脚栅格与 6 条路径。
    if (!nav_logged && nav_ready_at >= 0 && first_bot_at >= 0 && tick >= first_bot_at + 2)
    {
        nav_logged = true;
        Msg("R275_NAVPATH_COUNT n=" + nav_count + "\n");

        NavAreaLog("low_a", bot_spawns[0]);
        NavAreaLog("low_b", bot_spawns[1]);
        NavAreaLog("low_c", bot_spawns[2]);
        NavAreaLog("ramp_low", Vector(2362.5, 1637.5, 1.74229));
        NavAreaLog("ramp_mid", Vector(2300, 1662.5, 36.7441));
        NavAreaLog("ramp_top", Vector(2237.5, 1662.5, 64.4864));
        NavAreaLog("main_join", Vector(2137.5, 1650, 89.6292));
        NavAreaLog("deck", deck_target);
        NavAreaLog("foot_east", Vector(2395, 1658, 1.0));

        // 坡脚栅格：看出 z0 地面与 z1 坡脚是否被切成两个不连通的 area。
        foreach (fx in foot_grid_x)
        {
            foreach (fy in foot_grid_y)
            {
                local a = NavAreaAt(Vector(fx, fy, 1.0));
                if (a == null)
                {
                    Msg("R275_FOOT_GRID x=" + fx + " y=" + fy + " id=-1 c=null\n");
                }
                else
                {
                    Msg("R275_FOOT_GRID x=" + fx + " y=" + fy + " id=" + a.GetID()
                        + " c=" + AreaCenterText(a) + "\n");
                }
            }
        }

        NavPathLog("low_a_to_ramp_low", bot_spawns[0], Vector(2362.5, 1637.5, 1.74229));
        NavPathLog("foot_east_to_ramp_low", Vector(2395, 1658, 1.0), Vector(2362.5, 1637.5, 1.74229));
        NavPathLog("low_a_to_deck", bot_spawns[0], deck_target);
        NavPathLog("ramp_low_to_ramp_mid", Vector(2362.5, 1637.5, 1.74229), Vector(2300, 1662.5, 36.7441));
        NavPathLog("ramp_mid_to_ramp_top", Vector(2300, 1662.5, 36.7441), Vector(2237.5, 1662.5, 64.4864));
        NavPathLog("ramp_top_to_main_join", Vector(2237.5, 1662.5, 64.4864), Vector(2137.5, 1650, 89.6292));

        NavAdjLog("foot_east_to_ramp_low", Vector(2395, 1658, 1.0), Vector(2362.5, 1637.5, 1.74229));
        NavAdjLog("low_a_to_ramp_low", bot_spawns[0], Vector(2362.5, 1637.5, 1.74229));
    }

    // 每秒记录一次位置与 area；i 用登记 idx，避免玩家数组顺序漂移。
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
            local v = Vector(0, 0, 0);
            try { v = q.GetVelocity(); } catch (e) { v = Vector(0, 0, 0); }
            Msg("R275_POS t=" + tick + " i=" + stable + " " + tag
                + " aid=" + AreaId(o) + " x=" + o.x + " y=" + o.y + " z=" + o.z
                + " vx=" + v.x + " vy=" + v.y + " vz=" + v.z + "\n");
            i++;
        }
        next_log = tick + 1.0;
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R275_THINK_START\n");
