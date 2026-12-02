// R255 临时 BOT/NAV 探针（只用于 _r255_bot_probe.bsp，不属于正式地图）。
// 目标：把真人主机钉在 maze_c2 U 台南横台顶面，把 BOT 投到 U 台北侧地面，
// 观察 NAV 重建后 BOT 是否能沿西侧四级台阶走上 z32 台面。
// 只读测试：不修改正式 VMF/BSP/NAV；测试后删除本脚本与临时探针。

Msg("R255_SCRIPT_LOAD\n");

// U 台南横台正好压在 maze_center_panic 的 OnStartTouch 触发盒内；
// 取证前先禁用该触发，避免主机被钉上台面时立刻刷尸群遮住台阶与 BOT。
try { EntFire("maze_center_panic", "Disable"); Msg("R255_DISABLE_CENTER_PANIC\n"); }
catch (e) { Msg("R255_DISABLE_CENTER_PANIC_FAIL\n"); }

self.ValidateScriptScope();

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
fallback_released <- false;

// U 台北侧地面；BOT 必须自己找到西/东侧台阶，不能直接摆在台面。
bot_spawns <- [
    Vector(1800, 1320, 0),
    Vector(2040, 1320, 0),
    Vector(1920, 1340, 0),
];

function NavAreaLog(tag, pos)
{
    local a = null;
    try { a = NavMesh.GetNavArea(pos, 0); } catch (e) { a = null; }
    if (a == null)
    {
        Msg("R255_NAVAREA tag=" + tag + " null\n");
        return;
    }
    local c = null;
    try { c = a.GetCenter(); } catch (e) { c = null; }
    if (c != null)
        Msg("R255_NAVAREA tag=" + tag + " id=" + a.GetID()
            + " c=" + c.x + "," + c.y + "," + c.z + "\n");
    else
        Msg("R255_NAVAREA tag=" + tag + " id=" + a.GetID() + " c=null\n");
}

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
            ok = NavMesh.GetNavAreasFromBuildPath(a, b, bpos, 6000, 2, false, path);
        }
        catch (e) { ok = false; }
    }
    Msg("R255_NAVPATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
        + " ok=" + ok + " count=" + path.len() + "\n");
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
    if (lsh != null)
        host = lsh;
    else if (host == null && all.len() > 0)
        host = all[0];

    foreach (q in all)
        q.SetHealth(100);

    // nav_generate 之后 NavMesh 面数会显著增加；在此之前不做任何 NAV 判断，
    // 避免把“地图尚未生成 NAV”误判为“路线不可走”。
    local nav_count = -1;
    try { nav_count = NavMesh.GetNavAreaCount(); } catch (e) { nav_count = -1; }
    if (nav_count != nav_count_last)
    {
        Msg("R255_NAVCOUNT n=" + nav_count + "\n");
        nav_count_last = nav_count;
    }
    if (nav_count > 20 && nav_ready_at < 0)
    {
        nav_ready_at = tick;
        Msg("R255_NAV_READY t=" + tick + " n=" + nav_count + "\n");
    }

    // 人数增加即认为 sb_add 成功；新 BOT 先压在地面 10 秒，等 NAV 稳定。
    if (all.len() > last_count)
    {
        Msg("R255_PLAYER_COUNT n=" + all.len() + " t=" + tick + "\n");
        if (all.len() >= 2 && bots_added_at < 0)
        {
            bots_added_at = tick;
            Msg("R255_BOT_SEEN t=" + tick + "\n");
        }
    }
    last_count = all.len();

    // 只在 NAV 就绪且 BOT 出现后做一次连通性探针；早查会得到空结果。
    if (!nav_logged && nav_ready_at >= 0 && bots_added_at >= 0 && tick >= nav_ready_at + 2)
    {
        nav_logged = true;
        Msg("R255_NAVPATH_COUNT n=" + nav_count + "\n");
        NavAreaLog("ground", Vector(1800, 1320, 0));
        NavAreaLog("step1", Vector(1800, 1368, 8));
        NavAreaLog("step2", Vector(1800, 1384, 16));
        NavAreaLog("step4", Vector(1800, 1416, 32));
        NavAreaLog("deck", Vector(1920, 1680, 32));
        NavPathLog("ground_to_step1", Vector(1800, 1320, 0), Vector(1800, 1368, 8));
        NavPathLog("ground_to_deck", Vector(1800, 1320, 0), Vector(1920, 1680, 32));
        NavPathLog("step4_to_deck", Vector(1800, 1416, 32), Vector(1920, 1680, 32));
        NavPathLog("deck_control", Vector(1920, 1680, 32), Vector(1800, 1600, 32));
    }

    // 主机钉在 U 台南横台（z32），朝北看向台阶与中央庭院；
    // 纯回放会保留已生成 NAV，只观测 BOT 是否能从北侧地面走到台面。
    if (host != null)
    {
        host.SetOrigin(Vector(1920, 1680, 32));
        host.SetAngles(QAngle(15, 90, 0));
        host.SnapEyeAngles(QAngle(15, 90, 0));
        host.SetHealth(100);
        host.SetVelocity(Vector(0, 0, 0));
    }

    // 释放条件：NAV 就绪 + BOT 出现 + 10 秒；另有 35 秒兜底，避免 sb_add 无人生成时永久按住。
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
            Msg("R255_TELEPORT_END t=" + tick + " fallback=" + fallback_released + "\n");
        }
    }

    // 释放前所有非主机玩家都压回北侧地面；释放后不再 SetOrigin，让 BOT 自行寻路。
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

    if (tick >= next_log)
    {
        local i = 0;
        foreach (q in all)
        {
            local o = q.GetOrigin();
            local tag = (q == host) ? "HOST" : "BOT";
            Msg("R255_POS t=" + tick + " i=" + i + " " + tag
                + " x=" + o.x + " y=" + o.y + " z=" + o.z + "\n");
            i++;
        }
        next_log = tick + 1.0;
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R255_THINK_START\n");
