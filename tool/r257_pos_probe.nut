// R257 只读玩家位置探针：不 SetOrigin、不 SetHealth、不干扰 BOT 寻路。
// 用于 setpos 把本地人类放上 skyscraper_c2 屋顶检修台后，观察 BOT 能否自行上台。
Msg("R257_POS_SCRIPT_LOAD\n");
self.ValidateScriptScope();

pos_tick <- 0.0;
pos_next <- 0.0;

self.GetScriptScope().Think <- function()
{
    pos_tick = pos_tick + 0.25;
    if (pos_tick >= pos_next)
    {
        local all = [];
        local p = null;
        while ((p = Entities.FindByClassname(p, "player")) != null)
            all.append(p);

        local i = 0;
        foreach (q in all)
        {
            local nm = "?";
            try { nm = q.GetPlayerName(); } catch (e) { nm = "ERR"; }
            local o = q.GetOrigin();
            Msg("R257_POS2 t=" + pos_tick + " i=" + i + " name=" + nm
                + " x=" + o.x + " y=" + o.y + " z=" + o.z + "\n");
            i++;
        }
        pos_next = pos_tick + 1.0;
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R257_POS_THINK_START\n");
