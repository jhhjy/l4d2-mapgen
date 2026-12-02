// R261 临时 NAV 查询脚本（只读，不生成、不改图）。
// 用来确认新钢坡是否被 nav_generate 识别为连续可走面，并检查低区到走道连通性。
Msg("R261_QUERY_LOAD\n");

self.ValidateScriptScope();
done <- false;

function AreaLog(tag, pos)
{
    local a = null;
    try { a = NavMesh.GetNavArea(pos, 0); } catch (e) { a = null; }
    if (a == null)
    {
        Msg("R261_QUERY_AREA tag=" + tag + " null\n");
        return;
    }
    local c = null;
    try { c = a.GetCenter(); } catch (e) { c = null; }
    Msg("R261_QUERY_AREA tag=" + tag + " id=" + a.GetID()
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
    Msg("R261_QUERY_PATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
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
        Msg("R261_QUERY_HOST name=" + host.GetPlayerName() + "\n");
        Msg("R261_QUERY_COUNT n=" + NavMesh.GetNavAreaCount() + "\n");

        // 新坡表面 z 约为 1 + 191*(y-1528)/264，下面探针点取在坡面上方 1~2。
        AreaLog("low", Vector(2275, 1575, 0));
        AreaLog("ramp_bottom", Vector(2142, 1532, 4));
        AreaLog("ramp_low", Vector(2142, 1550, 17));
        AreaLog("ramp_mid", Vector(2142, 1660, 97));
        AreaLog("ramp_high", Vector(2142, 1740, 153));
        AreaLog("ramp_top", Vector(2142, 1780, 184));
        AreaLog("deck", Vector(2142, 1880, 192));

        // 对照：同一走道板南/北，应连通。
        PathLog("deck_control", Vector(2137, 1900, 192), Vector(2137, 2000, 192));
        // 主线：低区 -> 坡底 -> 走道。
        PathLog("low_to_rampbottom", Vector(2275, 1575, 0), Vector(2142, 1532, 4));
        PathLog("rampbottom_to_deck", Vector(2142, 1532, 4), Vector(2142, 1880, 192));
        PathLog("low_to_deck", Vector(2275, 1575, 0), Vector(2142, 1880, 192));
        // 已知连通对照：走道到楼梯上段旧探针点。
        PathLog("deck_to_upper", Vector(2137, 2000, 192), Vector(2142, 1780, 184));

        Msg("R261_QUERY_DONE\n");
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R261_QUERY_THINK_START\n");
