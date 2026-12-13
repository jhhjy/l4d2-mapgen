# r494 B站路线研究 — 采集线交接状态

## 本轮统计（落盘时点 2026-12-10）
- 池子总行数：795（`bili_map_pool.json`，list 结构；`bili_map_pool.md` 同表）
- 独立地图数：209（按图名去重，忽略大小写；达标 ≥180）
- 图名未判定：266（标题无《》/「」且不含官图名，不计入地图数，留待二次判读）
- 本轮新判定图名：约 58 张（上一轮 151 → 当前 209）
- batch 已发货：30 行（`bili_pool_batch.json`，全部 dispatch_status=pending）；batch 内图名零重复，每个图名只发一次
- 缺视频行：0（无编造 BV）
- 待登录：0（本轮未打开视频；遇登录墙/大会员片将直接标「待登录」跳过，不请求用户、不猜密码、不绕验证）

## 产物清单
- `bili_map_pool.json`：全池，字段 bv/map/camp/title/up/duration/solo/clarity/tier/note/seq。
- `bili_map_pool.md`：同内容表格版。
- `bili_pool_batch.json`：本批发货清单，30 条独立地图优先候选，供 3 个抽帧 worker claim。
- `bili_ledger.jsonl`：**采集线不写**；该台账由 3 条 CPU 抽帧 worker 追加（已见 download_failed / frames_ok 记录）。采集线只在生成 batch 时读取其中 BV 做排除。
- 原始采集：`raw_01.json` … `raw_08.json`；脚本：`build_pool.py`（建池覆盖写）、`make_batch.py`（生成批次）、`report_stats.py`。

## 去重与裁限纪律
- 主键=图名；同图不同章节/难度/UP 不算新图，复用关系写入 note。
- 同一图名池内上限 20 条，超出部分 note 标「复用候选」（当前超 20 的均为官图：教区 32、暴风骤雨 31、死亡中心 31、短暂时刻 29、黑色狂欢节 29、沼泽激战 28、牺牲 26、毫不留情 23、刺骨寒溪 22；其余三方在限内）。
- batch 严禁重复图名；第一批 30 条发完后，第二批补量再从复用条目里挑。

## 待办与阻塞（如实记录）
1. 266 条标题图名未判定，需人工或更细语义规则二次归类；判不出继续留「未判定」，不计入地图。
2. 池内时长/UP 来自搜索摘要，仅抽样过 view API；worker 采样前应以 `https://api.bilibili.com/x/web-interface/view?bvid=<BV>` 复核标题/UP/时长，摘要时长存在误解析风险。
3. 搜索 API（x/web-interface/search/type）被风控 412 不可用；候选均来自 search.bilibili.com 页面 DOM 提取。
4. 未做：下载视频、抽帧、像素指标、登录请求、启游戏、碰地图生成器——均属其他线职责。

## 下一批提示
- 第一批 30 条 claim 完成后，第二批从池内剩余「有图名、未派发」条目挑，仍遵守一图一条；复用候选条目排在独立地图之后。
- 二级深读类型补缺：城市街道/地下/高楼/郊野/海港/室内关。
