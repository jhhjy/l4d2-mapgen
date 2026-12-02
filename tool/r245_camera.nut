// R245 临时取证脚本：站在 metro_c1 第二组下层黄线顶面，朝东看长条盲道。
// 仅用于截图，不属于正式地图；取证后恢复正式 BSP/NAV 并删除此脚本。
Msg("R245_CAM_SCRIPT_LOAD\n");

self.ValidateScriptScope();
local first_tick = true;
self.GetScriptScope().Think <- function()
{
    local p = Entities.FindByClassname(null, "player");
    if (p)
    {
        // 第二组黄线：x -2133..-558，y -1505..-1469，顶面 z=-666。
        p.SetOrigin(Vector(-2100, -1487, -666));
        // Source yaw 0 朝东 +x；pitch 15 俯拍长条。
        p.SetAngles(QAngle(15, 0, 0));
        p.SnapEyeAngles(QAngle(15, 0, 0));
        p.SetHealth(100);
        p.SetVelocity(Vector(0, 0, 0));
        if (first_tick)
        {
            local o = p.GetOrigin();
            local a = p.GetAngles();
            Msg("R245_CAM_POS " + o.x + " " + o.y + " " + o.z + "\n");
            Msg("R245_CAM_ANG " + a.x + " " + a.y + " " + a.z + "\n");
            first_tick = false;
        }
    }
    return 0.1;
};

AddThinkToEnt(self, "Think");
Msg("R245_CAM_THINK_START\n");
