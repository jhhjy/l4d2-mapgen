// R244 临时取证脚本：站在 metro_c2 下层左侧站台，朝北看站台边缘盲道钉。
// 仅用于截图，不属于正式地图；取证后正式 BSP 不含此脚本。
Msg("R244_CAM_SCRIPT_LOAD\n");

self.ValidateScriptScope();
local first_tick = true;
self.GetScriptScope().Think <- function()
{
    local p = Entities.FindByClassname(null, "player");
    if (p)
    {
        // 站在黄条顶面 z=-666；脚底 origin，眼位约 -602。
        p.SetOrigin(Vector(-3300, -160, -666));
        // yaw 0 沿站台边缘向东，pitch 15 俯拍长条盲道钉。
        p.SetAngles(QAngle(15, 0, 0));
        p.SnapEyeAngles(QAngle(15, 0, 0));
        p.SetHealth(100);
        p.SetVelocity(Vector(0, 0, 0));
        if (first_tick)
        {
            local o = p.GetOrigin();
            local a = p.GetAngles();
            Msg("R244_CAM_POS " + o.x + " " + o.y + " " + o.z + "\n");
            Msg("R244_CAM_ANG " + a.x + " " + a.y + " " + a.z + "\n");
            first_tick = false;
        }
    }
    return 0.1;
};

AddThinkToEnt(self, "Think");
Msg("R244_CAM_THINK_START\n");
