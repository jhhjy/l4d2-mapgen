// R259：只读查询 3 面 NAV 是否真的生成、连接。
// 重点查 connector(-3040,-230,376) 是否返回 10650，以及 ground→connector、
// connector→step 两段路径；不移动任何玩家。
Msg("R259Q_LOAD\n");
self.ValidateScriptScope();
done <- false;
last_count <- -1;

function AreaLog(tag, pos)
{
    local a = null;
    try { a = NavMesh.GetNearestNavArea(pos, 500, false, true); } catch (e) { a = null; }
    if (a == null)
    {
        Msg("R259Q_AREA tag=" + tag + " null\n");
        return;
    }
    local c = null;
    try { c = a.GetCenter(); } catch (e) { c = null; }
    if (c != null)
        Msg("R259Q_AREA tag=" + tag + " id=" + a.GetID()
            + " c=" + c.x + "," + c.y + "," + c.z + "\n");
    else
        Msg("R259Q_AREA tag=" + tag + " id=" + a.GetID() + " c=null\n");
}

function PathLog(tag, apos, bpos)
{
    local a = null;
    local b = null;
    try { a = NavMesh.GetNearestNavArea(apos, 500, false, true); } catch (e) { a = null; }
    try { b = NavMesh.GetNearestNavArea(bpos, 500, false, true); } catch (e) { b = null; }
    local tbl = {};
    local ok = false;
    if (a != null && b != null)
    {
        try { ok = NavMesh.GetNavAreasFromBuildPath(a, b, bpos, 8000, 2, false, tbl); }
        catch (e) { ok = false; }
    }
    Msg("R259Q_PATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
        + " ok=" + ok + " count=" + tbl.len() + "\n");
}

self.GetScriptScope().Think <- function()
{
    local count = -1;
    try { count = NavMesh.GetNavAreaCount(); } catch (e) { count = -1; }
    if (count != last_count)
    {
        Msg("R259Q_COUNT n=" + count + "\n");
        last_count = count;
    }
    if (!done && count >= 3000)
    {
        done = true;
        AreaLog("ground", Vector(-2920, -210, 376.031));
        AreaLog("connector", Vector(-3040, -230, 376.031));
        AreaLog("step", Vector(-3095, -230, 388.031));
        AreaLog("deck", Vector(-3095, -260, 400.031));
        PathLog("ground_to_connector", Vector(-2920, -210, 376.031), Vector(-3040, -230, 376.031));
        PathLog("connector_to_step", Vector(-3040, -230, 376.031), Vector(-3095, -230, 388.031));
        PathLog("ground_to_step", Vector(-2920, -210, 376.031), Vector(-3095, -230, 388.031));
        PathLog("step_to_deck", Vector(-3095, -230, 388.031), Vector(-3095, -260, 400.031));
        Msg("R259Q_DONE\n");
    }
    return 0.5;
};

AddThinkToEnt(self, "Think");
Msg("R259Q_THINK_START\n");
