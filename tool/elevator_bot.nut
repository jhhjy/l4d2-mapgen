// elevator_bot.nut —— BOT 乘梯探针
// 流程：把宿主放到轿厢底层 -> sb_add 生成 BOT -> 电梯上行 -> 检查 BOT 是否随轿厢到顶层
//       -> 电梯下行 -> 检查 BOT 是否回到底层。
Msg("ELEV_BOT_SCRIPT_LOAD\n");

self.ValidateScriptScope();

host <- null;
bot <- null;
tick <- 0.0;
state <- 0;
next_time <- 0.0;
phase <- 0;
retries <- 0;

function LogPos(tag)
{
    local hz = -9999.0;
    local bz = -9999.0;
    if (host != null)
    {
        local o = host.GetOrigin();
        hz = o.z;
    }
    if (bot != null)
    {
        local o2 = bot.GetOrigin();
        bz = o2.z;
    }
    Msg("ELEV_BOT_POS tag=" + tag + " host_z=" + hz + " bot_z=" + bz + "\n");
}

self.GetScriptScope().Think <- function()
{
    tick = tick + 0.25;

    if (host == null)
    {
        try { host = GetListenServerHost(); } catch (e) { host = null; }
        if (host == null)
            return 0.25;
        Msg("ELEV_BOT_HOST name=" + host.GetPlayerName() + "\n");
        EntFire("elevator_nav_cmd", "Command", "sv_cheats 1");
    }

    if (state == 0)
    {
        // 先显式把电梯叫回底层：top=192 后电梯初始位置不保证在底层，
        // 直接传送宿主会落进井道（实测 z=-484）。
        EntFire("elevator_1", "MoveToFloor", "elevator_1_bottom");
        Msg("ELEV_BOT_ELEV_TO_BOTTOM_FIRST\n");
        state = 10;
        next_time = tick + 5.0;
    }
    else if (state == 10 && tick >= next_time)
    {
        // 先在底层出生房间落位，而不是直接进轿厢：
        // sb_add 在轿厢内找不到有效生成点时会把 BOT 丢到 -484 的井道底部。
        host.SetOrigin(Vector(0, -180, 32));
        host.SetVelocity(Vector(0, 0, 0));
        host.SetHealth(100);
        Msg("ELEV_BOT_HOST_TO_SPAWN\n");
        state = 1;
        next_time = tick + 2.0;
    }
    else if (state == 1 && tick >= next_time)
    {
        SendToConsole("sb_add");
        SendToConsole("echo ELEV_BOT_SBADD_SENT");
        Msg("ELEV_BOT_SB_ADD\n");
        state = 2;
        next_time = tick + 1.5;
    }
    else if (state == 2 && tick >= next_time)
    {
        local e = null;
        local count = 0;
        while ((e = Entities.FindByClassname(e, "player")) != null)
        {
            local is_bot = false;
            try { is_bot = IsPlayerABot(e); } catch (err) { is_bot = false; }
            // 老版本 VScript 没有 IsPlayerABot 时再退回 IsBot，两种 API 都兼容。
            if (!is_bot)
            {
                try { is_bot = e.IsBot(); } catch (err2) { is_bot = false; }
            }
            if (is_bot)
            {
                count++;
                if (bot == null)
                    bot = e;
            }
        }
        Msg("ELEV_BOT_COUNT=" + count + "\n");
        if (bot == null)
        {
            if (retries < 3)
            {
                retries++;
                SendToConsole("sb_add");
                Msg("ELEV_BOT_RETRY=" + retries + "\n");
                next_time = tick + 3.0;
                return 0.25;
            }
            Msg("ELEV_BOT_RESULT FAIL no_bot\n");
            state = 7;
            return 0.25;
        }
        Msg("ELEV_BOT_FOUND name=" + bot.GetPlayerName() + "\n");
        LogPos("spawn");
        state = 20;
        next_time = tick + 1.2;
    }
    else if (state == 20 && tick >= next_time)
    {
        // BOT 已在底层出生房间站稳，再和宿主一起送入轿厢。
        host.SetOrigin(Vector(0, 0, 48));
        host.SetVelocity(Vector(0, 0, 0));
        host.SetHealth(100);
        bot.SetOrigin(Vector(0, 0, 48));
        bot.SetVelocity(Vector(0, 0, 0));
        bot.SetHealth(100);
        LogPos("cab");
        state = 3;
        EntFire("elevator_1", "MoveToFloor", "elevator_1_top");
        Msg("ELEV_BOT_ELEV_UP\n");
        next_time = tick + 6.0;
    }
    else if (state == 3 && tick >= next_time)
    {
        LogPos("top");
        local hz = host.GetOrigin().z;
        local bz = bot.GetOrigin().z;
        if (hz > 160.0 && bz > 160.0)
            phase = 1;
        else
            Msg("ELEV_BOT_WARN top_not_carried host=" + hz + " bot=" + bz + "\n");
        state = 4;
        EntFire("elevator_1", "MoveToFloor", "elevator_1_bottom");
        Msg("ELEV_BOT_ELEV_DOWN\n");
        next_time = tick + 6.0;
    }
    else if (state == 4 && tick >= next_time)
    {
        LogPos("bottom");
        local hz2 = host.GetOrigin().z;
        local bz2 = bot.GetOrigin().z;
        local pass = false;
        if (phase == 1 && hz2 < 64.0 && bz2 < 64.0 && bz2 > 0.0)
            pass = true;
        Msg("ELEV_BOT_RESULT " + (pass ? "PASS" : "FAIL") + " final_host_z=" + hz2 + " final_bot_z=" + bz2 + "\n");
        state = 7;
    }

    return 0.25;
};

AddThinkToEnt(self, "Think");
Msg("ELEV_BOT_THINK_START\n");
