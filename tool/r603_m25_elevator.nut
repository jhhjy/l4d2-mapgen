// r603_m25_elevator.nut —— 地铁枢纽三层电梯 M25 实机乘梯探针（script_execute 版 v3）
// 背景与修正记录：
//   v1 直接用 self 挂 Think → script_execute 作用域没有 self，报 index 'self' does not exist；
//   v2 用 EntFire RunScriptCode 片段 → 引擎 InputRunScript 报 constant too long，片段全部未执行；
//   v3（本版）把 Think 闭包挂到 listen server 主机玩家的 script scope，通过 AddThinkToEnt(host) 驱动，
//      不再依赖 self，也不依赖 RunScriptCode。
// 目标：sgmb_metro_c1 的 metro_hub_elevator（B3=-724 / B2=-544 / B1=-364，speed=44u/s）。
// 流程：主机先站 B3 候梯厅拍外景 → 轿厢内 B3 门/面板 → 升 B2 门/面板 → 升 B1 门/面板 → 下到 B2 再回 B3。
// 所有关键位置写入 console.log（M25_POS / M25_DOORS / M25_SHOT / M25_DONE），供 Python 侧实拍与判定。

Msg("M25_LOAD\n");

local host = null;
try { host = GetListenServerHost(); } catch (e0) { host = null; }
if (host == null)
{
    local p = null;
    while ((p = Entities.FindByClassname(p, "player")) != null)
    {
        local isBot = true;
        try { isBot = IsPlayerABot(p); } catch (e1) { isBot = true; }
        if (!isBot) { host = p; break; }
    }
}
local elev = Entities.FindByName(null, "metro_hub_elevator");
if (host == null || elev == null)
{
    Msg("M25_FATAL host=" + (host != null) + " elev=" + (elev != null) + "\n");
    return;
}

host.ValidateScriptScope();
local scope = host.GetScriptScope();

local EX = 1083.45;       // 电梯井中心 X（与生成器 hx+K(640) 一致）
local EY = 2114.19;       // 电梯井中心 Y
local Z3 = -724.0;        // B3 站台地面
local Z2 = -544.0;        // B2 地面
local Z1 = -364.0;        // B1 地面

local t0 = Time();
local phase = 0;

function M25ReportPos(tag)
{
    local o = elev.GetOrigin();
    local h = host.GetOrigin();
    Msg("M25_POS tag=" + tag + " elev_z=" + o.z + " host_x=" + h.x + " host_y=" + h.y + " host_z=" + h.z + "\n");
}

function M25ReportDoors(tag)
{
    local hd = Entities.FindByName(null, "metro_hub_elevator_halldoor_" + tag);
    local cd = Entities.FindByName(null, "metro_hub_elevator_cabdoor");
    local hx = -9999.0; local hy = -9999.0; local cx = -9999.0; local cy = -9999.0;
    if (hd != null) { hx = hd.GetOrigin().x; hy = hd.GetOrigin().y; }
    if (cd != null) { cx = cd.GetOrigin().x; cy = cd.GetOrigin().y; }
    Msg("M25_DOORS tag=" + tag + " hall_x=" + hx + " hall_y=" + hy + " cab_x=" + cx + " cab_y=" + cy + "\n");
}

// 设置主机视线角度：SetAngles 只改实体角，本地主机实际镜头必须同步 SnapEyeAngles / m_angEyeAngles
function M25Face(yaw)
{
    local a = QAngle(0, yaw, 0);
    host.SetAngles(a);
    try { host.SnapEyeAngles(a); } catch (eSnap) {}
    try {
        NetProps.SetPropFloat(host, "m_angEyeAngles[0]", 0.0);
        NetProps.SetPropFloat(host, "m_angEyeAngles[1]", yaw);
    } catch (eNet) {}
}

scope.M25Think <- function()
{
    local dt = Time() - t0;

    // 1.0s：主机站到 B3 候梯厅（电梯门西侧），面向东看电梯口
    if (phase == 0 && dt >= 1.0)
    {
        host.SetOrigin(Vector(EX - 190.0, EY, Z3 + 56.0));
        host.SetVelocity(Vector(0, 0, 0));
        host.SetHealth(100);
        M25Face(0);
        Msg("M25_STATE hall_b3\n");
        phase = 1;
    }
    // 2.0s：先让电梯离开再回 B3，触发 OnReachedBottom 真实到站开门
    if (phase == 1 && dt >= 2.0)
    {
        EntFire("metro_hub_elevator", "MoveToFloor", "b2");
        Msg("M25_MOVE cycle_up_b2\n");
        phase = 2;
    }
    if (phase == 2 && dt >= 8.5)
    {
        EntFire("metro_hub_elevator", "MoveToFloor", "b3");
        Msg("M25_MOVE cycle_down_b3\n");
        phase = 3;
    }
    // 15.5s：回到 B3 后拍外景（门应已自动打开）
    if (phase == 3 && dt >= 15.5)
    {
        M25ReportPos("ext_b3");
        M25ReportDoors("b3");
        Msg("M25_SHOT ext_b3\n");
        phase = 4;
    }
    // 18.0s：把主机放进轿厢内，面向西侧车门
    if (phase == 4 && dt >= 18.0)
    {
        host.SetOrigin(Vector(EX, EY, Z3 + 56.0));
        host.SetVelocity(Vector(0, 0, 0));
        host.SetHealth(100);
        M25Face(180);
        Msg("M25_STATE board_b3\n");
        phase = 5;
    }
    if (phase == 5 && dt >= 19.5)
    {
        M25ReportPos("b3_door");
        M25ReportDoors("b3");
        Msg("M25_SHOT b3_door\n");
        phase = 6;
    }
    if (phase == 6 && dt >= 22.0)
    {
        M25Face(0);
        Msg("M25_SHOT b3_panel\n");
        phase = 7;
    }
    // 24.0s：上行到 B2（中间层由 info_elevator_floor.OnReachedFloor 开门）
    if (phase == 7 && dt >= 24.0)
    {
        EntFire("metro_hub_elevator", "MoveToFloor", "b2");
        Msg("M25_MOVE up_b2\n");
        phase = 8;
    }
    if (phase == 8 && dt >= 30.5)
    {
        M25Face(180);
        M25ReportPos("b2_door");
        M25ReportDoors("b2");
        Msg("M25_SHOT b2_door\n");
        phase = 9;
    }
    if (phase == 9 && dt >= 33.5)
    {
        M25Face(0);
        Msg("M25_SHOT b2_panel\n");
        phase = 10;
    }
    // 35.5s：上行到 B1（顶层由 OnReachedTop 开门）
    if (phase == 10 && dt >= 35.5)
    {
        EntFire("metro_hub_elevator", "MoveToFloor", "b1");
        Msg("M25_MOVE up_b1\n");
        phase = 11;
    }
    if (phase == 11 && dt >= 42.0)
    {
        M25Face(180);
        M25ReportPos("b1_door");
        M25ReportDoors("b1");
        Msg("M25_SHOT b1_door\n");
        phase = 12;
    }
    if (phase == 12 && dt >= 45.0)
    {
        M25Face(0);
        Msg("M25_SHOT b1_panel\n");
        phase = 13;
    }
    // 47.0s：下行回 B2 验证中间层可停，再回 B3 收尾
    if (phase == 13 && dt >= 47.0)
    {
        EntFire("metro_hub_elevator", "MoveToFloor", "b2");
        Msg("M25_MOVE down_b2\n");
        phase = 14;
    }
    if (phase == 14 && dt >= 53.5)
    {
        M25ReportPos("down_b2");
        phase = 15;
    }
    if (phase == 15 && dt >= 54.5)
    {
        EntFire("metro_hub_elevator", "MoveToFloor", "b3");
        Msg("M25_MOVE down_b3\n");
        phase = 16;
    }
    if (phase == 16 && dt >= 61.5)
    {
        M25ReportPos("b3_end");
        M25ReportDoors("b3");
        phase = 17;
    }
    if (phase == 17 && dt >= 62.0)
    {
        Msg("M25_DONE\n");
        phase = 99;
    }
    return 0.25;
};

AddThinkToEnt(host, "M25Think");
Msg("M25_THINK_START\n");