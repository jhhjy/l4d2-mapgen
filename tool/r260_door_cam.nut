// R260 门框相机探针：把主机钉在检修口东侧屋顶地面，朝西拍门框/导轨/灯。
// 只读画面，不改正式地图；由 _r260_door_probe.bsp 的 logic_script 调用。
Msg("R260_DOOR_CAM_LOAD\n");
self.ValidateScriptScope();
host <- null;

self.GetScriptScope().Think <- function()
{
    local all = [];
    local p = null;
    while ((p = Entities.FindByClassname(p, "player")) != null)
        all.append(p);

    // 本机 listen server 优先取主机；失败再按非 Bot 玩家兜底。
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
        // 复用 R259 已验证的机位：x=-2900 在墙东侧，y=-230 靠近洞口北缘，
        // z=376 为屋顶地面；这个机位能同时看到洞口、门框和灯。
        host.SetOrigin(Vector(-2900, -230, 376));
        host.SetAngles(QAngle(0, 240, 0));
        host.SnapEyeAngles(QAngle(0, 240, 0));
        host.SetVelocity(Vector(0, 0, 0));
        host.SetHealth(100);
        local o = host.GetOrigin();
        Msg("R260_CAM_POS x=" + o.x + " y=" + o.y + " z=" + o.z + "\n");
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R260_DOOR_CAM_THINK\n");
