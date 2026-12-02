// R253 临时 BOT 回归脚本（只用于临时探针 BSP，不属于正式地图）。
// 目标：把真人主机钉在钢构走道北端，把三名 BOT 投到 R225 已记录的
// 低区可行走导航面 (2275,1575,0)，观察它们能否沿 13 级钢梯走上 z192 走道。
// 只读测试：不修改几何、材质、NAV，测试后删除本脚本与临时 BSP。

Msg("R253_SCRIPT_LOAD\n");

self.ValidateScriptScope();

host <- null;          // 真人主机（不是第一个 player，可能是 BOT）
tick <- 0.0;           // 脚本运行秒数
next_log <- 0.0;       // 下一次位置日志时间
last_count <- 0;       // 上一次玩家数量，用于只在人数变化时打印名字
teleport_until <- 14.0; // 前 14 秒持续把 BOT 按在楼梯脚，等 sb_add 全部生成
release_logged <- false;
human_logged <- false;
nav_logged <- false;

// BOT 初始投放点：直接放在新钢坡表面（坡面 z=1+(y-1528)*191/264），
// 只验证“坡面 → z192 走道”这一段是否可走；入口/平台连通性另行处理。
bot_spawns <- [
    Vector(2142, 1587, 45),
    Vector(2137, 1600, 55),
    Vector(2142, 1620, 69),
];

// 通用 NAV 面探针：打印某点是否有 nav 面、ID 与中心，便于判断孤岛。
function NavAreaLog(tag, pos)
{
    local a = null;
    try { a = NavMesh.GetNavArea(pos, 0); } catch (e) { a = null; }
    if (a == null)
    {
        Msg("R254_NAVAREA tag=" + tag + " null\n");
        return;
    }
    local c = null;
    try { c = a.GetCenter(); } catch (e) { c = null; }
    if (c != null)
        Msg("R254_NAVAREA tag=" + tag + " id=" + a.GetID()
            + " c=" + c.x + "," + c.y + "," + c.z + "\n");
    else
        Msg("R254_NAVAREA tag=" + tag + " id=" + a.GetID() + " c=null\n");
}

// 通用 NAV 连通性探针：查询 A/B 两个 nav 面之间是否存在路径。
// 先用“同图已知连通/同一走道”的点做对照，避免把 API 误用当成地图断连。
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
    Msg("R253_NAVPATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
        + " ok=" + ok + " count=" + path.len() + "\n");
}

self.GetScriptScope().Think <- function()
{
    tick = tick + 0.25;

    // 枚举当前所有 player；第一个出现的可能是 BOT，不能直接当主机。
    local all = [];
    local p = null;
    while ((p = Entities.FindByClassname(p, "player")) != null)
    {
        all.append(p);
    }

    // 首选 Source 的 GetListenServerHost()，它直接返回本地真人主机；
    // 该函数不保证所有分支都有，用 try/catch 探测，失败再退回 uid/第一个 player。
    local lsh = null;
    try { lsh = GetListenServerHost(); } catch (e) { lsh = null; }
    if (lsh != null && host != lsh)
    {
        host = lsh;
        Msg("R253_HOST_LSH name=" + host.GetPlayerName() + "\n");
        human_logged = true;
    }

    // 人数变化时打印角色名、IsBot 与 UserId，便于审计谁是本地主机。
    if (all.len() != last_count)
    {
        local i = 0;
        local human = null;
        foreach (q in all)
        {
            local is_bot = null;
            try { is_bot = q.IsBot(); } catch (e) { is_bot = null; }
            local uid = -1;
            try { uid = q.GetPlayerUserId(); } catch (e) { uid = -1; }

            Msg("R253_PLAYER i=" + i + " name=" + q.GetPlayerName()
                + " bot=" + is_bot + " uid=" + uid + "\n");

            if (is_bot != null && is_bot == false)
                human = q;
            else if (is_bot == null && uid > 0)
                human = q;
            i++;
        }

        if (lsh == null && human != null && host != human)
        {
            host = human;
            Msg("R253_HOST_SET name=" + host.GetPlayerName() + " N=" + all.len() + "\n");
            human_logged = true;
        }
        else if (host == null && all.len() > 0)
        {
            // 所有 API 都不可用时，退回第一个 player，至少能跑通位置日志。
            host = all[0];
            Msg("R253_HOST_FALLBACK name=" + host.GetPlayerName() + "\n");
        }
        last_count = all.len();
    }

    // 不论真人/BOT 都每 tick 回血，避免低区 horde 把真人打死、导致测试变成观战。
    foreach (q in all)
    {
        q.SetHealth(100);
    }

    // 只测一次：低区→走道、以及已知连通对照点。
    // 这是比“看 BOT 走 70 秒”更直接的 NAV 连通性证据。
    if (!nav_logged && host != null)
    {
        nav_logged = true;
        Msg("R253_NAVPATH_COUNT n=" + NavMesh.GetNavAreaCount() + "\n");
        // 先看低区/楼梯井/第一级踏步/走道是否各自有 nav 面。
        NavAreaLog("low", Vector(2275, 1575, 0));
        NavAreaLog("hole", Vector(2180, 1600, 0));
        NavAreaLog("landing", Vector(2142, 1516, 0));
        NavAreaLog("step1", Vector(2142, 1540, 15));
        NavAreaLog("step2", Vector(2142, 1560, 30));
        NavAreaLog("stepmid", Vector(2137, 1700, 135));
        NavAreaLog("deck", Vector(2142, 2000, 192));
        // 对照 1：出生房内两个近点，预期连通。
        NavPathLog("spawn_control", Vector(1920, -200, 32), Vector(1920, -100, 32));
        // 对照 2：同一块走道板南/北两端，预期连通。
        NavPathLog("deck_control", Vector(2137, 1900, 192), Vector(2137, 2000, 192));
        // 诊断 1：走道板→楼梯带中段。
        NavPathLog("deck_to_stairmid", Vector(2137, 2000, 192), Vector(2137, 1775, 178));
        // 诊断 2：低区→楼梯井东侧落脚点。
        NavPathLog("low_to_hole", Vector(2275, 1575, 0), Vector(2180, 1600, 0));
        // 诊断 3：楼梯井→走道（主路径）。
        NavPathLog("hole_to_deck", Vector(2180, 1600, 0), Vector(2142, 2000, 192));
        // 诊断 4：低区→走道（原始低区）。
        NavPathLog("low_to_deck", Vector(2275, 1575, 0), Vector(2142, 2000, 192));
    }

    // 钉住真人主机：脚底 z192 是走道板顶面，眼位约 z256；朝南看楼梯。
    if (host != null)
    {
        host.SetOrigin(Vector(2142, 2000, 192));
        host.SetAngles(QAngle(20, 270, 0));
        host.SnapEyeAngles(QAngle(20, 270, 0));
        host.SetHealth(100);
        host.SetVelocity(Vector(0, 0, 0));
    }

    // 前 14 秒把所有非主机玩家按在低区，避免它们从真实出生点走远；
    // 14 秒后放手，让 BOT 自己按 nav 寻路到主机。
    if (tick <= teleport_until)
    {
        local i = 0;
        foreach (bot in all)
        {
            if (bot == host)
                continue;
            local pos = bot_spawns[i % bot_spawns.len()];
            bot.SetOrigin(pos);
            bot.SetVelocity(Vector(0, 0, 0));
            bot.SetHealth(100);
            i++;
        }
    }
    else if (!release_logged)
    {
        Msg("R253_TELEPORT_END t=" + tick + " N=" + all.len() + "\n");
        release_logged = true;
    }

    // 每秒记录一次所有 player 的脚底坐标；脚底 z 可直接判断是否上梯/上走道。
    if (tick >= next_log)
    {
        local i = 0;
        foreach (q in all)
        {
            local o = q.GetOrigin();
            local tag = (q == host) ? "HOST" : "BOT";
            Msg("R253_POS t=" + tick + " i=" + i + " " + tag
                + " x=" + o.x + " y=" + o.y + " z=" + o.z + "\n");
            i++;
        }
        next_log = tick + 1.0;
    }

    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R253_THINK_START\n");
