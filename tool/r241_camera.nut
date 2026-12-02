// R241 临时取证脚本：把玩家钉在走道北端（2140,2040,264），
// yaw 270 朝南沿走道俯视，pitch 45 看清踏板、栏杆和 12 级楼梯。
// 只用于截图，不属于正式地图。
Msg("R241_CAM_SCRIPT_LOAD\n");

self.ValidateScriptScope();
local first_tick = true;
self.GetScriptScope().Think <- function()
{
    local p = Entities.FindByClassname(null, "player");
    if (p)
    {
        p.SetOrigin(Vector(2140, 2040, 264));
        // SetAngles 只改服务器实体角；客户端视角还需要 SnapEyeAngles。
        p.SetAngles(QAngle(45, 270, 0));
        p.SnapEyeAngles(QAngle(45, 270, 0));
        // AddFlag 在 L4D2 player scope 不存在；每 0.1 秒回血并清速度，避免跌落或 horde 推挤。
        p.SetHealth(100);
        p.SetVelocity(Vector(0, 0, 0));
        if (first_tick)
        {
            local o = p.GetOrigin();
            local a = p.GetAngles();
            Msg("R241_CAM_POS " + o.x + " " + o.y + " " + o.z + "\n");
            Msg("R241_CAM_ANG " + a.x + " " + a.y + " " + a.z + "\n");
            first_tick = false;
        }
    }
    return 0.1;
};

AddThinkToEnt(self, "Think");
Msg("R241_CAM_THINK_START\n");
