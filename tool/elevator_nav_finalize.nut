// elevator_nav_finalize.nut —— 对已生成的 NAV 执行 nav_analyze + nav_save
// 不生成新面，只修复 flow，供 BOT 使用。
// nav_analyze 是作弊命令；先单独等 sv_cheats 生效，再进 nav_edit 后分析。
Msg("ELEV_FINAL_LOAD\n");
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
        Msg("ELEV_FINAL_HOST name=" + host.GetPlayerName() + "\n");
        EntFire("elevator_nav_cmd", "Command", "sv_cheats 1");
        Msg("ELEV_FINAL_CHEATS\n");
        state = 1;
        next_time = tick + 1.0;
    }
    else if (state == 1 && tick >= next_time)
    {
        EntFire("elevator_nav_cmd", "Command", "nav_edit 1");
        EntFire("elevator_nav_cmd", "Command", "echo ELEV_EDIT_ON");
        Msg("ELEV_FINAL_EDIT_ON\n");
        state = 2;
        next_time = tick + 1.0;
    }
    else if (state == 2 && tick >= next_time)
    {
        EntFire("elevator_nav_cmd", "Command", "nav_analyze");
        EntFire("elevator_nav_cmd", "Command", "echo ELEV_ANALYZE_SENT");
        Msg("ELEV_FINAL_ANALYZE\n");
        state = 3;
        next_time = tick + 4.0;
    }
    else if (state == 3 && tick >= next_time)
    {
        EntFire("elevator_nav_cmd", "Command", "nav_save");
        Msg("ELEV_FINAL_SAVE\n");
        state = 4;
        next_time = tick + 2.0;
    }
    else if (state == 4 && tick >= next_time)
    {
        Msg("ELEV_FINAL_DONE n=" + NavMesh.GetNavAreaCount() + "\n");
        done = true;
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("ELEV_FINAL_THINK_START\n");
