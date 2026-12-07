// R431 临时探针（M3-01）：maze_alone 新台地「低区→台面」3-BOT 走图回归。
// 只注入到 _r431_bot_probe.bsp；正式 maze_alone 的 VMF/BSP/NAV 一字节不动。
// 设计取舍：
//   1) 3 个 BOT 出生在中央大厅南侧地面（y1290，梯脚 1312 之前 22 单位），
//      目标点钉在台面中心 (2176,1920,100)，命令用 CommandABot，不靠跟随真人；
//   2) 每秒打印每个玩家坐标与所在 NAV 面 id，判定用真实 z/bbox，不看动画；
//   3) 禁用换关与尸群，避免 90 秒窗口被换图或感染者干扰。

Msg("R431_SCRIPT_LOAD\n");

try { EntFire("maze_center_panic", "Disable"); } catch (e) { }
try { EntFire("maze_boss_trigger", "Disable"); } catch (e) { }
try { EntFire("maze_tank_spawn", "Kill"); } catch (e) { }
try { EntFire("maze_witch_spawn", "Kill"); } catch (e) { }

local chg = null;
local chg_count = 0;
while ((chg = Entities.FindByClassname(chg, "trigger_changelevel")) != null)
{
    try { EntFireByHandle(chg, "Disable", "", 0, null, null); chg_count++; }
    catch (e) { }
}
Msg("R431_DISABLE_CHANGELEVEL n=" + chg_count + "\n");

self.ValidateScriptScope();

host <- null;
tick <- 0.0;
next_log <- 0.0;
next_pin <- 0.0;
next_clean <- 0.0;
nav_logged <- false;
full_team_at <- -1.0;
commands_issued <- false;
bots <- [];

// 台面中心（新几何：x1792..2560 / y1536..2304 / 顶面 z96）
deck_target <- Vector(2176.0, 1920.0, 100.0);
host_deck <- Vector(2176.0, 2000.0, 100.0);
host_angle <- QAngle(15, 180, 0);

// 三个 BOT 出生点：中央大厅南侧地面，梯脚（y1312）前 22 单位
bot_spawns <- [
    Vector(2100.0, 1290.0, 1.0),
    Vector(2176.0, 1290.0, 1.0),
    Vector(2250.0, 1290.0, 1.0),
];

function AreaId(pos)
{
    local a = null;
    try { a = NavMesh.GetNavArea(pos, 0); } catch (e) { a = null; }
    if (a == null)
    {
        try { a = NavMesh.GetNearestNavArea(pos, 300, false, true); } catch (e) { a = null; }
    }
    if (a == null)
        return -1;
    try { return a.GetID(); } catch (e) { return -1; }
}

function IsBot(q)
{
    local v = true;
    try { v = IsPlayerABot(q); } catch (e) { v = true; }
    return v;
}

function Think()
{
    tick += 0.25;

    local all = [];
    local p = null;
    while ((p = Entities.FindByClassname(p, "player")) != null)
    {
        all.append(p);
    }

    if (host == null)
    {
        foreach (q in all)
        {
            if (!IsBot(q))
            {
                host = q;
                break;
            }
        }
    }

    if (host != null)
    {
        foreach (q in all)
        {
            if (q == host)
                continue;
            local known = false;
            foreach (rec in bots)
            {
                if (rec.ent == q)
                    known = true;
            }
            if (!known)
            {
                local idx = bots.len();
                local spawn = bot_spawns[idx % bot_spawns.len()];
                q.SetOrigin(spawn);
                q.SetVelocity(Vector(0, 0, 0));
                q.SetHealth(100);
                bots.append({ ent = q, idx = idx, spawn = spawn });
                Msg("R431_BOT_NEW idx=" + idx + " aid=" + AreaId(spawn)
                    + " spawn=" + spawn.x + "," + spawn.y + "," + spawn.z
                    + " bot=" + IsBot(q) + "\n");
                if (bots.len() >= 3 && full_team_at < 0)
                {
                    full_team_at = tick;
                    Msg("R431_FULL_TEAM t=" + tick + " bots=" + bots.len() + "\n");
                }
            }
        }
        // 每 4 秒把主机钉回台面，避免被刷怪推走
        if (tick >= next_pin)
        {
            host.SetOrigin(host_deck);
            host.SetVelocity(Vector(0, 0, 0));
            host.SetHealth(100);
            next_pin = tick + 4.0;
        }
    }

    if (!nav_logged)
    {
        local n = -1;
        try { n = NavMesh.GetNavAreaCount(); } catch (e) { n = -1; }
        if (n > 20)
        {
            nav_logged = true;
            Msg("R431_NAVCOUNT n=" + n + "\n");
            Msg("R431_AREA deck=" + AreaId(deck_target) + " foot=" + AreaId(bot_spawns[1]) + "\n");
        }
    }

    if (!commands_issued && full_team_at >= 0 && tick >= full_team_at + 8.0)
    {
        commands_issued = true;
        foreach (rec in bots)
        {
            local ok = false;
            try { ok = CommandABot({ cmd = 1, pos = deck_target, bot = rec.ent }); }
            catch (e) { ok = false; }
            Msg("R431_BOT_CMD idx=" + rec.idx + " ok=" + ok + "\n");
        }
    }

    if (tick >= next_clean)
    {
        next_clean = tick + 2.0;
        try { ClearInfected(); } catch (e) { }
    }

    if (tick >= next_log)
    {
        local i = 0;
        foreach (q in all)
        {
            local o = q.GetOrigin();
            local tag = (q == host) ? "HOST" : "BOT";
            local idx = -1;
            foreach (rec in bots)
            {
                if (rec.ent == q)
                    idx = rec.idx;
            }
            Msg("R431_POS t=" + tick + " i=" + (tag == "HOST" ? -1 : idx) + " " + tag
                + " aid=" + AreaId(o) + " x=" + o.x + " y=" + o.y + " z=" + o.z + "\n");
            i++;
        }
        next_log = tick + 1.0;
    }

    return 0.25;
}

AddThinkToEnt(self, "Think");
Msg("R431_THINK_START\n");
