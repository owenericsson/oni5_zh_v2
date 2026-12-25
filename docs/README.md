# ONI 5 技术文档索引

先读[工程约定](../CLAUDE.md)与[任务台账](../TASKS.md)，再按任务查下表。这里负责导航，不维护第二份进度或地址表。

## 现有入口

| 要回答的问题 | 从哪里开始 |
|---|---|
| 如何验证原位中文短句保留换行和下一事件？ | [等长编译与静态后继](guides/inline-dialogue.md) |
| 姓名、宏和超长译文如何保留等待并返回原分支？ | [展开检查、重定位与拒绝验证](guides/dialogue-program.md) · [原批 GB 语义实测](guides/dialogue-program.md#原批-gb-语义复验07) |
| 滚动、姓名、选择和商店何时仍占用图案？ | [逐帧生命周期](reverse/tile-lifetime.md) · [有界等待与读回](reverse/tile-lifetime.md#有界等待的起点) · [原版对齐、释放、输入与 OBJ 污染检查](reverse/tile-lifetime.md#释放入口骨架05d-3a) · [05D 证据复核](../reports/coverage/v0.5.0/05d-handoff.md) · [ADR-002](decisions/ADR-002-tile-lifetime.md) · [双机摘要](../data/tile-lifetime.json) |
| 如何预排字形、拒绝不安全替换、复验选择两支？ | [资源计划](guides/tile-plan.md) · [客栈分支](guides/choice-route.md) · [样机设计](decisions/ADR-003-prototype.md) |
| 如何单独定位客栈光标、调色板和退出差异？ | [四路失败对照](decisions/ADR-003-prototype.md#四路失败对照) · [客栈整合回归](decisions/ADR-003-prototype.md#客栈整合回归) |
| 如何重建并逐路核对客栈选择及后继？ | [客栈四路复验](decisions/ADR-003-prototype.md#客栈四路复验) |
| M04 哪些结论可供 M05 使用？ | [样机取舍与重新评估](decisions/ADR-003-prototype.md#样机取舍与重新评估) · [v0.4.0 验收报告](../reports/v0.4.0/acceptance.md) |
| 普通对白如何按原生节拍查表、保留高位镜像？ | [GB 等待分派](decisions/ADR-004-event-stream.md#gb-等待分派验收) · [控制分段与节拍](guides/dialogue-program.md#普通对白的接入边界) |
| 中文加载可等待多久，哪些行为不能变？ | [有界等待与独立显示节奏](decisions/ADR-005-dialogue-timing.md) |
| 如何在不推迟返回的情况下预载、恢复并复验中文短句？ | [等待分段与连续像素检查](decisions/ADR-003-prototype.md#首谈与重谈验证) |
| 如何区分主角语义名与原档姓名，避免事件返回即恢复？ | [姓名与下一页](decisions/ADR-003-prototype.md#主角语义名与下一页) |
| 普通对白如何统一人名、称呼、语气和占位符？ | [首批术语](../data/glossary.json) · [译审基线](guides/translation.md) |
| 怎样复查普通对白批次、两名新村民与自动推进？ | [批次与双机路线](../reports/coverage/v0.5.0/lock.md) · [输入锁](../data/ordinary-batch.json) |
| 哪些普通对白无法仅改数据接入？ | [编译边界](guides/dialogue-program.md#普通对白的接入边界) · [首批反例与复核](../reports/coverage/v0.5.0/preflight.md) |
| 如何分机复验滚动首行、五行共存和恢复？ | [序章滚动分步复验](decisions/ADR-003-prototype.md#序章滚动分步复验) |
| 如何生成 12×12 字形索引、排查缺字并反解预览？ | [字形编译与复验](guides/glyph-index.md) |
| 12×12 在原版对白框能放多少字，如何与 8×8 对照？ | [ADR-001（视觉选定 A）](decisions/ADR-001-font-layout.md) · [样张参数](../data/dialogue-study.json) |
| 8×8 简中字形从哪来、如何核对许可和辨识度？ | [样字与许可](guides/glyph-sample.md) · [样张](../reports/v0.4.0/glyphs-8x.png) |
| 初版 N、未知和共享触发如何计数？ | [查询与复验](guides/coverage.md) · [区域统计](../reports/coverage/v0.3.0/summary.json) · [验收报告](../reports/v0.3.0/acceptance.md) |
| 哪些实际入口不在地图清单？哪些静态记录尚未触发或被共享？ | [核对方法](reverse/crosscheck.md) · [逐项差集](../data/event-crosscheck.jsonl) · [证据](../reports/v0.3.0/M03-05.md) |
| 如何定位非剧情窗口并区分 ROM、缓冲和未触发项？ | [入口与证据](reverse/windows.md) · [分类清单](../data/windows.json) · [双机型复核](../reports/v0.3.0/M03-04.md) |
| 如何核对字符、宏和动态姓名，逐条验证无损往返？ | [原版事件编解码](reverse/event-codec.md) · [机器表](../data/event-codec.json) · [逐条清单](../data/event-roundtrip.jsonl) · [报告](../reports/v0.3.0/M03-03.md) |
| 如何区分文字指令、指针和误命中？怎样查看各图分支和未知停址？ | [分类与路径规则](reverse/map-events.md) · [分组索引](../data/map-events/index.json) · [样本](../reports/v0.3.0/M03-02.02.md) · [批次差集](../reports/v0.3.0/M03-02.03.md) |
| 进村首谈和重谈会选不同脚本吗？ | [实测入口图](reverse/village-entry.md) · [地址和帧窗](../data/village-entry.json) · [双机型验证](../reports/v0.3.0/M03-02.01.md) |
| 同一段文字从不同分支触发，怎么登记和验证？ | [清单字段与操作](guides/m03-catalog.md) · [正式表](../data/catalog.json) · [合成验证](../reports/v0.3.0/M03-01.md) |
| 如何从无档新游戏复现首战、重谈、入队、交易、住宿和读档？ | [自然路线与判据](guides/m02-route.md) · [场景字段](../data/route.json) · [双机型证据](../reports/v0.2.0/M02-04.md) |
| 如何确认单帧错字、错状态、超时都能报错？ | [故障复验与存档保护](guides/m02-timing.md#故障复验与存档保护) · [M02 验收报告](../reports/v0.2.0/acceptance.md) |
| 原版何时出现和消失？错开输入后怎么比？ | [测量、预算与对齐](guides/m02-timing.md) · [事件表](../data/timing.json) · [实测结果](../reports/v0.2.0/M02-05.md) |
| 如何由标题首字定位真实显存写入及来源游标？ | [来源链和同帧导出](reverse/title-trace.md) · [样本](../data/title-trace.json) · [双机型证据](../reports/v0.2.0/M02-03.md)（仅标题） |
| 如何按键回放、核对断点和重现超时？ | [回放指南](guides/m02-replay.md) · [原版标题事件](../data/title-events.json) · [双机型实测](../reports/v0.2.0/M02-02.md) |
| 如何复核原版 DMG/SGB 冷启动、输入时基和存档隔离？ | [M02 冷启动指南](guides/m02-cold-boot.md) · [配置](../data/cold-boot.json) · [标题通过及 SGB 限制](../reports/v0.2.0/M02-01.md) |
| 如何独立复现 M01 基线？ | [v0.1.0 验收报告](../reports/v0.1.0/acceptance.md)（M01-06 同机干净目录复现通过） |
| 每个任务交付了什么？ | [任务产物索引](../ARTIFACTS.md) · [D07 登记要求](../CLAUDE.md#d07--任务产物登记) |
| 如何运行 M01 工具并复核原版构建？ | [环境与命令](guides/m01-build.md) · [M01-03 命令验收](../reports/v0.1.0/M01-03.md) · [M01-05 本地双构建通过](../reports/v0.1.0/M01-05.md) |
| 原版偏移、Bank 和 CPU 地址如何互查？ | [M01-04 原版 ROM 地址与镜像](reverse/rom-addresses.md) · [地址表](../data/rom-addresses.csv)（静态已验证，运行时待追踪） |
| 原版文本如何识别？姓名如何处理？ | [D01 数据与编译、主角命名](../CLAUDE.md#d01--数据与编译约束) |
| 何时能换图块？怎样避免首帧闪现日文？ | [D02 图块与翻页](../CLAUDE.md#d02--图块与翻页约束--默认策略) |
| 菜单、商店、战斗分别验什么？ | [D03 模块边界](../CLAUDE.md#d03--模块边界默认策略逐模块验收) |
| 如何复现、追踪和控制日志量？ | [工程约定第四节 D04、D05](../CLAUDE.md#4-编程约定与决策登记) |
| 如何记录取舍、否决和替代关系？ | [ADR 规则和决策索引](decisions/README.md) · [新决策模板](decisions/TEMPLATE.md) |

## 新成果放在哪里

以下是归档规则，按需创建目录。每次新增主题时，在上表补上实际链接、适用模块及结论状态。

| 位置 | 应记录的内容 |
|---|---|
| `architecture/` | 当前系统如何工作：组件边界、数据流、资源归属和不变量 |
| `reverse/` | 原版如何工作：证据范围、已证实机制、待确认路径；地址表引用 `data/` |
| `modules/` | 单个模块的入口、状态转换、退出恢复及验收路径 |
| `decisions/` | 为什么选择或放弃某个方案，什么条件下重新评估 |
| `known-issues/` | 失败症状、最小复现、排除项、根因或假设、防复发用例 |
| `guides/` | 如何构建、翻译、调试和复测；注明依赖与预期输出 |

主题文档开头先写**结论、状态、适用范围、最近验证版本和任务 ID**。将推测和实测分段；旧项目经验只作线索。正文解释机制，链接到相关 ADR、数据及 `reports/` 的脱敏证据。原始日志、转储和截图不嵌入正文。

## 收工检查

1. 设计或认知变了吗？更新对应主题；跨里程碑取舍另立 ADR，并同步工程约定。
2. 两级索引能找到当前结论吗？被替代的旧文档能指向新结论吗？
3. 在任务台账关联文档与证据；签收时核对实际实现、文档和测试结果是否一致。
[M04R · v0.4.1 修订交付与复验（已签收）](../reports/v0.4.1/acceptance.md)

[05E 原版阶段增量、地图轮询、跨组访问与双写实验](reverse/tile-lifetime.md#释放入口骨架05d-3a) · [06 逐字、滚动、固定短按、地图同步与反色退出验收](reverse/tile-lifetime.md#单组实绘06) · [08 分层、随机取样与客栈告别等待超限](reverse/tile-lifetime.md#实绘阶段边界08) · [两帧容忍与输入例外](decisions/ADR-006-wait-tolerance.md)
