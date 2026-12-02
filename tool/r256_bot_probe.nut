// R256 临时 BOT/NAV 探针（只用于 _r256_bot_probe.bsp，不属于正式地图）。
// 目标：把真人主机钉在 R250 低台南侧，朝北观察 BOT 是否能从北侧地面
// 沿西/东/中央错位台阶走上低台；只读测试，不修改正式 VMF/BSP/NAV。
// 测试后删除临时探针与脚本；正式 NAV 只在 NAV 生成成功且 BOT 回归通过时写回。

Msg("R256_SCRIPT_LOAD\n");

// R250 低台位于中央走廊，可能压到 maze_center_panic 的触发范围；
// 取证前禁用该触发，避免主机被钉住后刷尸群遮住台阶与 BOT。
try { EntFire("maze_center_panic", "Disable"); Msg("R256_DISABLE_CENTER_PANIC\n"); }
catch (e) { Msg("R256_DISABLE_CENTER_PANIC_FAIL\n"); }

// 临时探针专用：y1690 取证机位会踩到 maze_exit_cmd 的 changelevel credits 链路。
// 只在本探针内移除这个 point_servercommand，正式地图和正常换关链路不动。
try { EntFire("maze_exit_cmd", "Kill"); Msg("R256_KILL_EXIT_CMD\n"); }
catch (e) { Msg("R256_KILL_EXIT_CMD_FAIL\n"); }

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

// BOT 从低台北侧地面出发；必须自己找到西/东/中央台阶，不能直接摆在台面。
// 三个点分别对准西台、中央桥、东台的北侧入口。
bot_spawns <- [
    Vector(1768, 1380, 0),
    Vector(2040, 1380, 0),
    Vector(1920, 1400, 0),
];

// 只读打印某个世界坐标下的 NAV 面中心，便于核对低台是否有可走面。
function NavAreaLog(tag, pos)
{
    local a = null;
    try { a = NavMesh.GetNavArea(pos, 0); } catch (e) { a = null; }
    if (a == null)
    {
        Msg("R256_NAVAREA tag=" + tag + " null\n");
        return;
    }
    local c = null;
    try { c = a.GetCenter(); } catch (e) { c = null; }
    if (c != null)
        Msg("R256_NAVAREA tag=" + tag + " id=" + a.GetID()
            + " c=" + c.x + "," + c.y + "," + c.z + "\n");
    else
        Msg("R256_NAVAREA tag=" + tag + " id=" + a.GetID() + " c=null\n");
}

// 只读检查从 A 到 B 是否存在 NAV 路径，不移动任何实体。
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
    Msg("R256_NAVPATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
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

    // nav_generate 后面数会显著增加；在此之前不做 NAV 判断，
    // 避免把“地图尚未生成 NAV”误判为“路线不可走”。
    local nav_count = -1;
    try { nav_count = NavMesh.GetNavAreaCount(); } catch (e) { nav_count = -1; }
    if (nav_count != nav_count_last)
    {
        Msg("R256_NAVCOUNT n=" + nav_count + "\n");
        nav_count_last = nav_count;
    }
    if (nav_count > 20 && nav_ready_at < 0)
    {
        nav_ready_at = tick;
        Msg("R256_NAV_READY t=" + tick + " n=" + nav_count + "\n");
    }

    // 人数增加即认为 sb_add 成功；新 BOT 先压在地面 10 秒，等 NAV 稳定。
    if (all.len() > last_count)
    {
        Msg("R256_PLAYER_COUNT n=" + all.len() + " t=" + tick + "\n");
        if (all.len() >= 2 && bots_added_at < 0)
        {
            bots_added_at = tick;
            Msg("R256_BOT_SEEN t=" + tick + "\n");
        }
    }
    last_count = all.len();

    // 只在 NAV 就绪且 BOT 出现后做一次连通性探针；早查会得到空结果。
    if (!nav_logged && nav_ready_at >= 0 && bots_added_at >= 0 && tick >= nav_ready_at + 2)
    {
        nav_logged = true;
        Msg("R256_NAVPATH_COUNT n=" + nav_count + "\n");
        NavAreaLog("ground_west", Vector(1768, 1380, 0));
        NavAreaLog("west_step1", Vector(1768, 1428, 8));
        NavAreaLog("west_step2", Vector(1768, 1444, 16));
        NavAreaLog("west_step3", Vector(1768, 1460, 24));
        NavAreaLog("west_deck", Vector(1768, 1540, 24));
        NavAreaLog("east_step1", Vector(2040, 1466, 8));
        NavAreaLog("east_deck", Vector(2040, 1560, 16));
        NavAreaLog("center_step1", Vector(1920, 1488, 6));
        NavAreaLog("center_bridge", Vector(1920, 1540, 12));
        NavPathLog("ground_to_westdeck", Vector(1768, 1380, 0), Vector(1768, 1540, 24));
        NavPathLog("ground_to_eastdeck", Vector(2040, 1380, 0), Vector(2040, 1560, 16));
        NavPathLog("ground_to_centerbridge", Vector(1920, 1400, 0), Vector(1920, 1540, 12));
        NavPathLog("westdeck_control", Vector(1768, 1540, 24), Vector(1768, 1570, 24));
        NavPathLog("eastdeck_control", Vector(2040, 1560, 16), Vector(2040, 1600, 16));
    }

    // 主机钉在低台南侧，朝北看向错位台面；纯回放也保留相机位置，
    // 避免像 R255 那样被台面/换关触发器推走。
    if (host != null)
    {
        host.SetOrigin(Vector(1920, 1690, 40));
        host.SetAngles(QAngle(10, 270, 0));
        host.SnapEyeAngles(QAngle(10, 270, 0));
        host.SetHealth(100);
        host.SetVelocity(Vector(0, 0, 0));
    }

    // 释放条件：NAV 就绪 + BOT 出现 + 10 秒；另有 35 秒兜底，
    // 避免 sb_add 无人生成时永久按住。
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
            Msg("R256_TELEPORT_END t=" + tick + " fallback=" + fallback_released + "\n");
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

    // 每秒记录所有玩家的位置；Python 侧据此计算谁真正站上低台。
    if (tick >= next_log)
    {
        local i = 0;
        foreach (q in all)
        {
            local o = q.GetOrigin();
            local tag = (q == host) ? "HOST" : "BOT";
            Msg("R256_POS t=" + tick + " i=" + i + " " + tag
                + " x=" + o.x + " y=" + o.y + " z=" + o.z + "\n");
            i++;
        }
        next_log = tick + 1.0;
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R256_THINK_START\n");
