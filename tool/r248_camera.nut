// R248 临时取证脚本：把玩家放到 island_c1 西南岸线，复用 R235 机位。
// 仅用于截图，不属于正式地图；取证后恢复正式 BSP/NAV 并删除此脚本。
Msg("R248_CAM_SCRIPT_LOAD\n");

self.ValidateScriptScope();
local first_tick = true;
self.GetScriptScope().Think <- function()
{
    local p = Entities.FindByClassname(null, "player");
    if (p)
    {
        // R235 同机位：脚底 z=200，眼高约 64，实际 pos z=262。
        p.SetOrigin(Vector(-3000, -3000, 200));
        // Source yaw 0 朝东；270 朝南偏西，pitch 8 稍微俯视岸线。
        p.SetAngles(QAngle(8, 270, 0));
        p.SnapEyeAngles(QAngle(8, 270, 0));
        p.SetHealth(100);
        p.SetVelocity(Vector(0, 0, 0));
        if (first_tick)
        {
            local o = p.GetOrigin();
            local a = p.GetAngles();
            Msg("R248_CAM_POS " + o.x + " " + o.y + " " + o.z + "\n");
            Msg("R248_CAM_ANG " + a.x + " " + a.y + " " + a.z + "\n");
            first_tick = false;
        }
    }
    return 0.1;
};

AddThinkToEnt(self, "Think");
Msg("R248_CAM_THINK_START\n");
