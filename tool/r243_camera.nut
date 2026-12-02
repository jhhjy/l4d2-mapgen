// R243 临时取证脚本：站在 metro_c3 e0 西侧楼梯下方，朝北看首级踏步黄色防滑条。
// 仅用于截图，不属于正式地图；取证后正式 BSP 不含此脚本。
Msg("R243_CAM_SCRIPT_LOAD\n");

self.ValidateScriptScope();
local first_tick = true;
self.GetScriptScope().Think <- function()
{
    local p = Entities.FindByClassname(null, "player");
    if (p)
    {
        // 玩家 origin 是脚底；地面 z=-764，眼位约 -700。
        p.SetOrigin(Vector(-970, -1480, -764));
        // yaw 90 朝北，pitch 20 俯视首级踏步。
        p.SetAngles(QAngle(18, 70, 0));
        p.SnapEyeAngles(QAngle(18, 70, 0));
        p.SetHealth(100);
        p.SetVelocity(Vector(0, 0, 0));
        if (first_tick)
        {
            local o = p.GetOrigin();
            local a = p.GetAngles();
            Msg("R243_CAM_POS " + o.x + " " + o.y + " " + o.z + "\n");
            Msg("R243_CAM_ANG " + a.x + " " + a.y + " " + a.z + "\n");
            first_tick = false;
        }
    }
    return 0.1;
};

AddThinkToEnt(self, "Think");
Msg("R243_CAM_THINK_START\n");









