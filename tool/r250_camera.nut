// R250 临时取证脚本：把玩家放到 maze_c3 中央主线的 y=1180 处，
// 正对 y1420..1646 的错位低台；仅用于 before/after 同机位截图。
// 取证后恢复正式 BSP/NAV 并删除此脚本，不进入正式地图。
Msg("R250_CAM_SCRIPT_LOAD\n");

self.ValidateScriptScope();
local first_tick = true;
self.GetScriptScope().Think <- function()
{
    // 单人 listen server 里 player 实体可能先枚举到 BOT；把全部幸存者一起搬到机位，
    // 保证本地玩家一定在相机点。
    local ent = null;
    while ((ent = Entities.FindByClassname(ent, "player")) != null)
    {
        // 脚底 z=100（眼高约 164），y=1180 距低台北缘约 240 单位。
        ent.SetOrigin(Vector(1920, 1180, 100));
        // yaw 90 朝 +y（南），pitch 14 俯视西 24 / 东 16 / 中央 12 三层台面。
        ent.SetAngles(QAngle(14, 90, 0));
        ent.SnapEyeAngles(QAngle(14, 90, 0));
        ent.SetHealth(100);
        ent.SetVelocity(Vector(0, 0, 0));
        if (first_tick)
        {
            local o = ent.GetOrigin();
            local a = ent.GetAngles();
            Msg("R250_CAM_POS " + o.x + " " + o.y + " " + o.z + "\n");
            Msg("R250_CAM_ANG " + a.x + " " + a.y + " " + a.z + "\n");
            first_tick = false;
        }
    }
    return 0.1;
};

AddThinkToEnt(self, "Think");
Msg("R250_CAM_THINK_START\n");
