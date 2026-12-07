// r457_walk_probe.nut —— wheat c2 电梯「走路登乘 + 底层东侧出梯」实测（v7）
//
// 场地事实（R455/R456/R457 实测）：
//   轿厢中心 (-2585.73, -1906.91)，底面 540、顶面 890；
//   西墙门洞 y -1938.91..-1874.91（顶层登乘侧，nav 在 -x 侧条带）；
//   东墙 R457 新开门洞，同样 y -1938.91..-1874.91（底层出梯侧，门外是开阔地面 540/553.5）；
//   顶层东门由静态护栏封住（x -2513.7..-2505.7、z 890..954）。
//
// 流程：落点（顶层西侧楼面）→ 推进西门 → 叫梯到顶 → 推到东侧 → 下行 → 底层东推 → 判定

Msg("R456_WALK_SCRIPT_LOAD\n");

self.ValidateScriptScope();

local elev = null;
local host = null;
local t0 = 0.0;
local phase = 0;
local done = false;
local okIn = false;
local okRide = false;
local okOut = false;
local placedOk = false;
local nextSample = 33.5;

local CAR_X = -2585.73;
local CAR_Y = -1906.91;
local CAR_Z = 540.0;
local TOP_Z = 890.0;
local START = Vector(-2690.0, -1906.91, 894.7);  // 楼面 889.7 + 5u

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

function hostPos()
{
    if (host == null)
        return "host=null";
    local o = host.GetOrigin();
    return "host_x=" + o.x + " host_y=" + o.y + " host_z=" + o.z;
}

function elevZ()
{
    if (elev == null)
        return -99999.0;
    return elev.GetOrigin().z;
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
        Msg("R456_WALK_READY t0=" + t0 + "\n");
        Msg("R456 INIT elev_z=" + elevZ() + " " + hostPos() + "\n");
    }

    local dt = Time() - t0;

    // 2.0~4.0s：每帧锁定落点，抵消出生/传送逻辑
    if (phase == 0 && dt >= 2.0)
    {
        host.SetOrigin(START);
        host.SetAngles(QAngle(0, 0, 0));
        host.SnapEyeAngles(QAngle(0, 0, 0));
        host.SetVelocity(Vector(0, 0, 0));
        host.SetHealth(100);
        if (dt >= 4.0)
        {
            local o = host.GetOrigin();
            placedOk = (fabs(o.x - START.x) < 24.0 && fabs(o.y - START.y) < 24.0 && o.z > 860.0);
            Msg("R456 PLACED " + (placedOk ? "OK" : "LOST") + " " + hostPos() + "\n");
            phase = 1;
        }
    }

    // 4.5s：把轿厢叫到顶层
    if (phase == 1 && dt >= 4.5)
    {
        EntFire("elevator_0", "MoveToFloor", "top", 0.0, null);
        Msg("R456 PRESS_UP\n");
        phase = 2;
    }

    // 28.5s：确认轿厢到顶
    if (phase == 2 && dt >= 28.5)
    {
        Msg("R456 CABIN_TOP elev_z=" + elevZ() + " " + hostPos() + "\n");
        phase = 3;
    }

    // 29.5s 起：闭环走进轿厢——只要还在 x<-2630 就继续小步推进，进到轿厢中段即停
    //（顶层东侧有静态护栏，推太久会被护栏顶在门线上，下行时会被中间楼板刮出）
    if (phase == 3 && dt >= 29.5)
    {
        local o = host.GetOrigin();
        if (dt >= 31.0 || o.x > -2630.0)
        {
            host.SetVelocity(Vector(0, 0, 0));
            okIn = (o.x > -2641.7 && o.x < -2520.0 && o.z > 870.0);
            Msg("R456 CHECK_IN " + (okIn ? "PASS" : "FAIL") + " " + hostPos() + "\n");
            phase = 4;
        }
        else
        {
            host.SetVelocity(Vector(120, 0, 0));
        }
    }

    // 31.0s：记录下行前站位（不再 SetOrigin，避免与电梯载人逻辑冲突）
    if (phase == 4 && dt >= 31.0)
    {
        Msg("R456 CENTER " + hostPos() + " elev_z=" + elevZ() + "\n");
        phase = 45;
    }

    // 31.5s：下行
    if (phase == 45 && dt >= 31.5)
    {
        EntFire("elevator_0", "MoveToFloor", "bottom", 0.0, null);
        Msg("R456 PRESS_DOWN\n");
        phase = 5;
    }

    // 下行途中每 2s 采样一次，定位「人脱离轿厢」的时刻
    if (phase == 5 && dt >= nextSample)
    {
        Msg("R456 MID dt=" + dt + " " + hostPos() + " elev_z=" + elevZ() +
            " hp=" + host.GetHealth() + "\n");
        nextSample = nextSample + 2.0;
    }

    // 38.0s：下行中段判定乘梯（人仍在轿厢内、脚在轿厢地板上）
    if (phase == 5 && dt >= 38.0 && !okRide)
    {
        local o = host.GetOrigin();
        okRide = (o.x > -2641.7 && o.x < -2520.0 && fabs(o.z - (elevZ() + 16.0)) < 10.0);
        Msg("R456 CHECK_RIDE " + (okRide ? "PASS" : "FAIL") + " " + hostPos() +
            " elev_z=" + elevZ() + "\n");
        phase = 6;
    }

    // 42.0~44.6s：若还没自己滑出，就向东推一把（底层东门 540..640 已开）
    if (phase == 6 && dt >= 42.0)
    {
        host.SetVelocity(Vector(150, 0, 0));
        if (dt >= 44.6)
        {
            host.SetVelocity(Vector(0, 0, 0));
            local o = host.GetOrigin();
            okOut = (o.x > -2505.7 && o.z < 580.0 && o.z > 500.0);
            Msg("R456 CHECK_OUT " + (okOut ? "PASS" : "FAIL") + " " + hostPos() + " hp=" + host.GetHealth() + "\n");
            phase = 7;
        }
    }

    // 46.5s：总结
    if (phase == 7 && dt >= 46.5)
    {
        local all = placedOk && okIn && okRide && okOut;
        Msg("R456_WALK_RESULT " + (all ? "PASS" : "FAIL") +
            " placed=" + placedOk + " in=" + okIn + " ride=" + okRide + " out=" + okOut +
            " " + hostPos() + " elev_z=" + elevZ() + "\n");
        done = true;
    }

    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("R456_WALK_THINK_START\n");
