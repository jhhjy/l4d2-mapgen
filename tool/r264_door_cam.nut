// R264 门洞灯光相机探针：自动把主机钉在洞口中心，朝西看检修灯。
// 只读画面，不改正式地图；由 _r264_door_probe.bsp 的 logic_script 调用。
Msg("R264_DOOR_CAM_LOAD\n");
self.ValidateScriptScope();
host <- null;

self.GetScriptScope().Think <- function()
{
    local all = [];
    local p = null;
    while ((p = Entities.FindByClassname(p, "player")) != null)
        all.append(p);

    // listen server 优先取主机；失败再按非 Bot 玩家兜底。
    local lsh = null;
    try { lsh = GetListenServerHost(); } catch (e) { lsh = null; }
    if (lsh != null)
        host = lsh;
    else
    {
        local human = null;
        foreach (q in all)
        {
            local is_bot = true;
            try { is_bot = IsPlayerABot(q); } catch (e) { is_bot = true; }
            if (!is_bot)
            {
                human = q;
                break;
            }
        }
        if (human != null)
            host = human;
    }

    if (host != null)
    {
        // 洞口中心 y=-280；相机在墙东侧 x=-2895，z380，yaw 180 正西。
        host.SetOrigin(Vector(-2895, -280, 380));
        host.SetAngles(QAngle(0, 180, 0));
        host.SnapEyeAngles(QAngle(0, 180, 0));
        host.SetVelocity(Vector(0, 0, 0));
        host.SetHealth(100);
        local o = host.GetOrigin();
        Msg("R264_CAM_POS x=" + o.x + " y=" + o.y + " z=" + o.z + "\n");
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R264_DOOR_CAM_THINK\n");
