// R258：等待 nav_merge_mesh 导入 5 个手工 NAV 面后，查询台面/踏步/地面。
// 只读，不生成 NAV；导入由外部 Python 脚本按 F11 触发。
Msg("R258_MANUAL_LOAD\n");
self.ValidateScriptScope();
done <- false;
last_count <- -1;

function AreaNear(tag, pos)
{
    local a = null;
    try { a = NavMesh.GetNearestNavArea(pos, 300, false, true); } catch (e) { a = null; }
    if (a == null)
    {
        Msg("R258_AREA tag=" + tag + " null\n");
        return null;
    }
    local c = null;
    try { c = a.GetCenter(); } catch (e) { c = null; }
    if (c != null)
        Msg("R258_AREA tag=" + tag + " id=" + a.GetID() + " c=" + c.x + "," + c.y + "," + c.z + "\n");
    else
        Msg("R258_AREA tag=" + tag + " id=" + a.GetID() + " c=null\n");
    return a;
}

function PathNear(tag, apos, bpos)
{
    local a = null;
    local b = null;
    try { a = NavMesh.GetNearestNavArea(apos, 300, false, true); } catch (e) { a = null; }
    try { b = NavMesh.GetNearestNavArea(bpos, 300, false, true); } catch (e) { b = null; }
    local tbl = {};
    local ok = false;
    if (a != null && b != null)
    {
        try { ok = NavMesh.GetNavAreasFromBuildPath(a, b, bpos, 8000, 2, false, tbl); }
        catch (e) { ok = false; }
    }
    Msg("R258_PATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
        + " ok=" + ok + " count=" + tbl.len() + "\n");
}

self.GetScriptScope().Think <- function()
{
    local nav_count = -1;
    try { nav_count = NavMesh.GetNavAreaCount(); } catch (e) { nav_count = -1; }
    if (nav_count != last_count)
    {
        Msg("R258_COUNT n=" + nav_count + "\n");
        last_count = nav_count;
    }
    // 原候选 3378 面；导入 5 个新面后应 >=3382。等导入完成后查询。
    if (!done && nav_count >= 3382)
    {
        done = true;
        AreaNear("ground283", Vector(-2912, -212, 376.031));
        AreaNear("ground", Vector(-3095, -150, 376.031));
        AreaNear("connector", Vector(-3040, -196, 376.031));
        AreaNear("step1", Vector(-3095, -196, 384.031));
        AreaNear("step2", Vector(-3095, -212, 392.031));
        AreaNear("step3", Vector(-3095, -228, 400.031));
        AreaNear("deck_north", Vector(-3095, -245, 400.031));
        AreaNear("deck_center", Vector(-3095, -290, 400.031));
        AreaNear("deck_south", Vector(-3095, -325, 400.031));
        PathNear("ground_to_connector", Vector(-3095, -150, 376.031), Vector(-3040, -196, 376.031));
        PathNear("ground_to_deck", Vector(-2912, -212, 376.031), Vector(-3095, -290, 400.031));
        PathNear("connector_to_step1", Vector(-3040, -196, 376.031), Vector(-3095, -196, 384.031));
        PathNear("step1_to_deck", Vector(-3095, -196, 384.031), Vector(-3095, -290, 400.031));
        Msg("R258_DONE\n");
    }
    return 0.5;
};

AddThinkToEnt(self, "Think");
Msg("R258_THINK_START\n");
