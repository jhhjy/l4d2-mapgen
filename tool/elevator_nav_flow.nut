// elevator_nav_flow.nut —— 对已 analyze 的 NAV 重算 flow，再保存
Msg("ELEV_FLOW_LOAD\n");
self.ValidateScriptScope();
done <- false;
state <- 0;
tick <- 0.0;
next_time <- 0.0;

self.GetScriptScope().Think <- function()
{
    tick = tick + 0.25;
    if (done)
        return 0.25;
    local host = null;
    try { host = GetListenServerHost(); } catch (e) { host = null; }
    if (host == null)
        return 0.25;

    if (state == 0)
    {
        Msg("ELEV_FLOW_HOST name=" + host.GetPlayerName() + "\n");
        EntFire("elevator_nav_cmd", "Command", "sv_cheats 1");
        Msg("ELEV_FLOW_CHEATS\n");
        state = 1;
        next_time = tick + 1.0;
    }
    else if (state == 1 && tick >= next_time)
    {
        EntFire("elevator_nav_cmd", "Command", "nav_edit 1");
        EntFire("elevator_nav_cmd", "Command", "nav_recompute_flow");
        EntFire("elevator_nav_cmd", "Command", "echo ELEV_FLOW_SENT");
        Msg("ELEV_FLOW_RECOMPUTE\n");
        state = 2;
        next_time = tick + 3.0;
    }
    else if (state == 2 && tick >= next_time)
    {
        EntFire("elevator_nav_cmd", "Command", "nav_save");
        Msg("ELEV_FLOW_SAVE\n");
        state = 3;
        next_time = tick + 2.0;
    }
    else if (state == 3 && tick >= next_time)
    {
        Msg("ELEV_FLOW_DONE n=" + NavMesh.GetNavAreaCount() + "\n");
        done = true;
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("ELEV_FLOW_THINK_START\n");
