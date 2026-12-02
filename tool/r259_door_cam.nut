// R259 门洞相机探针：把本地人类玩家钉在 area 283，
// 朝西拍 111 宽检修口与 z388 上步；只读画面，不改正式地图。
Msg("R259_DOOR_CAM_LOAD\n");
self.ValidateScriptScope();
host <- null;

self.GetScriptScope().Think <- function()
{
    local all = [];
    local p = null;
    while ((p = Entities.FindByClassname(p, "player")) != null)
        all.append(p);

    // IsBot() 在本机探针里会抛 ERR，不能依赖它；优先取 listen server 主机。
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
        // 站在 area 283 东侧地面，面向西看检修口；眼睛高度由引擎自动抬升。
        host.SetOrigin(Vector(-2900, -230, 376));
        host.SetAngles(QAngle(0, 270, 0));
        host.SnapEyeAngles(QAngle(0, 270, 0));
        host.SetVelocity(Vector(0, 0, 0));
        host.SetHealth(100);
        local o = host.GetOrigin();
        Msg("R259_CAM_POS x=" + o.x + " y=" + o.y + " z=" + o.z + "\n");
    }
    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R259_DOOR_CAM_THINK\n");
