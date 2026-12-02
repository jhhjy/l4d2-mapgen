// R268 临时单 BOT 分级释放探针（只用于 _R268_bot_probe.bsp，不属于正式地图）。
// 目标：隔离 R267 的 3-BOT 同时释放变量，确认中心/东侧/外缘三个出生点
// 上的 BOT 是否能各自独立从西台北侧地面走上 z24 台面。
// 正式 VMF/BSP/NAV 一字节不动；本脚本只做只读 NAV 查询和 BOT 位置记录。

Msg("R268_SCRIPT_LOAD\n");

// 中央走廊的 panic 触发会遮住 BOT 路线，先禁用；不影响正式地图。
try { EntFire("maze_center_panic", "Disable"); Msg("R268_DISABLE_CENTER_PANIC\n"); }
catch (e) { Msg("R268_DISABLE_CENTER_PANIC_FAIL\n"); }

self.ValidateScriptScope();

host <- null;
tick <- 0.0;
next_log <- 0.0;
last_count <- 0;
nav_count_last <- -1;
nav_ready_at <- -1.0;
first_bot_at <- -1.0;
full_team_at <- -1.0;
plan_logged <- false;
nav_logged <- false;
bots <- [];

// 三个出生点都取自 R267 已验证的 ground_west 地面带，避免把
// “出生点无 NAV”误当成寻路失败。中心 x1768、东侧 x1800、外缘 x1820。
bot_spawns <- [
    Vector(1768, 1380, 0.0313),
    Vector(1800, 1380, 0.0313),
    Vector(1820, 1380, 0.0313),
];
host_pos <- Vector(1768, 1540, 24.0313);

// 优先精确查询；失败时用最近的 NAV 面兜底，避免 R267 的
// “查询点略高于台面就返回 null”误判。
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

function NavAreaLog(tag, pos)
{
    local a = NavAreaAt(pos);
    if (a == null)
    {
        Msg("R268_NAVAREA tag=" + tag + " null\n");
        return;
    }
    local c = null;
    try { c = a.GetCenter(); } catch (e) { c = null; }
    if (c != null)
        Msg("R268_NAVAREA tag=" + tag + " id=" + a.GetID()
            + " c=" + c.x + "," + c.y + "," + c.z + "\n");
    else
        Msg("R268_NAVAREA tag=" + tag + " id=" + a.GetID() + " c=null\n");
}

function NavPathLog(tag, apos, bpos)
{
    local a = NavAreaAt(apos);
    local b = NavAreaAt(bpos);
    local path = {};
    local ok = false;
    if (a != null && b != null)
    {
        try
        {
            ok = NavMesh.GetNavAreasFromBuildPath(a, b, bpos, 6000, 2, false, path);
        }
        catch (e) { ok = false; }
    }
    Msg("R268_NAVPATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
        + " ok=" + ok + " count=" + path.len() + "\n");
}

// 用 BOT 登记时的 idx 作为稳定编号；玩家数组顺序会随 BOT 增员变化，
// 不能直接用 all 的迭代序号判断个体是否上台。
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
        all.append(p);

    local lsh = null;
    try { lsh = GetListenServerHost(); } catch (e) { lsh = null; }
    if (lsh != null)
        host = lsh;
    else if (host == null && all.len() > 0)
        host = all[0];

    foreach (q in all)
        q.SetHealth(100);

    local nav_count = -1;
    try { nav_count = NavMesh.GetNavAreaCount(); } catch (e) { nav_count = -1; }
    if (nav_count != nav_count_last)
    {
        Msg("R268_NAVCOUNT n=" + nav_count + "\n");
        nav_count_last = nav_count;
    }
    if (nav_count > 20 && nav_ready_at < 0)
    {
        nav_ready_at = tick;
        Msg("R268_NAV_READY t=" + tick + " n=" + nav_count + "\n");
    }

    if (all.len() > last_count)
    {
        Msg("R268_PLAYER_COUNT n=" + all.len() + " t=" + tick + "\n");
    }
    last_count = all.len();

    // 只在主机已识别后登记 BOT；每个 BOT 分配固定出生点，
    // 并在出生后 10/20/30 秒依次释放，做到“一次只放一名”。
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
                local rec = {
                    ent = q,
                    idx = idx,
                    spawn = bot_spawns[idx % bot_spawns.len()],
                    born = tick,
                    release_at = tick + 10.0 * (idx + 1),
                    released = false,
                };
                bots.append(rec);
                Msg("R268_BOT_NEW idx=" + idx + " t=" + tick
                    + " spawn=" + rec.spawn.x + "," + rec.spawn.y + "," + rec.spawn.z + "\n");
                if (first_bot_at < 0)
                {
                    first_bot_at = tick;
                    Msg("R268_BOT_SEEN t=" + tick + "\n");
                }
                if (bots.len() >= 3 && full_team_at < 0)
                {
                    full_team_at = tick;
                    Msg("R268_FULL_TEAM t=" + tick + " bots=" + bots.len() + "\n");
                }
            }
        }
    }

    // 主机始终钉在西台面，BOT 以主机为目标；这样不会像 R256 主机
    // 在南侧地面时被中央/东台更短路径吸走。
    if (host != null)
    {
        host.SetOrigin(host_pos);
        host.SetAngles(QAngle(10, 90, 0));
        host.SnapEyeAngles(QAngle(10, 90, 0));
        host.SetHealth(100);
        host.SetVelocity(Vector(0, 0, 0));
    }

    // 释放前把 BOT 压回各自出生点；释放后不再干预，让它们自行寻路。
    foreach (rec in bots)
    {
        local q = rec.ent;
        if (q == null)
            continue;
        if (!rec.released && tick >= rec.release_at)
        {
            rec.released = true;
            Msg("R268_BOT_RELEASE idx=" + rec.idx + " t=" + tick + "\n");
        }
        if (!rec.released)
        {
            q.SetOrigin(rec.spawn);
            q.SetVelocity(Vector(0, 0, 0));
            q.SetHealth(100);
        }
    }

    if (!plan_logged && bots.len() >= 3)
    {
        plan_logged = true;
        Msg("R268_RELEASE_PLAN bots=" + bots.len() + " full_team_at=" + full_team_at + "\n");
    }

    // NAV 查询放在 BOT 出现后 2 秒，确保地图 NAV 已完全载入；
    // 路径计数改用最近面兜底，避免重复 R267 的精确查询 null。
    if (!nav_logged && nav_ready_at >= 0 && first_bot_at >= 0 && tick >= first_bot_at + 2)
    {
        nav_logged = true;
        Msg("R268_NAVPATH_COUNT n=" + nav_count + "\n");
        NavAreaLog("ground_center", bot_spawns[0]);
        NavAreaLog("ground_east", bot_spawns[1]);
        NavAreaLog("ground_outer", bot_spawns[2]);
        NavAreaLog("west_deck", host_pos);
        NavPathLog("ground_center_to_westdeck", bot_spawns[0], host_pos);
        NavPathLog("ground_east_to_westdeck", bot_spawns[1], host_pos);
        NavPathLog("ground_outer_to_westdeck", bot_spawns[2], host_pos);
    }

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
            Msg("R268_POS t=" + tick + " i=" + stable + " " + tag
                + " x=" + o.x + " y=" + o.y + " z=" + o.z + "\n");
            i++;
        }
        next_log = tick + 1.0;
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R268_THINK_START\n");
