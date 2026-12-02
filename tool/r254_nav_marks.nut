// R254 临时 NAV 种子脚本（只用于临时探针 BSP，不属于正式地图）。
// 目的：自动钢梯踏步太窄/太陡，自动 nav_generate 不给踏步生成 nav 面；
// 按 Valve 文档用 nav_mark_walkable 在每级踏步上打种子，再 nav_generate_incremental。
// 不修改几何/材质/正式 BSP，生成后由 Python 工具恢复正式 BSP 并同步 NAV 头。

Msg("R254_NAV_MARK_LOAD\n");

self.ValidateScriptScope();

host <- null;
tick <- 0.0;
idx <- 0;
state <- 0;          // 0=移动下一点，1=落稳后打标记，2=生成，3=保存，4=验收
next_time <- 0.0;
started <- false;

// 种子点：低区、楼梯井地坪、13 级踏步顶面、顶部走道。
// 踏步顶面 z=15,30,...,180；采样点取顶面 +1，避免点落在实体内部。
marks <- [
    Vector(2275, 1575, 0),     // 低区原 nav 面
    Vector(2180, 1600, 0),     // 楼梯井东侧地坪
    Vector(2180, 1545, 0),     // 楼梯井南端
    Vector(2142, 1539, 16),    // 第 1 级
    Vector(2142, 1561, 31),    // 第 2 级
    Vector(2142, 1583, 46),    // 第 3 级
    Vector(2142, 1605, 61),    // 第 4 级
    Vector(2142, 1627, 76),    // 第 5 级
    Vector(2142, 1649, 91),    // 第 6 级
    Vector(2142, 1671, 106),   // 第 7 级
    Vector(2142, 1693, 121),   // 第 8 级
    Vector(2142, 1715, 136),   // 第 9 级
    Vector(2142, 1737, 151),   // 第 10 级
    Vector(2142, 1759, 166),   // 第 11 级
    Vector(2142, 1781, 181),   // 第 12 级
    Vector(2142, 1880, 193),   // 顶部走道
];

// 打印某点 nav 面，便于生成后立即验收。
function NavAreaLog(tag, pos)
{
    local a = null;
    try { a = NavMesh.GetNavArea(pos, 0); } catch (e) { a = null; }
    if (a == null)
    {
        Msg("R254_NAV_AREA tag=" + tag + " null\n");
        return;
    }
    local c = null;
    try { c = a.GetCenter(); } catch (e) { c = null; }
    if (c != null)
        Msg("R254_NAV_AREA tag=" + tag + " id=" + a.GetID()
            + " c=" + c.x + "," + c.y + "," + c.z + "\n");
    else
        Msg("R254_NAV_AREA tag=" + tag + " id=" + a.GetID() + " c=null\n");
}

// 生成后用与 BOT 回归相同的 API 查主路径，避免只凭“有面”就宣称接通。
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
    Msg("R254_NAV_PATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
        + " ok=" + ok + " count=" + path.len() + "\n");
}

self.GetScriptScope().Think <- function()
{
    tick = tick + 0.25;

    if (!started)
    {
        try { host = GetListenServerHost(); } catch (e) { host = null; }
        if (host == null)
            return 0.25;
        started = true;
        Msg("R254_NAV_HOST name=" + host.GetPlayerName() + "\n");
        // nav_generate 完成后引擎会重载地图；如果 NAV 已多于旧版 704 面，
        // 直接标记跳过，避免脚本在重载后又打种子、再生成一遍。
        if (NavMesh.GetNavAreaCount() > 704)
        {
            Msg("R254_NAV_SKIP_ALREADY_GENERATED n=" + NavMesh.GetNavAreaCount() + "\n");
            state = 5;
            return 0.25;
        }
        // 地图自带 point_servercommand 已在 OnMapSpawn 开 cheats；这里再显式开一次。
        EntFire("maze_shot_cmd", "Command", "sv_cheats 1");
    }

    if (state == 0)
    {
        if (idx >= marks.len())
        {
            state = 2;
            next_time = tick + 1.0;
            return 0.25;
        }
        local p = marks[idx];
        host.SetOrigin(p);
        host.SetVelocity(Vector(0, 0, 0));
        host.SetHealth(100);
        Msg("R254_NAV_MOVE i=" + idx + " p=" + p.x + "," + p.y + "," + p.z + "\n");
        state = 1;
        next_time = tick + 0.5;
    }
    else if (state == 1)
    {
        if (tick >= next_time)
        {
            EntFire("maze_shot_cmd", "Command", "nav_mark_walkable");
            Msg("R254_NAV_MARK i=" + idx + "\n");
            idx++;
            state = 0;
        }
    }
    else if (state == 2)
    {
        if (tick >= next_time)
        {
            EntFire("maze_shot_cmd", "Command", "nav_generate");
            Msg("R254_NAV_GENERATE\n");
            state = 5;   // 不再手动 nav_save/查询，等引擎全量生成完成后由 Python 收尾。
        }
    }

    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R254_NAV_THINK_START\n");
