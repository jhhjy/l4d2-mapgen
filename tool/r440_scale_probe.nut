// r440_scale_probe.nut —— 探针图运行时缩放读取
//
// 目的：把 3 个 prop_dynamic 的运行时 m_flModelScale 打进 console.log。
//   - 若某模型读到 3.0，说明 modelscale / uniformscale 键被引擎解析；
//   - 若三个都读到 1.0，说明键无效（与源码结论一致）。
// prop_static 在编译期已被烘进 BSP，运行时没有实体，只能靠截图目视对照。
//
// 注意：L4D2 的 VScript 是否提供 NetProps 未经本项目验证，因此整段用
// try/catch 包住；读不到就打印 -2 表示 API 不可用，不影响出图判定。

Msg("R440_PROBE_LOAD\n");

cnt <- 0;
done <- false;

function R440Dump()
{
    local names = ["p_dyn_none", "p_dyn_model3", "p_dyn_uniform3"];
    foreach (n in names)
    {
        local e = Entities.FindByName(null, n);
        if (e == null)
        {
            Msg("R440|" + n + "|MISSING\n");
            continue;
        }
        local s = -1.0;
        try { s = NetProps.GetPropFloat(e, "m_flModelScale"); }
        catch (err) { s = -2.0; }
        local ox = 0.0;
        Msg("R440|" + n + "|scale=" + s + "\n");
    }
}

self.GetScriptScope().Think <- function()
{
    cnt += 1;
    // 10 秒后再读：等实体完成 Spawn 与首帧
    if (!done && cnt >= 40)
    {
        done = true;
        R440Dump();
    }
}

AddThinkToEnt(self, "Think");
