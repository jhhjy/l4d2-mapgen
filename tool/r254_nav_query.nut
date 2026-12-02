// R254 临时 NAV 查询脚本（只读，不生成、不改图）。
// 装在临时探针 BSP 上，用来确认全量 nav_generate 后钢梯踏步是否有 nav 面。
Msg("R254_QUERY_LOAD\n");

self.ValidateScriptScope();
done <- false;

function AreaLog(tag, pos)
{
    local a = null;
    try { a = NavMesh.GetNavArea(pos, 0); } catch (e) { a = null; }
    if (a == null)
    {
        Msg("R254_QUERY_AREA tag=" + tag + " null\n");
        return;
    }
    local c = null;
    try { c = a.GetCenter(); } catch (e) { c = null; }
    Msg("R254_QUERY_AREA tag=" + tag + " id=" + a.GetID()
        + " c=" + (c == null ? "null" : (c.x + "," + c.y + "," + c.z)) + "\n");
}

function PathLog(tag, apos, bpos)
{
    local a = null;
    local b = null;
    try { a = NavMesh.GetNavArea(apos, 0); } catch (e) { a = null; }
    try { b = NavMesh.GetNavArea(bpos, 0); } catch (e) { b = null; }
    local path = {};
    local ok = false;
    if (a != null && b != null)
    {
        try { ok = NavMesh.GetNavAreasFromBuildPath(a, b, bpos, 6000, 2, false, path); }
        catch (e) { ok = false; }
    }
    Msg("R254_QUERY_PATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
        + " ok=" + ok + " count=" + path.len() + "\n");
}

self.GetScriptScope().Think <- function()
{
    if (!done)
    {
        local host = null;
        try { host = GetListenServerHost(); } catch (e) { host = null; }
        if (host == null)
            return 0.25;
        done = true;
        Msg("R254_QUERY_HOST name=" + host.GetPlayerName() + "\n");
        Msg("R254_QUERY_COUNT n=" + NavMesh.GetNavAreaCount() + "\n");
        AreaLog("low", Vector(2275, 1575, 0));
        AreaLog("hole", Vector(2180, 1600, 0));
        AreaLog("step1", Vector(2142, 1539, 16));
        AreaLog("step2", Vector(2142, 1561, 31));
        AreaLog("step6", Vector(2142, 1649, 91));
        AreaLog("stepmid", Vector(2142, 1671, 106));
        AreaLog("step12", Vector(2142, 1781, 181));
        AreaLog("deck", Vector(2142, 1880, 193));
        PathLog("hole_to_deck", Vector(2180, 1600, 0), Vector(2142, 1880, 193));
        PathLog("low_to_deck", Vector(2275, 1575, 0), Vector(2142, 1880, 193));
        PathLog("deck_control", Vector(2137, 1900, 192), Vector(2137, 2000, 192));
        Msg("R254_QUERY_DONE\n");
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R254_QUERY_THINK_START\n");
