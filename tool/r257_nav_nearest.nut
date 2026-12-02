// R257：用 GetNearestNavArea 查询检修台/踏步/屋顶的最近 NAV 面，并查路径。
// 只读，不生成 NAV、不移动任何玩家。
Msg("R257_NEAREST_LOAD\n");
self.ValidateScriptScope();
done <- false;
last_nav_count <- -1;

function AreaNear(tag, pos)
{
    local a = null;
    try { a = NavMesh.GetNearestNavArea(pos, 300, false, true); } catch (e) { a = null; }
    if (a == null)
    {
        Msg("R257_NEAR_AREA tag=" + tag + " null\n");
        return null;
    }
    local c = null;
    try { c = a.GetCenter(); } catch (e) { c = null; }
    if (c != null)
        Msg("R257_NEAR_AREA tag=" + tag + " id=" + a.GetID()
            + " c=" + c.x + "," + c.y + "," + c.z + "\n");
    else
        Msg("R257_NEAR_AREA tag=" + tag + " id=" + a.GetID() + " c=null\n");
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
    Msg("R257_NEAR_PATH tag=" + tag + " a=" + (a != null) + " b=" + (b != null)
        + " ok=" + ok + " count=" + tbl.len() + "\n");
}

self.GetScriptScope().Think <- function()
{
    local nav_count = -1;
    try { nav_count = NavMesh.GetNavAreaCount(); } catch (e) { nav_count = -1; }
    if (nav_count != last_nav_count)
    {
        Msg("R257_NEAR_COUNT n=" + nav_count + "\n");
        last_nav_count = nav_count;
    }
    // 新探针图要先 nav_generate；等面数接近整图规模再查询，避免空/半成品 NAV 误判。
    if (!done && nav_count >= 2500)
    {
        done = true;
        local ground = AreaNear("ground", Vector(-3095, -150, 376));
        local step = AreaNear("step", Vector(-3095, -230, 388));
        local north = AreaNear("deck_north", Vector(-3095, -245, 400));
        local center = AreaNear("deck_center", Vector(-3095, -290, 400));
        local south = AreaNear("deck_south", Vector(-3095, -325, 400));
        AreaNear("deck_east", Vector(-3065, -290, 400));
        AreaNear("deck_west", Vector(-3130, -290, 400));
        PathNear("ground_to_step", Vector(-3095, -150, 376), Vector(-3095, -230, 388));
        PathNear("ground_to_deck", Vector(-3095, -150, 376), Vector(-3095, -290, 400));
        PathNear("step_to_deck", Vector(-3095, -230, 388), Vector(-3095, -290, 400));
        PathNear("deck_control", Vector(-3095, -290, 400), Vector(-3095, -325, 400));
        Msg("R257_NEAR_DONE\n");
    }
    return 0.5;
};

AddThinkToEnt(self, "Think");
Msg("R257_NEAR_THINK_START\n");
