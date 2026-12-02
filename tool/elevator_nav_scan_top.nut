// elevator_nav_scan_top.nut —— 只读扫顶层 z=192 的 nav 面分布
Msg("ELEV_QUERY_LOAD\n");
self.ValidateScriptScope();
done <- false;

function AreaLog(tag, pos)
{
    local a = null;
    try { a = NavMesh.GetNavArea(pos, 50); } catch (e) { a = null; }
    if (a == null)
        return;
    local c = null;
    try { c = a.GetCenter(); } catch (e) { c = null; }
    Msg("ELEV_TOP_SCAN tag=" + tag + " id=" + a.GetID()
        + " c=" + (c == null ? "null" : (c.x + "," + c.y + "," + c.z)) + "\n");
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
    Msg("ELEV_QUERY_COUNT n=" + NavMesh.GetNavAreaCount() + "\n");
    local xs = [-160, -120, -80, -40, 0, 40, 80, 120, 160];
    local ys = [-200, -160, -120, -96, -80, -64, 0, 64, 120, 160, 200];
    foreach (x in xs)
    {
        foreach (y in ys)
        {
            AreaLog("p" + x + "_" + y, Vector(x, y, 192));
        }
    }
    Msg("ELEV_QUERY_DONE\n");
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("ELEV_QUERY_THINK_START\n");
