// R263 临时 NAV 查询脚本（只读，不生成、不改图）。
// 检查新侧坡（solid 6183）是否被 nav_generate 识别为连续可走面。
Msg("R263_QUERY_LOAD\n");

self.ValidateScriptScope();
done <- false;

function NearestArea(pos)
{
    local a = null;
    try { a = NavMesh.GetNearestNavArea(pos, 400, false, true); } catch (e) { a = null; }
    return a;
}

function AreaLog(tag, pos)
{
    local a = null;
    try { a = NavMesh.GetNavArea(pos, 0); } catch (e) { a = null; }
    local n = NearestArea(pos);
    local s = "R263_QUERY_AREA tag=" + tag + " exact=" + (a != null);
    if (a != null)
    {
        local c = null;
        try { c = a.GetCenter(); } catch (e) { c = null; }
        s += " id=" + a.GetID() + " c=" + (c == null ? "null" : (c.x + "," + c.y + "," + c.z));
    }
    s += " nearest=" + (n != null);
    if (n != null)
    {
        local c2 = null;
        try { c2 = n.GetCenter(); } catch (e) { c2 = null; }
        s += " nid=" + n.GetID() + " nc=" + (c2 == null ? "null" : (c2.x + "," + c2.y + "," + c2.z));
    }
    Msg(s + "\n");
}

function PathLog(tag, apos, bpos)
{
    local a = null;
    local b = null;
    try { a = NavMesh.GetNavArea(apos, 0); } catch (e) { a = null; }
    try { b = NavMesh.GetNavArea(bpos, 0); } catch (e) { b = null; }
    // 斜面点高度不精确时，用最近面兜底；仍只读，不改 NAV。
    if (a == null) { a = NearestArea(apos); }
    if (b == null) { b = NearestArea(bpos); }
    local path = {};
    local ok = false;
    if (a != null && b != null)
    {
        try { ok = NavMesh.GetNavAreasFromBuildPath(a, b, bpos, 6000, 2, false, path); }
        catch (e) { ok = false; }
    }
    Msg("R263_QUERY_PATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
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
        Msg("R263_QUERY_HOST name=" + host.GetPlayerName() + "\n");
        Msg("R263_QUERY_COUNT n=" + NavMesh.GetNavAreaCount() + "\n");

        // 侧坡顶面 z 约为 1 + 79.58*(y-1536)/102，探针点取在面上方 1~2。
        AreaLog("low_floor", Vector(2225, 1544, 1));
        AreaLog("apron_low", Vector(2210, 1550, 13));
        AreaLog("apron_mid", Vector(2210, 1587, 42));
        AreaLog("apron_high", Vector(2210, 1625, 72));
        AreaLog("main_join", Vector(2168, 1638, 82));
        AreaLog("main_mid", Vector(2142, 1638, 82));
        AreaLog("deck", Vector(2142, 1880, 192));

        // 对照：走道板南/北应连通。
        PathLog("deck_control", Vector(2137, 1900, 192), Vector(2137, 2000, 192));
        // 侧坡自身：低端 -> 高端。
        PathLog("apron_control", Vector(2210, 1550, 13), Vector(2210, 1625, 72));
        // 低区 -> 侧坡低端。
        PathLog("low_to_apron", Vector(2225, 1544, 1), Vector(2210, 1550, 13));
        // 侧坡高端 -> 主坡同高面。
        PathLog("apron_to_join", Vector(2210, 1625, 72), Vector(2168, 1638, 82));
        // 主坡同高面 -> 走道。
        PathLog("join_to_deck", Vector(2168, 1638, 82), Vector(2142, 1880, 192));
        // 全链路：低区 -> 走道 / 低区 -> 主坡。
        PathLog("low_to_deck", Vector(2225, 1544, 1), Vector(2142, 1880, 192));
        PathLog("low_to_main", Vector(2225, 1544, 1), Vector(2142, 1638, 82));

        Msg("R263_QUERY_DONE\n");
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R263_QUERY_THINK_START\n");
