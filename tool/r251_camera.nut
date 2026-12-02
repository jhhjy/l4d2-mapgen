// R251 临时取证脚本：站到 skyscraper_c2 出生屋顶西南侧，
// 从北向南看 24 高检修台、空调与排风帽；仅用于 before/after 同机位截图。
// 只移动 listen server 主机，其他 BOT 留在出生点（在视野右侧外），避免镜头穿模。
// 取证后恢复正式 BSP/NAV 并删除此脚本，不进入正式地图。
Msg("R251_CAM_SCRIPT_LOAD\n");

self.ValidateScriptScope();
local first_tick = true;
self.GetScriptScope().Think <- function()
{
    local host = GetListenServerHost();
    if (!host)
    {
        // 兜底：极端情况下取第一个 player，至少保证有相机点。
        host = Entities.FindByClassname(null, "player");
    }
    if (host)
    {
        // 脚底 z=376（屋顶地面），眼高约 440；x=-3100 在检修台正北。
        host.SetOrigin(Vector(-3100, -110, 376));
        // yaw 270 朝 -y（南），pitch 10 轻微俯视 400 高台面与 484 高排风帽。
        host.SetAngles(QAngle(10, 270, 0));
        host.SnapEyeAngles(QAngle(10, 270, 0));
        host.SetHealth(100);
        host.SetVelocity(Vector(0, 0, 0));
        if (first_tick)
        {
            local o = host.GetOrigin();
            local a = host.GetAngles();
            Msg("R251_CAM_POS " + o.x + " " + o.y + " " + o.z + "\n");
            Msg("R251_CAM_ANG " + a.x + " " + a.y + " " + a.z + "\n");
            first_tick = false;
        }
    }
    return 0.1;
};

AddThinkToEnt(self, "Think");
Msg("R251_CAM_THINK_START\n");
