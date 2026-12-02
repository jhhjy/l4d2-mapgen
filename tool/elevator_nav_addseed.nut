// elevator_nav_addseed.nut —— 在顶层楼板靠门边补一个 nav 种子面
// 目的：info_elevator_floor top 在 (0,0,192)，但中心是井道洞；
// 在 y=-96 的实体楼板边缘打 nav_mark_walkable，让楼层匹配能找到 192 的面。
Msg("ELEV_ADDSEED_LOAD\n");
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
        Msg("ELEV_ADDSEED_HOST name=" + host.GetPlayerName() + "\n");
        SendToConsole("sv_cheats 1");
        EntFire("elevator_nav_cmd", "Command", "sv_cheats 1");
        Msg("ELEV_ADDSEED_CHEATS\n");
        state = 1;
        next_time = tick + 1.0;
    }
    else if (state == 1 && tick >= next_time)
    {
        // 先把电梯开到顶层，保证轿厢和顶层门都到位。
        EntFire("elevator_1", "MoveToFloor", "elevator_1_top");
        Msg("ELEV_ADDSEED_ELEV_TO_TOP\n");
        state = 2;
        next_time = tick + 5.0;
    }
    else if (state == 2 && tick >= next_time)
    {
        // 顶层楼板在井道洞外侧从 y=±80 开始；y=-96 是实体楼板，
        // 玩家脚底 z=208（楼面 192 + 玩家脚底偏移 16）。
        host.SetOrigin(Vector(0, -96, 208));
        host.SetVelocity(Vector(0, 0, 0));
        host.SetHealth(100);
        Msg("ELEV_ADDSEED_MOVE p=0,-96,208\n");
        state = 3;
        next_time = tick + 0.7;
    }
    else if (state == 3 && tick >= next_time)
    {
        EntFire("elevator_nav_cmd", "Command", "nav_mark_walkable");
        Msg("ELEV_ADDSEED_MARK\n");
        state = 4;
        next_time = tick + 0.7;
    }
    else if (state == 4 && tick >= next_time)
    {
        EntFire("elevator_nav_cmd", "Command", "nav_generate_incremental");
        Msg("ELEV_ADDSEED_INCREMENTAL\n");
        state = 5;
        next_time = tick + 4.0;
    }
    else if (state == 5 && tick >= next_time)
    {
        EntFire("elevator_nav_cmd", "Command", "nav_save");
        Msg("ELEV_ADDSEED_SAVE n=" + NavMesh.GetNavAreaCount() + "\n");
        state = 6;
        next_time = tick + 2.0;
    }
    else if (state == 6 && tick >= next_time)
    {
        Msg("ELEV_ADDSEED_DONE n=" + NavMesh.GetNavAreaCount() + "\n");
        done = true;
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("ELEV_ADDSEED_THINK_START\n");
