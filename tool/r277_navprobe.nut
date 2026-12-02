// R277 只读 NAV 查询：确认新坡道是否生成了可走 nav 面。
// 只用于 _R277_bot_probe 探针；不改正式地图。
Msg("R277Q_SCRIPT_LOAD\n");

self.ValidateScriptScope();

points <- [
    ["ground",        Vector(1768, 1380, 0.0313)],
    ["ramp_base",     Vector(1768, 1424, 2.0)],
    ["ramp_mid",      Vector(1768, 1444, 12.0)],
    ["ramp_top",      Vector(1768, 1464, 22.0)],
    ["deck_edge",     Vector(1768, 1476, 24.0313)],
    ["deck_center",   Vector(1768, 1540, 24.0313)],
];

function AreaAt(pos)
{
    local a = null;
    try { a = NavMesh.GetNavArea(pos, 0); } catch (e) { a = null; }
    if (a == null)
    {
        try { a = NavMesh.GetNearestNavArea(pos, 300, false, true); } catch (e) { a = null; }
    }
    return a;
}

done <- false;

self.GetScriptScope().Think <- function()
{
    if (done)
        return 0.5;
    done = true;

    local count = -1;
    try { count = NavMesh.GetNavAreaCount(); } catch (e) { count = -1; }
    Msg("R277Q_NAVCOUNT n=" + count + "\n");

    foreach (p in points)
    {
        local a = AreaAt(p[1]);
        if (a == null)
        {
            Msg("R277Q_AREA tag=" + p[0] + " null\n");
            continue;
        }
        local c = null;
        try { c = a.GetCenter(); } catch (e) { c = null; }
        local flags = "";
        try { flags += " blocked=" + a.IsBlocked(); } catch (e) { flags += " blocked=?"; }
        try { flags += " flat=" + a.IsFlat(); } catch (e) { flags += " flat=?"; }
        try { flags += " crouch=" + a.IsCrouch(); } catch (e) { flags += " crouch=?"; }
        try { flags += " under=" + a.IsUnderwater(); } catch (e) { flags += " under=?"; }
        if (c != null)
            Msg("R277Q_AREA tag=" + p[0] + " id=" + a.GetID() + " c=" + c.x + "," + c.y + "," + c.z + flags + "\n");
        else
            Msg("R277Q_AREA tag=" + p[0] + " id=" + a.GetID() + " c=null" + flags + "\n");
    }

    // 逐段查询连通性：地面→坡基→坡顶→台面
    for (local i = 0; i < points.len() - 1; i++)
    {
        local a = AreaAt(points[i][1]);
        local b = AreaAt(points[i + 1][1]);
        local path = {};
        local ok = false;
        if (a != null && b != null)
        {
            try { ok = NavMesh.GetNavAreasFromBuildPath(a, b, points[i + 1][1], 6000, 2, false, path); }
            catch (e) { ok = false; }
        }
        Msg("R277Q_PATH " + points[i][0] + "->" + points[i + 1][0]
            + " a=" + (a != null) + " b=" + (b != null) + " ok=" + ok + " count=" + path.len() + "\n");
    }

    Msg("R277Q_DONE\n");
    return 0.5;
};

AddThinkToEnt(self, "Think");
Msg("R277Q_THINK_START\n");
