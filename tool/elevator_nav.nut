// elevator_nav.nut —— 电梯 NAV 两阶段探针
// 阶段 A：电梯在底层，全量 nav_generate 生成底层 + 门外。
// 阶段 B：地图重载后，把电梯开到顶层，在顶层轿厢/门外补 nav_mark_walkable，
//         再 nav_generate_incremental + nav_save，避免全量重建把底层抹掉。
// 关键：nav_mark_walkable 是控制台命令，不是 VMF 实体。

Msg("ELEV_NAV_SCRIPT_LOAD\n");

self.ValidateScriptScope();

host <- null;
tick <- 0.0;
phase <- 0;          // 0=底层全量，1=顶层增量，2=完成
state <- 0;
next_time <- 0.0;
idx <- 0;

marks_bottom <- [
    Vector(0, 0, 48),
    Vector(0, -120, 48),
];
marks_top <- [
    Vector(0, 0, 208),
    Vector(0, -120, 208),
];

self.GetScriptScope().Think <- function()
{
    tick = tick + 0.25;

    if (host == null)
    {
        try { host = GetListenServerHost(); } catch (e) { host = null; }
        if (host == null)
            return 0.25;
        Msg("ELEV_NAV_HOST name=" + host.GetPlayerName() + "\n");

        local n = -1;
        try { n = NavMesh.GetNavAreaCount(); } catch (e) { n = -1; }
        Msg("ELEV_NAV_COUNT_BEFORE n=" + n + "\n");

        if (n >= 32)
        {
            Msg("ELEV_NAV_SKIP_ALREADY_DONE n=" + n + "\n");
            phase = 2;
            return 0.25;
        }
        if (n > 0)
        {
            phase = 1;
            Msg("ELEV_NAV_PHASE_TOP n=" + n + "\n");
        }
        else
        {
            phase = 0;
            Msg("ELEV_NAV_PHASE_BOTTOM\n");
        }

        EntFire("elevator_nav_cmd", "Command", "sv_cheats 1");
        Msg("ELEV_NAV_CHEATS\n");
    }

    // 底层全量阶段
    if (phase == 0)
    {
        if (state == 0)
        {
            if (idx >= marks_bottom.len())
            {
                state = 2;
                next_time = tick + 1.0;
                return 0.25;
            }
            local p = marks_bottom[idx];
            host.SetOrigin(p);
            host.SetVelocity(Vector(0, 0, 0));
            host.SetHealth(100);
            Msg("ELEV_NAV_MOVE_BOTTOM i=" + idx + " p=" + p.x + "," + p.y + "," + p.z + "\n");
            state = 1;
            next_time = tick + 0.6;
        }
        else if (state == 1)
        {
            if (tick >= next_time)
            {
                EntFire("elevator_nav_cmd", "Command", "nav_mark_walkable");
                Msg("ELEV_NAV_MARK_BOTTOM i=" + idx + "\n");
                idx++;
                state = 0;
            }
        }
        else if (state == 2 && tick >= next_time)
        {
            EntFire("elevator_nav_cmd", "Command", "nav_generate");
            Msg("ELEV_NAV_GENERATE\n");
            phase = 2;
        }
        return 0.25;
    }

    // 顶层增量阶段：先把电梯开到顶，再标记顶层轿厢和门外
    if (phase == 1)
    {
        if (state == 0)
        {
            EntFire("elevator_1", "MoveToFloor", "elevator_1_top");
            Msg("ELEV_NAV_ELEV_TO_TOP\n");
            state = 1;
            next_time = tick + 5.0;
        }
        else if (state == 1 && tick >= next_time)
        {
            idx = 0;
            state = 2;
        }
        else if (state == 2)
        {
            if (idx >= marks_top.len())
            {
                state = 4;
                next_time = tick + 1.0;
                return 0.25;
            }
            local p = marks_top[idx];
            host.SetOrigin(p);
            host.SetVelocity(Vector(0, 0, 0));
            host.SetHealth(100);
            Msg("ELEV_NAV_MOVE_TOP i=" + idx + " p=" + p.x + "," + p.y + "," + p.z + "\n");
            state = 3;
            next_time = tick + 0.6;
        }
        else if (state == 3 && tick >= next_time)
        {
            EntFire("elevator_nav_cmd", "Command", "nav_mark_walkable");
            Msg("ELEV_NAV_MARK_TOP i=" + idx + "\n");
            idx++;
            state = 2;
        }
        else if (state == 4 && tick >= next_time)
        {
            EntFire("elevator_nav_cmd", "Command", "nav_generate_incremental");
            Msg("ELEV_NAV_GENERATE_INCREMENTAL\n");
            state = 5;
            next_time = tick + 2.0;
        }
        else if (state == 5 && tick >= next_time)
        {
            EntFire("elevator_nav_cmd", "Command", "nav_save");
            Msg("ELEV_NAV_SAVE\n");
            state = 6;
            next_time = tick + 2.0;
        }
        else if (state == 6 && tick >= next_time)
        {
            local n = -1;
            try { n = NavMesh.GetNavAreaCount(); } catch (e) { n = -1; }
            Msg("ELEV_NAV_INCREMENTAL_DONE n=" + n + "\n");
            phase = 2;
        }
        return 0.25;
    }

    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("ELEV_NAV_THINK_START\n");
