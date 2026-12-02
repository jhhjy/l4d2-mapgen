// elevator_nav_query.nut —— NAV 生成后的只读查询（不生成、不改图）
Msg("ELEV_QUERY_LOAD\n");

self.ValidateScriptScope();
done <- false;

function AreaLog(tag, pos)
{
    local a = null;
    try { a = NavMesh.GetNavArea(pos, 100); } catch (e) { a = null; }
    if (a == null)
    {
        Msg("ELEV_QUERY_AREA tag=" + tag + " null\n");
        return;
    }
    local c = null;
    try { c = a.GetCenter(); } catch (e) { c = null; }
    Msg("ELEV_QUERY_AREA tag=" + tag + " id=" + a.GetID()
        + " c=" + (c == null ? "null" : (c.x + "," + c.y + "," + c.z)) + "\n");
}

function PathLog(tag, apos, bpos)
{
    local a = null;
    local b = null;
    try { a = NavMesh.GetNavArea(apos, 100); } catch (e) { a = null; }
    try { b = NavMesh.GetNavArea(bpos, 100); } catch (e) { b = null; }
    local path = {};
    local ok = false;
    if (a != null && b != null)
    {
        try { ok = NavMesh.GetNavAreasFromBuildPath(a, b, bpos, 6000, 2, false, path); }
        catch (e) { ok = false; }
    }
    Msg("ELEV_QUERY_PATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
        + " ok=" + ok + " count=" + path.len() + "\n");
}

self.GetScriptScope().Think <- function()
{
    if (done)
        return 0.25;

    local host = null;
    try { host = GetListenServerHost(); } catch (e) { host = null; }
    if (host == null)
        return 0.25;

    done = true;
    Msg("ELEV_QUERY_HOST name=" + host.GetPlayerName() + "\n");
    Msg("ELEV_QUERY_COUNT n=" + NavMesh.GetNavAreaCount() + "\n");

    AreaLog("bottom_in", Vector(0, 0, 48));
    AreaLog("top_in", Vector(0, 0, 208));
    AreaLog("bottom_out", Vector(0, -120, 48));
    AreaLog("top_out", Vector(0, -120, 208));
    // 顶层 info_elevator_floor 实际在门外楼板 (0,-120,192)，不是井道中心。
    AreaLog("top_info_center", Vector(0, -120, 192));
    AreaLog("top_door_edge", Vector(0, -120, 208));
    AreaLog("bottom_info_center", Vector(0, 0, 16));

    PathLog("bottom_out_to_bottom_in", Vector(0, -120, 48), Vector(0, 0, 48));
    PathLog("bottom_out_to_top_out", Vector(0, -120, 48), Vector(0, -120, 208));
    PathLog("bottom_in_to_top_in", Vector(0, 0, 48), Vector(0, 0, 208));
    PathLog("top_out_to_top_info", Vector(0, -120, 208), Vector(0, 0, 192));

    Msg("ELEV_QUERY_DONE\n");
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("ELEV_QUERY_THINK_START\n");
