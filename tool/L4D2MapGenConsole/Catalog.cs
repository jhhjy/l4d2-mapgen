using System.Collections.Generic;

namespace L4D2MapGenConsole
{
    /// <summary>
    /// Catalog.cs —— 静态目录与取值域定义
    /// ------------------------------------------------------------------------
    /// 这里的每一项都直接来自仓库现有脚本，不从界面空想：
    ///   · 六类地图与三关清单（R517 起第 6 类 bridge，6×3=18 图），核对自
    ///     tool\build_type_campaign.ps1 的 ValidateSet 与各生成器命令行；
    ///   · 天气取值域核对自 tool\lib\weather.mjs 的 WEATHER_TABLE；
    ///   · 时段取值域核对自 tool\lib\weather.mjs 的 TIME_TABLE；
    ///   · 脚本文件名核对自 tool\build_all_15maps.ps1 / tool\build_type_campaign.ps1。
    /// 本类只读，不参与任何生成逻辑。
    /// </summary>
    internal static class Catalog
    {
        // --------------------------------------------------------------------
        // 构建脚本相对仓库根的路径（与 tool\ 下现役文件名逐字一致，禁止改名）
        // --------------------------------------------------------------------

        /// <summary>批量入口脚本（build_all_15maps.ps1；默认只跑五类，bridge 需 -Types 显式点名）</summary>
        public const string BatchScript = @"tool\build_all_15maps.ps1";

        /// <summary>单类三关构建脚本（build_type_campaign.ps1）</summary>
        public const string SingleScript = @"tool\build_type_campaign.ps1";

        // --------------------------------------------------------------------
        // 六类基线地图（前五类 = build_all_15maps.ps1 参数块默认 Types = island,wheat,maze,highrise,metro；
        // 第 6 类 bridge 为 R517 追加：批量脚本默认列表里没有，必须由界面勾选后经 -Types 显式传入）
        // 注意：脚本 ValidateSet 还含 cruise/skyisle（邮轮/天空岛），本控制台只列这六类，
        //       不主动展示未在本次范围内的两类。
        // --------------------------------------------------------------------

        /// <summary>一类地图的静态描述（脚本 Type 名 / 中文显示名 / 三关图名）</summary>
        public sealed class MapType
        {
            // C# 5 不支持只读自动属性 { get; }（C# 6 语法），这里手写后台字段。
            private readonly string _key;
            private readonly string _label;
            private readonly string[] _levels;

            /// <summary>传给脚本的 -Type / -Types 英文名（与脚本逐字一致）</summary>
            public string Key { get { return _key; } }

            /// <summary>界面上的中文显示名</summary>
            public string Label { get { return _label; } }

            /// <summary>三关图名（批量稳定名 all15_&lt;type&gt;_cN，核对自 build_manifest.json）</summary>
            public string[] Levels { get { return _levels; } }

            public MapType(string key, string label, string[] levels)
            {
                _key = key;
                _label = label;
                _levels = levels;
            }
        }

        /// <summary>六类 × 三关 = 18 图的静态目录（顺序对齐 build_all_15maps.ps1 默认 Types，桥类追加在末尾）</summary>
        public static readonly IReadOnlyList<MapType> Types = new List<MapType>
        {
            new MapType("island",   "海岛（island）",  new[] { "all15_island_c1",   "all15_island_c2",   "all15_island_c3"   }),
            new MapType("wheat",    "麦田（wheat）",    new[] { "all15_wheat_c1",    "all15_wheat_c2",    "all15_wheat_c3"    }),
            new MapType("maze",     "迷宫（maze）",     new[] { "all15_maze_c1",     "all15_maze_c2",     "all15_maze_c3"     }),
            new MapType("highrise", "高楼（highrise）", new[] { "all15_highrise_c1", "all15_highrise_c2", "all15_highrise_c3" }),
            new MapType("metro",   "地铁（metro）",    new[] { "all15_metro_c1",    "all15_metro_c2",    "all15_metro_c3"    }),
            // 【R517 第 6 类】桥类：引桥+桥头堡 / 主跨+桥塔+检修通道+侧风 / 断桥缺口+残骸+撤离
            // 生成器 tool\make_bridge_alone.py，单类脚本 -Type bridge（ValidateSet 已加）
            new MapType("bridge",  "大桥（bridge）",   new[] { "all15_bridge_c1",   "all15_bridge_c2",   "all15_bridge_c3"   }),
        };

        // --------------------------------------------------------------------
        // 天气取值域（核对 tool\lib\weather.mjs：clear / overcast / rain / storm / snow，
        // 外加 auto 抽签；build_type_campaign.ps1 的 -Weather 透传给 coord2map 的 --weather）
        // --------------------------------------------------------------------

        /// <summary>天气下拉项：中文显示 → 传给脚本的英文 id</summary>
        // 注意：这里不能写目标类型 new(...)（C# 9 语法，C# 5 老编译器不认），
        // 必须显式写出 KeyValuePair<string, string> 类型。
        public static readonly IReadOnlyList<KeyValuePair<string, string>> WeatherOptions =
            new List<KeyValuePair<string, string>>
            {
                new KeyValuePair<string, string>("自动抽签（auto）", "auto"),
                new KeyValuePair<string, string>("晴天（clear）",     "clear"),
                new KeyValuePair<string, string>("阴天（overcast）",  "overcast"),
                new KeyValuePair<string, string>("小雨（rain）",      "rain"),
                new KeyValuePair<string, string>("雷暴大雨（storm）", "storm"),
                new KeyValuePair<string, string>("雪天（snow）",      "snow"),
            };

        // --------------------------------------------------------------------
        // 时段取值域（核对 tool\lib\weather.mjs：day / dusk / night / predawn，外加 auto）
        // --------------------------------------------------------------------

        /// <summary>时段下拉项：中文显示 → 传给脚本的英文 id</summary>
        public static readonly IReadOnlyList<KeyValuePair<string, string>> TimeOptions =
            new List<KeyValuePair<string, string>>
            {
                new KeyValuePair<string, string>("自动抽签（auto）", "auto"),
                new KeyValuePair<string, string>("白天（day）",      "day"),
                new KeyValuePair<string, string>("黄昏（dusk）",     "dusk"),
                new KeyValuePair<string, string>("夜晚（night）",    "night"),
                new KeyValuePair<string, string>("清晨（predawn）",  "predawn"),
            };

        // --------------------------------------------------------------------
        // 单类脚本 -Center 的默认值（build_type_campaign.ps1 参数块原值）
        // --------------------------------------------------------------------

        /// <summary>默认中心坐标（脚本参数块原值：22.8170,108.3665）</summary>
        public const string DefaultCenter = "22.8170,108.3665";

        /// <summary>批量脚本 -OutRoot 默认值（脚本参数块原值：D:\L4D2_Work\ALL15_gen）</summary>
        public const string DefaultOutRoot = @"D:\L4D2_Work\ALL15_gen";
    }
}
