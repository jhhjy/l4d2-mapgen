// r450_elev_probe.nut —— wheat c2 切洞版电梯实动测试（v2 时间窗修正）
//
// 目的：验证 func_elevator 在「加 origin + 楼板切洞」后能否真正载人升降。
// v1 实测已确认上行 540→890、x/y 零漂移、玩家随行；本版只修两个问题：
//   ① Squirrel 没有 Math 命名空间，浮点绝对值必须用 fabs()；
//   ② 350u 行程实际约 21 秒（约 16.7 u/s），判定窗口从 14s 放宽到 27s。
//
// PASS 条件：
//   1) 上行后 elev_z 在 890±16，下行后回到 540±16；
//   2) 全程 |elev_x + 2585.73| < 2 且 |elev_y + 1906.91| < 2（只垂直动）；
//   3) 玩家 z 随轿厢：上行后 > 800，下行后 < 620。

Msg("R450_ELEV_SCRIPT_LOAD\n");

self.ValidateScriptScope();

local elev = null;
local host = null;
local t0 = 0.0;
local phase = 0;
local done = false;

local CAR_X = -2585.73;
local CAR_Y = -1906.91;
local CAR_Z = 540.0;
local TOP_Z = 890.0;

function findElevator()
{
    return Entities.FindByName(null, "elevator_0");
}

function findHost()
{
    local h = null;
    try { h = GetListenServerHost(); } catch (e) { h = null; }
    if (h != null)
        return h;
    local p = null;
    while ((p = Entities.FindByClassname(p, "player")) != null)
    {
        local isBot = true;
        try { isBot = IsPlayerABot(p); } catch (e) { isBot = true; }
        if (!isBot)
            return p;
    }
    return null;
}

function report(tag)
{
    if (elev == null)
    {
        Msg("R450 " + tag + " elev=null\n");
        return;
    }
    local o = elev.GetOrigin();
    local pz = (host != null) ? host.GetOrigin().z : -99999.0;
    Msg("R450 " + tag + " elev_z=" + o.z + " elev_x=" + o.x + " elev_y=" + o.y +
        " player_z=" + pz + "\n");
}

self.GetScriptScope().Think <- function()
{
    if (done)
        return 0.5;

    if (elev == null)
        elev = findElevator();
    if (host == null)
        host = findHost();
    if (elev == null || host == null)
        return 0.25;

    if (t0 == 0.0)
    {
        t0 = Time();
        Msg("R450_ELEV_READY t0=" + t0 + "\n");
        report("INIT");
    }

    local dt = Time() - t0;

    // 3.0s：把主机放进轿厢（地板 540，抬高 56 避免 hull 嵌进碰撞垫）
    if (phase == 0 && dt >= 3.0)
    {
        host.SetOrigin(Vector(CAR_X, CAR_Y, CAR_Z + 56.0));
        host.SetAngles(QAngle(0, 270, 0));
        host.SnapEyeAngles(QAngle(0, 270, 0));
        host.SetVelocity(Vector(0, 0, 0));
        host.SetHealth(100);
        report("BOARD");
        phase = 1;
    }

    if (phase == 1 && dt >= 5.0)
    {
        report("SETTLE");
        phase = 2;
    }

    // 5.5s：上行
    if (phase == 2 && dt >= 5.5)
    {
        EntFire("elevator_0", "MoveToFloor", "top", 0.0, null);
        Msg("R450 PRESS MoveToFloor top\n");
        phase = 3;
    }

    // 上行途中采样，证明是连续移动
    if (phase == 3 && dt >= 10.0) { report("UP_T1"); phase = 4; }
    if (phase == 4 && dt >= 15.0) { report("UP_T2"); phase = 5; }
    if (phase == 5 && dt >= 20.0) { report("UP_T3"); phase = 6; }
    if (phase == 6 && dt >= 24.0) { report("UP_T4"); phase = 7; }

    // 27.0s：上行判定（350u / ~16.7 u/s ≈ 21s，留 6s 余量）
    if (phase == 7 && dt >= 27.0)
    {
        report("AFTER_UP");
        local o = elev.GetOrigin();
        local pz = host.GetOrigin().z;
        local okZ = (o.z > TOP_Z - 16.0 && o.z < TOP_Z + 16.0);
        local okX = (fabs(o.x - CAR_X) < 2.0) && (fabs(o.y - CAR_Y) < 2.0);
        local okP = (pz > 800.0);
        Msg("R450 CHECK_UP " + ((okZ && okX && okP) ? "PASS" : "FAIL") +
            " okZ=" + okZ + " okXY=" + okX + " okPlayer=" + okP + "\n");
        phase = 8;
    }

    // 27.5s：下行
    if (phase == 8 && dt >= 27.5)
    {
        EntFire("elevator_0", "MoveToFloor", "bottom", 0.0, null);
        Msg("R450 PRESS MoveToFloor bottom\n");
        phase = 9;
    }

    if (phase == 9 && dt >= 31.0) { report("DOWN_T1"); phase = 10; }
    if (phase == 10 && dt >= 35.0) { report("DOWN_T2"); phase = 11; }
    if (phase == 11 && dt >= 39.0) { report("DOWN_T3"); phase = 12; }
    if (phase == 12 && dt >= 43.0) { report("DOWN_T4"); phase = 13; }

    // 46.0s：下行判定 + 总结
    if (phase == 13 && dt >= 46.0)
    {
        report("AFTER_DOWN");
        local o = elev.GetOrigin();
        local pz = host.GetOrigin().z;
        local okZ = (o.z > CAR_Z - 16.0 && o.z < CAR_Z + 16.0);
        local okX = (fabs(o.x - CAR_X) < 2.0) && (fabs(o.y - CAR_Y) < 2.0);
        local okP = (pz < 620.0);
        local all = okZ && okX && okP;
        Msg("R450 CHECK_DOWN " + ((okZ && okX && okP) ? "PASS" : "FAIL") +
            " okZ=" + okZ + " okXY=" + okX + " okPlayer=" + okP + "\n");
        Msg("R450_ELEV_RESULT " + (all ? "PASS" : "FAIL") + " final_z=" + o.z +
            " final_x=" + o.x + " final_y=" + o.y + " player_z=" + pz + "\n");
        done = true;
    }

    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R450_ELEV_THINK_START\n");
