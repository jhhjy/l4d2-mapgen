// elevator_test4.nut —— 电梯四段行程自动测试
//
// 载入后先让主机站在底层轿厢外拍一张；随后把主机放进轿厢，
// 依次按“底层外呼 → 顶层外呼 → 轿厢内上行 → 轿厢内下行”，
// 每段结束都把轿厢 origin.z 和玩家脚底 z 打进 console.log。
//
// 判定：
//   电梯平台顶面 z 底层 ≈ 16，顶层 ≈ 192；
//   玩家站在轿厢地板上时脚底 z 底层约 32，顶层约 208。
// 每段给 6.5 秒行程，避免把“仍在移动”误判为失败；超差即 FAIL，不掩盖。

Msg("ELEV_TEST4_SCRIPT_LOAD\n");

self.ValidateScriptScope();
elev <- null;
host <- null;
doorL <- null;
doorR <- null;
t0 <- 0.0;
phase <- 0;
done <- false;
top1 <- false;
bottom1 <- false;
top2 <- false;
door_open_mid <- false;
door_open_checked <- false;
door_closed_final <- false;

function findElevator()
{
    local e = Entities.FindByName(null, "elevator_1");
    if (e == null)
        e = Entities.FindByClassname(null, "func_elevator");
    return e;
}

function findDoor(name)
{
    return Entities.FindByName(null, name);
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

function zOf(ent)
{
    if (ent == null)
        return -99999.0;
    local o = ent.GetOrigin();
    return o.z;
}

function xOf(ent)
{
    if (ent == null)
        return -99999.0;
    local o = ent.GetOrigin();
    return o.x;
}

// 记录 y 坐标，专门验证 info_elevator_floor 放到门外楼板后
// MoveToFloor 是否仍只做垂直移动、不把轿厢横向拉走。
function yOf(ent)
{
    if (ent == null)
        return -99999.0;
    local o = ent.GetOrigin();
    return o.y;
}

function report(tag)
{
    local ez = zOf(elev);
    local pz = zOf(host);
    local ex = xOf(elev);
    local ey = yOf(elev);
    local px = xOf(host);
    local py = yOf(host);
    local dlx = xOf(doorL);
    local drx = xOf(doorR);
    Msg("ELEV_TEST4 " + tag + " elev_z=" + ez + " player_z=" + pz +
        " elev_x=" + ex + " elev_y=" + ey + " player_x=" + px + " player_y=" + py +
        " door_l_x=" + dlx + " door_r_x=" + drx + "\n");
}

self.GetScriptScope().Think <- function()
{
    if (done)
        return 0.25;

    if (elev == null)
        elev = findElevator();
    if (host == null)
        host = findHost();
    if (doorL == null)
        doorL = findDoor("elevator_1_door_l");
    if (doorR == null)
        doorR = findDoor("elevator_1_door_r");
    if (elev == null || host == null)
        return 0.25;

    if (t0 == 0.0)
    {
        t0 = Time();
        Msg("ELEV_TEST4_READY t0=" + t0 + "\n");
        report("INIT");
    }

    local t = Time();
    local dt = t - t0;

    // 3.0s 把主机放到轿厢地板中心上方 56 单位；
    // 抬高是为了兼容“玩家 origin 在身体中心”的实现，避免 hull 嵌进平台。
    if (phase == 0 && dt >= 3.0)
    {
        host.SetOrigin(Vector(0, 0, 56));
        host.SetAngles(QAngle(0, 270, 0));
        host.SnapEyeAngles(QAngle(0, 270, 0));
        host.SetVelocity(Vector(0, 0, 0));
        host.SetHealth(100);
        report("BOARD");
        phase = 1;
    }

    // 5.0s 检查玩家是否已经站稳；如果已经掉到负 z，先记录，不掩盖。
    if (phase == 1 && dt >= 5.0)
    {
        report("SETTLE");
        phase = 2;
    }

    // 5.5s 按底层外呼按钮：应上行到顶层，玩家随轿厢上升。
    if (phase == 2 && dt >= 5.5)
    {
        EntFire("btn_bottom_call", "Press", "", 0.0, null);
        Msg("ELEV_TEST4 PRESS btn_bottom_call -> elev_top\n");
        phase = 3;
    }

    // 7.0s 检查两扇门是否已向外滑开；只查一次，避免 Think 每 0.25s 重复刷屏。
    if (!door_open_checked && phase == 3 && dt >= 7.0)
    {
        door_open_checked = true;
        report("DOORS_OPEN");
        local dlx = xOf(doorL);
        local drx = xOf(doorR);
        door_open_mid = (dlx < -40.0 && drx > 40.0);
        Msg("ELEV_TEST4 CHECK_DOORS_OPEN " + (door_open_mid ? "PASS" : "FAIL") + "\n");
    }

    // 12.0s 检查顶层，按顶层外呼按钮：应下行到底层。
    if (phase == 3 && dt >= 12.0)
    {
        report("AFTER_UP");
        local ez1 = zOf(elev);
        local pz1 = zOf(host);
        // MoveToFloor 以 info_elevator_floor 的 origin 为终点：顶层 192，玩家脚底约 208。
        top1 = (ez1 > 184.0 && ez1 < 200.0) && (pz1 > 200.0 && pz1 < 216.0);
        Msg("ELEV_TEST4 CHECK_TOP1 " + (top1 ? "PASS" : "FAIL") + "\n");
        EntFire("btn_top_call", "Press", "", 0.0, null);
        Msg("ELEV_TEST4 PRESS btn_top_call -> elev_bottom\n");
        phase = 4;
    }

    // 18.5s 检查底层，按轿厢内上行按钮：应再上行。
    if (phase == 4 && dt >= 18.5)
    {
        report("AFTER_DOWN");
        local ez2 = zOf(elev);
        local pz2 = zOf(host);
        // 底层终点 16，玩家脚底约 32；判定收窄到真实停靠位。
        bottom1 = (ez2 > 8.0 && ez2 < 24.0) && (pz2 > 24.0 && pz2 < 40.0);
        Msg("ELEV_TEST4 CHECK_BOTTOM1 " + (bottom1 ? "PASS" : "FAIL") + "\n");
        EntFire("btn_cabin_top", "Press", "", 0.0, null);
        Msg("ELEV_TEST4 PRESS btn_cabin_top -> elev_top\n");
        phase = 5;
    }

    // 25.0s 检查顶层，按轿厢内下行按钮：应再下行。
    if (phase == 5 && dt >= 25.0)
    {
        report("AFTER_CABIN_UP");
        local ez3 = zOf(elev);
        local pz3 = zOf(host);
        top2 = (ez3 > 184.0 && ez3 < 200.0) && (pz3 > 200.0 && pz3 < 216.0);
        Msg("ELEV_TEST4 CHECK_TOP2 " + (top2 ? "PASS" : "FAIL") + "\n");
        EntFire("btn_cabin_bottom", "Press", "", 0.0, null);
        Msg("ELEV_TEST4 PRESS btn_cabin_bottom -> elev_bottom\n");
        phase = 6;
    }

    // 33.0s 收尾判定：四段行程 + 开门/最终关门 + 最终回到底层。
    if (phase == 6 && dt >= 33.0)
    {
        local ez = zOf(elev);
        local pz = zOf(host);
        local dlx = xOf(doorL);
        local drx = xOf(doorR);
        door_closed_final = (dlx > -26.0 && dlx < -6.0 && drx > 6.0 && drx < 26.0);
        local ok = top1 && bottom1 && top2 &&
                   (ez > 8.0 && ez < 24.0) && (pz > 24.0 && pz < 40.0) &&
                   door_open_mid && door_closed_final;
        report("FINAL");
        if (ok)
            Msg("ELEV_TEST4_RESULT PASS final_bottom elev_z=" + ez + " player_z=" + pz +
                " door_open_mid=" + door_open_mid + " door_closed_final=" + door_closed_final + "\n");
        else
            Msg("ELEV_TEST4_RESULT FAIL final_bottom elev_z=" + ez + " player_z=" + pz +
                " top1=" + top1 + " bottom1=" + bottom1 + " top2=" + top2 +
                " door_open_mid=" + door_open_mid + " door_closed_final=" + door_closed_final + "\n");
        done = true;
    }

    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("ELEV_TEST4_THINK_START\n");
