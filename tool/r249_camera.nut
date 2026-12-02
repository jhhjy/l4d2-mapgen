// R249 临时取证脚本：把玩家放到 maze_c2 中央主线 y=800 处，正对南向 U 型高台。
// 仅用于截图，不属于正式地图；取证后恢复正式 BSP/NAV 并删除此脚本。
Msg("R249_CAM_SCRIPT_LOAD\n");

self.ValidateScriptScope();
local first_tick = true;
self.GetScriptScope().Think <- function()
{
    // 单人 listen server 里 player 实体可能先枚举到 BOT；把全部幸存者一起搬到机位，
    // 保证本地玩家一定在相机点，避免之前拍到出生室。
    local ent = null;
    while ((ent = Entities.FindByClassname(ent, "player")) != null)
    {
        // 脚底 z=100（眼高约 164），y=1050 距 U 台前缘约 310 单位。
        ent.SetOrigin(Vector(1920, 1050, 100));
        // yaw 90 朝 +y（南），pitch 18 俯视台面与台阶。
        ent.SetAngles(QAngle(18, 90, 0));
        ent.SnapEyeAngles(QAngle(18, 90, 0));
        ent.SetHealth(100);
        ent.SetVelocity(Vector(0, 0, 0));
        if (first_tick)
        {
            local o = ent.GetOrigin();
            local a = ent.GetAngles();
            Msg("R249_CAM_POS " + o.x + " " + o.y + " " + o.z + "\n");
            Msg("R249_CAM_ANG " + a.x + " " + a.y + " " + a.z + "\n");
            first_tick = false;
        }
    }
    return 0.1;
};

AddThinkToEnt(self, "Think");
Msg("R249_CAM_THINK_START\n");
