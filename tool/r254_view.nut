// R254 只读机位脚本：把真人临时放在楼梯井东侧，朝西看钢梯，仅用于截图。
Msg("R254_VIEW_LOAD\n");
self.ValidateScriptScope();
done <- false;

self.GetScriptScope().Think <- function()
{
    if (!done)
    {
        local host = null;
        try { host = GetListenServerHost(); } catch (e) { host = null; }
        if (host == null)
            return 0.25;
        done = true;
        // 脚底放在楼梯井地坪 z0，眼位约 z64；朝西看 13 级钢梯。
        host.SetOrigin(Vector(2180, 1700, 0));
        host.SetAngles(QAngle(8, 90, 0));
        host.SnapEyeAngles(QAngle(8, 90, 0));
        host.SetHealth(100);
        host.SetVelocity(Vector(0, 0, 0));
        Msg("R254_VIEW_POS x=2180 y=1700 z=0 ang=8,90,0\n");
    }
    return 0.25;
};
AddThinkToEnt(self, "Think");
Msg("R254_VIEW_THINK_START\n");
