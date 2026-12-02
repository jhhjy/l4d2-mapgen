// R273 临时 NAV/BOT 探针：只用于 _r257_bot_probe.bsp，不属于正式地图。
// 目标：在 R265 的 3 BOT 回归基础上，额外记录每个 BOT 当前 NAV 面与到
// z400 检修台的 NAV 路径长度，区分“没有路线”与“有路线但 BOT 卡住”。
// 保留 R257_* 日志标记，兼容 r257_bot_retest.py 的位置解析。

Msg("R257_SCRIPT_LOAD\n");

self.ValidateScriptScope();

host <- null;
tick <- 0.0;
next_log <- 0.0;
last_count <- 0;
nav_count_last <- -1;
nav_ready_at <- -1.0;
bots_added_at <- -1.0;
release_logged <- false;
nav_logged <- false;
commands_issued <- false;
fallback_released <- false;

// BOT 从检修台北侧屋顶地面出发；北踏步 y -236..-224，主机在台面南侧。
bot_spawns <- [
    Vector(-2920, -210, 376),
    Vector(-2950, -180, 376),
    Vector(-2980, -200, 376),
];

// 只读打印 NAV 面中心，便于核对台阶/台面是否真的有可走面。
function NavAreaLog(tag, pos)
{
    local a = null;
    try { a = NavMesh.GetNavArea(pos, 0); } catch (e) { a = null; }
    if (a == null)
    {
        Msg("R257_NAVAREA tag=" + tag + " null\n");
        return;
    }
    local c = null;
    try { c = a.GetCenter(); } catch (e) { c = null; }
    if (c != null)
        Msg("R257_NAVAREA tag=" + tag + " id=" + a.GetID()
            + " c=" + c.x + "," + c.y + "," + c.z + "\n");
    else
        Msg("R257_NAVAREA tag=" + tag + " id=" + a.GetID() + " c=null\n");
}

// 只读检查 A 到 B 是否存在 NAV 路径，不移动任何实体。
function NavPathLog(tag, apos, bpos)
{
    local a = null;
    local b = null;
    try { a = NavMesh.GetNavArea(apos, 0); } catch (e) { a = null; }
    try { b = NavMesh.GetNavArea(bpos, 0); } catch (e) { b = null; }
    local path = {};
    local ok = false;
    if (a != null && b != null)
    {
        try
        {
            ok = NavMesh.GetNavAreasFromBuildPath(a, b, bpos, 8000, 2, false, path);
        }
        catch (e) { ok = false; }
    }
    Msg("R257_NAVPATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
        + " ok=" + ok + " count=" + path.len() + "\n");
}

// R273：记录某个 BOT 当前所在 NAV 面、到台面目标的路径是否存在。
// 这是诊断日志，不改变 BOT 的命令或位置。
function BotPathLog(i, q)
{
    local o = q.GetOrigin();
    local target = Vector(-3095, -290, 400);
    local a = null;
    local b = null;
    try { a = NavMesh.GetNavArea(o, 0); } catch (e) { a = null; }
    try { b = NavMesh.GetNavArea(target, 0); } catch (e) { b = null; }
    local path = {};
    local ok = false;
    if (a != null && b != null)
    {
        try
        {
            ok = NavMesh.GetNavAreasFromBuildPath(a, b, target, 8000, 2, false, path);
        }
        catch (e) { ok = false; }
    }
    local area_id = -1;
    if (a != null)
    {
        try { area_id = a.GetID(); } catch (e) { area_id = -1; }
    }
    Msg("R273_BOTPATH t=" + tick + " i=" + i + " area=" + area_id
        + " a=" + (a != null) + " b=" + (b != null)
        + " ok=" + ok + " count=" + path.len()
        + " x=" + o.x + " y=" + o.y + " z=" + o.z + "\n");
}

self.GetScriptScope().Think <- function()
{
    tick = tick + 0.25;

    // 枚举所有 player；本地主机优先 GetListenServerHost()。
    local all = [];
    local p = null;
    while ((p = Entities.FindByClassname(p, "player")) != null)
        all.append(p);

    local lsh = null;
    try { lsh = GetListenServerHost(); } catch (e) { lsh = null; }

    // IsBot() 在本机探针里会抛 ERR；改用 L4D2 的 IsPlayerABot(q)。
    // 先确认 listen server 主机本身不是 BOT，再选它，避免把真人算进 BOT 列表。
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

    foreach (q in all)
        q.SetHealth(100);

    // nav_generate 后面数会显著增加；在就绪前不做 NAV 判断，
    // 避免把“尚未生成”误判成“路线不可走”。
    local nav_count = -1;
    try { nav_count = NavMesh.GetNavAreaCount(); } catch (e) { nav_count = -1; }
    if (nav_count != nav_count_last)
    {
        Msg("R257_NAVCOUNT n=" + nav_count + "\n");
        nav_count_last = nav_count;
    }
    if (nav_count > 20 && nav_ready_at < 0)
    {
        nav_ready_at = tick;
        Msg("R257_NAV_READY t=" + tick + " n=" + nav_count + "\n");
    }

    // 人数增加即认为 sb_add 成功；新 BOT 先压在台面北侧地面，等 NAV 稳定。
    if (all.len() > last_count)
    {
        Msg("R257_PLAYER_COUNT n=" + all.len() + " t=" + tick + "\n");
        foreach (i, q in all)
        {
            local info_bot = true;
            try { info_bot = IsPlayerABot(q); } catch (e) { info_bot = "ERR"; }
            Msg("R257_PBOT i=" + i + " bot=" + info_bot + "\n");
        }
        if (all.len() >= 2 && bots_added_at < 0)
        {
            bots_added_at = tick;
            Msg("R257_BOT_SEEN t=" + tick + "\n");
        }
    }
    last_count = all.len();

    // NAV 就绪且 BOT 出现后，只做一次连通性探针；早查会得到空结果。
    if (!nav_logged && nav_ready_at >= 0 && bots_added_at >= 0 && tick >= nav_ready_at + 2)
    {
        nav_logged = true;
        Msg("R257_NAVPATH_COUNT n=" + nav_count + "\n");
        NavAreaLog("ground_north", Vector(-2920, -210, 376));
        NavAreaLog("step_low", Vector(-3095, -230, 388));
        NavAreaLog("deck_north", Vector(-3095, -245, 400));
        NavAreaLog("deck_center", Vector(-3095, -290, 400));
        NavAreaLog("deck_south", Vector(-3095, -325, 400));
        NavPathLog("ground_to_step", Vector(-2920, -210, 376), Vector(-3095, -230, 388));
        NavPathLog("ground_to_deck", Vector(-2920, -210, 376), Vector(-3095, -290, 400));
        NavPathLog("step_to_deck", Vector(-3095, -230, 388), Vector(-3095, -290, 400));
        NavPathLog("deck_control", Vector(-3095, -290, 400), Vector(-3095, -325, 400));
    }

    // 主机钉在检修台面南侧，朝北看向北踏步和屋顶地面；
    // 纯回放会持续压住主机，避免被其它触发器推走。
    if (host != null)
    {
        host.SetOrigin(Vector(-3095, -315, 400));
        host.SetAngles(QAngle(10, 90, 0));
        host.SnapEyeAngles(QAngle(10, 90, 0));
        host.SetHealth(100);
        host.SetVelocity(Vector(0, 0, 0));
    }

    // 释放条件：NAV 就绪 + BOT 出现 + 10 秒；另有 35 秒兜底。
    if (!release_logged)
    {
        local release = false;
        if (nav_ready_at >= 0 && bots_added_at >= 0 && tick >= bots_added_at + 10)
            release = true;
        if (nav_ready_at >= 0 && bots_added_at < 0 && tick >= nav_ready_at + 35)
        {
            release = true;
            fallback_released = true;
        }
        if (release)
        {
            release_logged = true;
            Msg("R257_TELEPORT_END t=" + tick + " fallback=" + fallback_released + "\n");
            // R259：无 director 时 BOT 会原地待机，显式下 BOT_CMD_MOVE，
            // 目标仍是 z400 主台中心；只有实体几何真可走才会到达。
            if (!commands_issued)
            {
                commands_issued = true;
                foreach (q in all)
                {
                    if (q == host)
                        continue;
                    local ok = false;
                    try { ok = CommandABot({cmd = 1, pos = Vector(-3095, -290, 400), bot = q}); }
                    catch (e) { ok = false; }
                    Msg("R257_BOT_CMD ok=" + ok + "\n");
                }
            }
        }
    }

    // 释放前把所有非主机玩家压回北侧地面；释放后不再 SetOrigin，让 BOT 自行寻路。
    if (!release_logged)
    {
        local i = 0;
        foreach (q in all)
        {
            if (q == host)
                continue;
            local pos = bot_spawns[i % bot_spawns.len()];
            q.SetOrigin(pos);
            q.SetVelocity(Vector(0, 0, 0));
            q.SetHealth(100);
            i++;
        }
    }

    // 每秒记录所有玩家位置，并额外记录每个 BOT 的 NAV 路径诊断。
    if (tick >= next_log)
    {
        local i = 0;
        foreach (q in all)
        {
            local o = q.GetOrigin();
            local tag = (q == host) ? "HOST" : "BOT";
            Msg("R257_POS t=" + tick + " i=" + i + " " + tag
                + " x=" + o.x + " y=" + o.y + " z=" + o.z + "\n");
            if (q != host)
                BotPathLog(i, q);
            i++;
        }
        next_log = tick + 1.0;
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R257_THINK_START\n");
