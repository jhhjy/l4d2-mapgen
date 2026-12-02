// elevator_nav_finalize2.nut —— 用客户端控制台执行 nav_analyze + nav_save
// 背景：point_servercommand 发 nav_edit/nav_analyze 在本图未真正触发分析；
// 历史稳定做法是 bind "+"sv_cheats 1;nav_analyze"+" 由客户端控制台执行。
Msg("ELEV_FINAL2_LOAD\n");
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
        Msg("ELEV_FINAL2_HOST name=" + host.GetPlayerName() + "\n");
        // 先确保作弊模式，再留出 1.5 秒让服务器真正接受。
        SendToConsole("sv_cheats 1");
        SendToConsole("echo ELEV_FINAL2_CHEATS");
        Msg("ELEV_FINAL2_CHEATS\n");
        state = 1;
        next_time = tick + 1.5;
    }
    else if (state == 1 && tick >= next_time)
    {
        // 历史 F9 脚本证明 nav_analyze 不需要先 nav_edit；直接执行会输出
        // "Finding hiding spots...DONE" 与 encounter spots。
        SendToConsole("nav_analyze");
        SendToConsole("echo ELEV_FINAL2_ANALYZE_SENT");
        Msg("ELEV_FINAL2_ANALYZE\n");
        state = 2;
        next_time = tick + 6.0;
    }
    else if (state == 2 && tick >= next_time)
    {
        // 分析结束后显式保存；若引擎已自动保存，这里再保存一次是无害的。
        SendToConsole("nav_save");
        SendToConsole("echo ELEV_FINAL2_SAVE_SENT");
        Msg("ELEV_FINAL2_SAVE\n");
        state = 3;
        next_time = tick + 2.0;
    }
    else if (state == 3 && tick >= next_time)
    {
        Msg("ELEV_FINAL2_DONE n=" + NavMesh.GetNavAreaCount() + "\n");
        done = true;
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("ELEV_FINAL2_THINK_START\n");
