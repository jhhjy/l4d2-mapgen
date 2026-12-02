// elevator_nav_scan.nut —— 在已生成的 NAV 上扫格，列出存在的 nav 面中心
// 只读查询；不生成 NAV、不改 BSP。
Msg("ELEV_SCAN_LOAD\n");
self.ValidateScriptScope();
done <- false;

self.GetScriptScope().Think <- function()
{
    if (done)
        return 0.25;

    local host = null;
    try { host = GetListenServerHost(); } catch (e) { host = null; }
    if (host == null)
        return 0.25;

    done = true;
    Msg("ELEV_SCAN_COUNT n=" + NavMesh.GetNavAreaCount() + "\n");

    local seen = {};
    for (local z = 16; z <= 176; z += 160)
    {
        for (local x = -304; x <= 304; x += 48)
        {
            for (local y = -304; y <= 304; y += 48)
            {
                local a = null;
                try { a = NavMesh.GetNavArea(Vector(x, y, z), 8); } catch (e) { a = null; }
                if (a == null)
                    continue;
                local id = a.GetID();
                if (id in seen)
                    continue;
                seen[id] <- true;
                local c = a.GetCenter();
                Msg("ELEV_SCAN_AREA id=" + id + " c=" + c.x + "," + c.y + "," + c.z + "\n");
            }
        }
    }
    Msg("ELEV_SCAN_DONE unique=" + seen.len() + "\n");
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("ELEV_SCAN_THINK_START\n");
