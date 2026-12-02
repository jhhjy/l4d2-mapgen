// R246 临时取证脚本：把玩家放到 island_c2 西南岸线同机位，朝西北看湿沙与海。
// 仅用于截图，不属于正式地图；取证后恢复正式 BSP/NAV 并删除此脚本。
Msg("R246_CAM_SCRIPT_LOAD\n");

self.ValidateScriptScope();
local first_tick = true;
self.GetScriptScope().Think <- function()
{
    local p = Entities.FindByClassname(null, "player");
    if (p)
    {
        // 眼高约 64；脚底 248 让镜头落在 z≈312，和 R236 相机同高。
        p.SetOrigin(Vector(-4100, -4100, 248));
        // Source yaw 0 朝东；315 朝西北，pitch 0 平视海面。
        p.SetAngles(QAngle(0, 315, 0));
        p.SnapEyeAngles(QAngle(0, 315, 0));
        p.SetHealth(100);
        p.SetVelocity(Vector(0, 0, 0));
        if (first_tick)
        {
            local o = p.GetOrigin();
            local a = p.GetAngles();
            Msg("R246_CAM_POS " + o.x + " " + o.y + " " + o.z + "\n");
            Msg("R246_CAM_ANG " + a.x + " " + a.y + " " + a.z + "\n");
            first_tick = false;
        }
    }
    return 0.1;
};

AddThinkToEnt(self, "Think");
Msg("R246_CAM_THINK_START\n");
