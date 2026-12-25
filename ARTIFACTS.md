# ONI 5 · 任务产物索引

按任务 ID 查找可复用的文件。进度与验收以[任务台账](TASKS.md)为准；登记要求见[工程约定 D07](CLAUDE.md#d07--任务产物登记)。链接指向当前工作树，历史版本以对应签收标签为准。

## M01 · v0.1.0 — 原版与工程基线

### M01-01

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 工程规范 | [工程约定](CLAUDE.md)规定项目边界、实现与交付纪律；[忽略规则](.gitignore)隔离私有文件。 |
| 新增 | 项目管理 | [任务台账](TASKS.md)管理范围、依赖、进度与验收证据。 |
| 后续补充 | 技术文档 | [文档导航](docs/README.md)、[决策索引](docs/decisions/README.md)与[决策模板](docs/decisions/TEMPLATE.md)用于查阅和记录技术取舍。 |
| 后续补充 | 项目管理 | 本索引 `ARTIFACTS.md` 与工程约定 D07，按任务定位产物，不另计验收点。 |

### M01-02

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 登记 | 私有输入 | `roms/original/oni5_original.gb` 仅本地只读，不入 Git；大小和 SHA-256 见下行。 |
| 新增 | 数据 | [原版指纹](data/original.json)标识唯一支持的日版修订。 |
| 新增 | 验收报告 | [原版校验与复核](reports/v0.1.0/M01-02.md)记录身份和校验结果。 |

### M01-03

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 命令入口 | [oni5.py](scripts/oni5.py)提供 `verify-rom` 和 `build`；[包入口](scripts/__init__.py)标识 Python 包。 |
| 新增 | 构建模块 | [build_rom.py](scripts/build_rom.py)核对源指纹、预期字节与补丁范围，禁止覆盖输出。 |
| 新增 | 校验模块 | [rom_checksums.py](scripts/rom_checksums.py)核对容量并计算头部、全局校验和。 |
| 新增 | 合成测试 | [命令行回归](tests/test_m01_03.py)覆盖成功构建和四类拒绝场景。 |
| 新增 | 操作指南 | [构建环境与命令](docs/guides/m01-build.md)说明依赖、用法和输入要求。 |
| 新增 | 验收报告 | [命令验证记录](reports/v0.1.0/M01-03.md)列出实测环境、命令、结果与未覆盖范围。 |

### M01-04

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 地址模块与数据 | [rom_address.py](scripts/rom_address.py)转换原版地址并生成[镜像地址表](data/rom-addresses.csv)。 |
| 修改 | 命令入口 | [oni5.py](scripts/oni5.py)新增 `address` 查询与导表。 |
| 新增 | 测试与证据 | [地址回归](tests/test_m01_04.py)检查往返、边界、选择值和非法输入；[验收报告](reports/v0.1.0/M01-04.md)记录复现命令与限制。 |
| 新增 / 修改 | 技术文档 | 新增[原版地址模型](docs/reverse/rom-addresses.md)，更新[文档导航](docs/README.md)。 |

### M01-05

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 修改 | 构建工具 | [命令入口](scripts/oni5.py)增加 `baseline`；[构建模块](scripts/build_rom.py)核验原版并在新目录构建无改动输出。 |
| 新增 | 私有输出 | `roms/build/m01-05-a/oni5.gb`、`roms/build/m01-05-b/oni5.gb` 供本地逐字节比对，指纹同[原版](data/original.json)，不入 Git。 |
| 新增 | 测试与证据 | [合成回归](tests/test_m01_05.py)验证构建与拒绝行为；[双构建报告](reports/v0.1.0/M01-05.md)记录原版实测和 Git 隔离。 |
| 修改 | 操作指南 | [构建指南](docs/guides/m01-build.md)补充复现命令，更新[文档索引](docs/README.md)。 |

### M01-06

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 里程碑报告 | [v0.1.0 验收报告](reports/v0.1.0/acceptance.md)汇总 M01-01 至 M01-06、目录指纹、独立复现、隔离检查及未测范围。 |
| 修改 | 文档与管理 | [构建指南](docs/guides/m01-build.md)、[文档索引](docs/README.md)、[台账](TASKS.md)及本索引关联复现结论。无新增公开 ROM 或补丁。 |

## M02 · v0.2.0 自动回放与原版参照

### M02-01

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 运行工具 | [离线驱动](scripts/cold_boot.py)、[SameBoy 无界面运行器](scripts/cold_boot.c)、[版本与标题指纹](data/cold-boot.json)核对原版双机型冷启动。 |
| 新增 | 测试与文档 | [防误判测试](tests/test_m02_01.py)、[操作和时基说明](docs/guides/m02-cold-boot.md)、[验收证据](reports/v0.2.0/M02-01.md)。 |
| 新增 | 私有证据 | `local/m02/title-ew_zcudm/`、`local/m02/title-17tkzp9n/` 存两轮标题图与日志，像素指纹见[配置](data/cold-boot.json)。 |
| 修改 | 入口与索引 | [命令入口](scripts/oni5.py)增加 `cold-boot`；[文档索引](docs/README.md)、[台账](TASKS.md)和本索引同步。 |

### M02-02.01

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 回放与用例 | [回放驱动](scripts/replay.py)、[标题事件](data/title-events.json)、[按键用例](tests/title-replay.json)、[回归测试](tests/test_m02_02.py)验证有序断点及状态。 |
| 修改 | 核心与入口 | [C 运行器](scripts/cold_boot.c)按帧传输状态，[共享输入校验](scripts/cold_boot.py)、[命令入口](scripts/oni5.py)接入回放。 |
| 新增 | 指南与证据 | [回放指南](docs/guides/m02-replay.md)、[实测报告](reports/v0.2.0/M02-02.md)；私有现场 `local/m02/replay-ftebb1n6/`、`local/m02/replay-ibiycxg5/`。 |
| 修改 | 导航 | [文档索引](docs/README.md)、[任务台账](TASKS.md)与本索引。 |

### M02-02.02

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 修改 | 超时与重放 | [回放驱动](scripts/replay.py)、[命令入口](scripts/oni5.py)、[输入截断点](tests/title-replay.json)、[负例测试](tests/test_m02_02.py)、[指南](docs/guides/m02-replay.md)、[报告](reports/v0.2.0/M02-02.md)及[台账](TASKS.md)。 |
| 新增 | 私有现场 | `local/m02/replay-xyn72gdg/`、`local/m02/replay-p2vm50t3/` 保存超时与重放，`local/m02/replay-m2vcqqep/` 独立恢复，`local/m02/replay-mh2tki73/`、`local/m02/replay-o5ln3gpr/` 为缺键失败和复现。 |

### M02-03.01

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 追踪与核验 | [探针](scripts/trace.h)、[解析器](scripts/title_trace.py)、[样本](data/title-trace.json)、[测试](tests/test_m02_03.py)回查游标、指令和栈。 |
| 修改 | 编译与运行 | [临时核心插桩](scripts/cold_boot.py)、[运行器](scripts/cold_boot.c)、[入口](scripts/oni5.py)支持 `trace-title`。 |
| 新增 | 文档与证据 | [原理与查询](docs/reverse/title-trace.md)、[实测报告](reports/v0.2.0/M02-03.md)；私有轨迹在 `local/m02/trace-zgaytc52/` 和 `local/m02/trace-po23e0xc/` 的机型子目录。 |

### M02-03.02

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 修改 | 同帧采集 | [探针](scripts/trace.h)、[解析器](scripts/title_trace.py)、[测试](tests/test_m02_03.py)导出并核验地图、图案、OAM、寄存器及像素。 |
| 新增 | 私有快照 | 与 [M02-03.01](#m02-0301) 同目录；[实测报告](reports/v0.2.0/M02-03.md)列摘要，[查询说明](docs/reverse/title-trace.md)给出索引。 |
| 修改 | 导航 | [文档索引](docs/README.md)、[任务台账](TASKS.md)与本索引同步两项证据。 |

### M02-04.01

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 自然回放 | [驱动](scripts/route.py)、[输入](tests/route.json)、[地图指纹](tests/route-maps.json)、[字段](data/route.json)、[单测](tests/test_m02_04.py)覆盖无档首战至村口及后续各段。 |
| 修改 | 运行工具 | [命令入口](scripts/oni5.py)、[核心运行器](scripts/cold_boot.c)支持稀疏采样与电池传递。 |
| 新增 | 指南与证据 | [路线与判据](docs/guides/m02-route.md)、[六项报告](reports/v0.2.0/M02-04.md)；私有 `local/m02/route-70wga__r/` 保存四轮事件、截图、日志及测试电池，指纹见报告。 |
| 修改 | 导航 | [文档索引](docs/README.md)、[台账](TASKS.md)与本索引同步六项。 |

### M02-04.02

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 对话用例 | [near 至 back](tests/route.json)、[上下文](data/route.json)和[对象位置比较](scripts/route.py)验证同一村民重谈。[证据](reports/v0.2.0/M02-04.md) |

### M02-04.03

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 队伍用例 | [menu1 至 map2](tests/route.json)、[成员记录](data/route.json)与[菜单指纹](tests/route-maps.json)核对入队和开关。[证据](reports/v0.2.0/M02-04.md) |

### M02-04.04

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 住宿用例 | [field 至 rest](tests/route.json)及[报价和回图字段](data/route.json)验证扣款和回图。[证据](reports/v0.2.0/M02-04.md) |

### M02-04.05

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 交易用例 | [shop 至 outside](tests/route.json)、[余额与物品](data/route.json)、[未扣物品负例](tests/test_m02_04.py)核对卖三买一。[证据](reports/v0.2.0/M02-04.md) |

### M02-04.06

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 电池重启用例 | [start 至 loaded](tests/route.json)、[重启比较](scripts/route.py)、[反例](tests/test_m02_04.py)核对第一槽。私有副本同 [M02-04.01](#m02-0401)，[实测指纹](reports/v0.2.0/M02-04.md)。 |

### M02-05.01

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 测量与基准 | [12 批清单](reports/coverage/M02-05.md)、[事件与口径](data/timing.json)、[完整段和标记签名](tests/timing.json)、[逐帧验证器](scripts/timing.py)。私有状态摘要 `local/m02/timing-85bt2yiq/{dmg,sgb}.json`。 |
| 修改 | 操作入口 | [timing 子命令](scripts/oni5.py)、[技术索引](docs/README.md)。 |

### M02-05.02

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 对齐和预算 | [对齐实现](scripts/timing.py)、[延迟对照签名](tests/timing.json)、[规则测试](tests/test_m02_05.py)、[判据与复现](docs/guides/m02-timing.md)、[双机型实测](reports/v0.2.0/M02-05.md)。与 [05.01](#m02-0501) 共用帧流和摘要。 |

### M02-06.01

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 故障实验 | [隔离注入与证据](scripts/faults.py)、[单元测试](tests/test_m02_06.py)。私有前后指纹、图像与停点在 `local/m02/timing-jxmmajxh/`，见[实验结果](reports/v0.2.0/acceptance.md#故障注入)。 |
| 修改 | 共用判定 | [命令入口](scripts/oni5.py)、[段校验](scripts/timing.py)、[事件命中](scripts/replay.py)与[操作说明](docs/guides/m02-timing.md)。 |

### M02-06.02

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 里程碑报告 | [v0.2.0 验收报告](reports/v0.2.0/acceptance.md)汇总基线、预算、故障验证、指纹及限制。 |
| 修改 | 导航与管理 | [文档索引](docs/README.md)、[台账](TASKS.md)和本索引回链。 |

## M03 · v0.3.0 文本地图与分母

### M03-01

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 清单与校验 | [正式表](data/catalog.json)、[校验器](scripts/catalog.py)分开登记记录和触发上下文。 |
| 新增 | 测试与证据 | [共享分支样例](tests/catalog.json)、[回归](tests/test_m03_01.py)、[字段指南](docs/guides/m03-catalog.md)、[验收记录](reports/v0.3.0/M03-01.md)。 |
| 修改 | 入口与导航 | [命令入口](scripts/oni5.py)增加 `catalog`；同步[技术索引](docs/README.md)、[台账](TASKS.md)及本索引。 |

### M03-02.01

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 逆向与验证 | [入口图](docs/reverse/village-entry.md)、[地址和路径](data/village-entry.json)、[报告](reports/v0.3.0/M03-02.01.md)；私有轨迹 `local/m03/village-3_gcnlk_/{dmg,sgb}/events.bin`，指纹见报告。 |
| 新增 | 追踪与测试 | [指令采样](scripts/events.h)、[读取校验](scripts/events.py)、[反例](tests/test_m03_02.py)。 |
| 修改 | 入口与导航 | [命令](scripts/oni5.py)、[核心编译](scripts/cold_boot.py)、[回放器](scripts/cold_boot.c)增加可选追踪；同步[技术索引](docs/README.md)、[台账](TASKS.md)及本索引。 |

### M03-02.02

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 分类与保护 | [分类器和路径解析](scripts/map_events.py)、[样本与停址测试](tests/test_map_events.py)、[逆向说明](docs/reverse/map-events.md)、[分类报告](reports/v0.3.0/M03-02.02.md)；重跑私有轨迹 `local/m03/village-cmkds9__/{dmg,sgb}/events.bin`，指纹见报告。 |
| 修改 | 命令与导航 | [统一入口](scripts/oni5.py) 增加 map-events；同步[技术索引](docs/README.md)、[台账](TASKS.md)与本索引。 |

### M03-02.03

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 入口、条件和调查清单 | [索引与候选](data/map-events/index.json)、[0C](data/map-events/0C.jsonl)、[0D](data/map-events/0D.jsonl)、[0E](data/map-events/0E.jsonl)、[0F](data/map-events/0F.jsonl)、[批次报告](reports/v0.3.0/M03-02.03.md)。 |
| 共用 | 导出与检查 | 复用[分类工具、测试和说明](#m03-0202)导出四组、核对差集；同步[技术索引](docs/README.md)、[台账](TASKS.md)与本索引。 |

### M03-03.01

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 映射与验证 | [机器表](data/event-codec.json)、[编解码器](scripts/event_codec.py)、[回归测试](tests/test_m03_03.py)、[原理](docs/reverse/event-codec.md)、[三项共用报告](reports/v0.3.0/M03-03.md)。 |
| 修改 | 命令与导航 | [统一入口](scripts/oni5.py)、[技术索引](docs/README.md)、[台账](TASKS.md)与本索引。 |

### M03-03.02

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 修改 | 自然取样 | [采样回调](scripts/events.h)、[核心入口](scripts/cold_boot.c)、[回放](scripts/events.py)支持可选姓名与字形核对；私有 `local/m03/village-vzu5zwm_/{dmg,sgb}/{font-name,names,events}.bin` 指纹见[报告](reports/v0.3.0/M03-03.md#02-宏参数和姓名)。共用[编解码与测试](#m03-0301)。 |

### M03-03.03

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 字节比较 | [逐条清单](data/event-roundtrip.jsonl)，含全部比较位置、摘要和根关联；[差集报告](reports/v0.3.0/M03-03.md#03-逐条差集)。共用[工具和索引](#m03-0301)。 |

### M03-04.01

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 三项共用入口盘点 | [分类表](data/windows.json)、[验证器](scripts/windows.py)、[反例](tests/test_m03_04.py)、[说明](docs/reverse/windows.md)、[证据](reports/v0.3.0/M03-04.md)。私有 `local/m03/windows-r9xtvh1e/`、`local/m03/windows-t5wzttht/` 两轮双机原始轨迹，指纹见报告。 |
| 修改 | 追踪与导航 | [回调](scripts/events.h)、[运行器](scripts/cold_boot.c)、[命令](scripts/oni5.py)、[文档索引](docs/README.md)、[台账](TASKS.md)和本索引。 |

### M03-04.02

共用[盘点工具和分类表](#m03-0401)，新增 shop、inn、item、spell 条目；无另存副本。[服务与资料证据](reports/v0.3.0/M03-04.md#02-服务和资料)。

### M03-04.03

共用[盘点工具和分类表](#m03-0401)，新增 battle、title、ending 条目，复用[标题样本](data/title-trace.json)。[战斗与图形证据](reports/v0.3.0/M03-04.md#03-战斗和图形)。

### M03-05.01

新增[核对器](scripts/crosscheck.py)、[双向明细](data/event-crosscheck.jsonl)、[测试](tests/test_m03_05.py)、[规则](docs/reverse/crosscheck.md)、[报告](reports/v0.3.0/M03-05.md)。修改[采样](scripts/events.h)、[回放与读档](scripts/windows.py)、[命令](scripts/oni5.py)、[导航](docs/README.md)、[台账](TASKS.md)和本索引。双机私有全程与重启轨迹 `local/m03/windows-ldeyxf6h/`、`local/m03/windows-w04ijxpa/`，指纹见明细首行。

### M03-05.02

共用[双向工具和数据](#m03-0501)，反向行列各静态区间、根、未触发及可达性缺口，无独立副本。[反查证据](reports/v0.3.0/M03-05.md#02-静态反查)。

### M03-06.01

新增[生成器](scripts/coverage.py)、[触发和调查项](reports/coverage/v0.3.0/contexts.jsonl)、[分区汇总及指纹](reports/coverage/v0.3.0/summary.json)、[指南](docs/guides/coverage.md)；修改[命令](scripts/oni5.py)、[导航](docs/README.md)、[任务台账](TASKS.md)及本索引。不替代 M03-05 核对明细。

### M03-06.02

新增[共享分支与差集测试](tests/test_m03_06.py)、[v0.3.0 验收报告](reports/v0.3.0/acceptance.md)，共用[覆盖清单](#m03-0601)。私有复验：`local/m03/village-tugl6phd/`、`local/m03/village-zfdp2wxz/` 村庄和姓名；`local/m03/windows-7lg8r0ec/`、`local/m03/windows-bnuu7pgd/` 窗口及全程；`local/m02/trace-v_t7us6o/`、`local/m02/route-xg1pmzki/` 标题与电池读档。指纹和复验口径见报告及其分项链接。

## M04 · v0.4.0

### M04-01.01

| 变更 | 类型 | 产物与用途 |
|---|---|---|
| 新增 | 字形预览 | [来源及散列](data/glyph-sample.json)、[生成器](scripts/glyph_sample.py)、[原尺寸](reports/v0.4.0/glyphs-1x.png)、[放大样张](reports/v0.4.0/glyphs-8x.png)；本地输入 `local/m04/fusion-2026.11.10.zip` 不提交。 |
| 新增 | 设计与验证 | [来源许可、复现及读感](docs/guides/glyph-sample.md) |
| 新增 | 12×12 离线对照 | [ADR-001](docs/decisions/ADR-001-font-layout.md)、[试句及指纹](data/dialogue-study.json)、[模拟器](scripts/dialogue_study.py)、[边界测试](tests/test_dialogue_study.py)。私有底图 `local/m02/route-xg1pmzki/dmg-1/talk.png`；`local/m04/` 内 `fusion12.zip`、`mock-*.png`、`sizes.png`、`spacing.png`、`leading.png`、`inset.png`、`inset-1x.png` 仅供本地评审。 |
| 修改 | 共用工具及决策 | [BDF 解码和输出](scripts/glyph_sample.py)、[决策索引](docs/decisions/README.md) |
| 修改 | 视觉验收 | [D03](CLAUDE.md#d03--模块边界默认策略逐模块验收)、[方案 A 决策及实测边界](docs/decisions/ADR-001-font-layout.md#决策及影响)。负责人确认本地 `local/m04/mock-12-12-16.png` 对应布局，非运行时验收。 |
| 修改 | 导航 | [文档索引](docs/README.md)、[台账](TASKS.md)及本索引。 |

### M04-01.02

新增[字形编译器](scripts/glyph_index.py)、[正例](tests/glyph-records.json)、[故意缺字](tests/glyph-missing.json)、[回归](tests/test_glyph_index.py)、[格式与实测](docs/guides/glyph-index.md)。修改[共用 BDF 读取](scripts/glyph_sample.py)、[导航](docs/README.md)、[台账](TASKS.md)和本索引。复用 [A 方案字体配置](data/dialogue-study.json)。本地 `local/m04/index01/`、`index02/` 各含 `index.json`、`font.bin`、`preview.png`，`local/m04/reject01/missing.json` 为负例证据，不提交字体子集。

### M04-02.01

新增[等长编译与读回探针](scripts/inline_dialogue.py)、[受控样本](tests/inline-dialogue.json)、[故障测试](tests/test_inline_dialogue.py)、[复验及摘要](docs/guides/inline-dialogue.md)。修改[导航](docs/README.md)、[台账](TASKS.md)与本索引。仅在内存比对，不生成镜像。

### M04-02.02

新增[变量及宏编译](scripts/dialogue_program.py)、[合成样本](tests/dialogue-program.json)、[技术说明](docs/guides/dialogue-program.md)、[编译回归](tests/test_dialogue_program.py)。修改[原位探针](scripts/inline_dialogue.py)共用源区间校验，以及[导航](docs/README.md)、[台账](TASKS.md)与本索引。

### M04-02.03

共用 [M04-02.02](#m04-0202) 的主机目录、读回程序、原版输入和故障测试，见[重定位与返回](docs/guides/dialogue-program.md#重定位与返回)。无独立镜像。

### M04-02.04

共用 [M04-02.02](#m04-0202) 的编译器与[拒绝测试](tests/test_dialogue_program.py)，见[按 ID 拒绝与复验](docs/guides/dialogue-program.md#拒绝与复验)。失败不输出编译产物。

### M04-03.01

新增[采集](scripts/tile_trace.py)、[核心插桩](scripts/tile_hooks.py)、[帧记录](scripts/tile_hooks.c)、[分析](scripts/tile_lifetime.py)、[测试](tests/test_tile_lifetime.py)。修改[临时编译](scripts/cold_boot.py)及[运行器](scripts/cold_boot.c)，仅显式启用。新增[双机摘要](data/tile-lifetime.json)、[生命周期](docs/reverse/tile-lifetime.md)、[ADR-002](docs/decisions/ADR-002-tile-lifetime.md)。私有 `local/m04/tiles-*/{dmg,sgb}/{tiles.bin,anchors.json}` 保存逐帧原版取图及锚点，指纹见摘要。

### M04-03.02

共用 [M04-03.01](#m04-0301)，`scroll.rows` 与[五行共存](docs/reverse/tile-lifetime.md#滚动)，无独立转储。

### M04-03.03

共用 [M04-03.01](#m04-0301)，`chain/choice.quiet` 与[替换边界](docs/reverse/tile-lifetime.md#连续事件与选择)，无运行时补丁。

### M04-03.04

共用 [M04-03.01](#m04-0301)，`shop.choose/buy` 与[缺口分解](docs/reverse/tile-lifetime.md#商店压力)，无商店译文或镜像。

### M04-04.01

新增[图案合成与预排](scripts/tile_plan.py)、[五组样本](tests/tile-plan.json)、[回归](tests/test_tile_plan.py)及[设计](docs/guides/tile-plan.md)。仅主机生成，未授予 VRAM 所有权。

### M04-04.02

共用 [M04-04.01](#m04-0401)，[缺口和旧字保护](docs/guides/tile-plan.md#容量与旧字)，无独立文件。

### M04-04.03

共用 [M04-04.01](#m04-0401)，[分阶段加载与恢复表](docs/guides/tile-plan.md#增量与恢复)，无独立文件。

### M04-04.04

共用 [M04-04.01](#m04-0401)，[动画冲突](docs/guides/tile-plan.md#动画冲突)，无独立文件。

### M04-05.01

新增[样机源码](runtime/dialogue.asm)、[构建器](scripts/prototype_build.py)、[合成布局测试](tests/test_prototype_build.py)、[ADR-003](docs/decisions/ADR-003-prototype.md)。私有 `roms/build/gateway-{a,b}/{prototype.gb,layout.json}` 为可复建的空转发基线，摘要见 ADR。

### M04-05.02

新增[转发见证](scripts/prototype.h)、[回放核对](scripts/prototype_trace.py)、[本地指令检查](scripts/sm83_view.py)，修改[核心编译](scripts/cold_boot.py)及[测试运行器](scripts/cold_boot.c)支持显式扩展镜像；`local/m04/witness-mscrxarc/` 私有原版和空转发对照。结论见[转发契约](docs/decisions/ADR-003-prototype.md#转发契约)。

### M04-05.03

新增[运行时样机](runtime/sample.asm)、[资源组生成](scripts/prototype_resources.py)，修改[构建器](scripts/prototype_build.py)以 `--sample` 单独构建；私有 `roms/build/short-{h,i}/{prototype.gb,layout.json}`，指纹及排除的失败试验见[首谈与重谈验证](docs/decisions/ADR-003-prototype.md#首谈与重谈验证)。

### M04-05.04

新增[逐帧及全程复验](scripts/short_witness.py)，修改[设计索引](docs/README.md)和[样机设计](docs/decisions/ADR-003-prototype.md#首谈与重谈验证)。私有 `local/m04/witness-nfksuapv/` 含原版和候选连续样本、候选全程轨迹；原版全程复用 M04-05.02，复验命令可以重新生成两者。

### M04-06.01

新增[样机文本与预载槽](data/prototype-lines.json)、[揭示回归](tests/test_short_witness.py)。修改[资源生成](scripts/prototype_resources.py)、[构建边界](scripts/prototype_build.py)、[样机](runtime/sample.asm)、[自然验证](scripts/short_witness.py)、[设计索引](docs/README.md)、[姓名方案及指纹](docs/decisions/ADR-003-prototype.md#主角语义名与下一页)。私有 `roms/build/hero-c/`、`local/m04/witness-a07t8c7g/source-{dmg,sgb}/`、`local/m04/witness-1q0qznhi/`、`local/m04/witness-vksnqvfm/` 分别为样机、原版姓名现场、候选姓名现场及短句和全程复测。原版全程同 M04-05.02。

### M04-06.02

新增[分机回放与整屏检查](scripts/scroll_witness.py)、[恢复故障对照](tests/test_scroll_witness.py)。修改[样机文本](data/prototype-lines.json)、[资源预排](scripts/prototype_resources.py)、[构建边界](scripts/prototype_build.py)、[滚动运行时](runtime/sample.asm)、[设计索引](docs/README.md)及[分步证据与指纹](docs/decisions/ADR-003-prototype.md#序章滚动分步复验)。私有样机 `roms/build/scroll-{a,b,check1}/`；`local/m04/witness-w29etwbp/` 为 DMG，`local/m04/witness-q15yiihd/` 为 SGB，`local/m04/witness-ykesr25a/` 为整合回归；原版姓名与全程基线见 M04-06.01、M04-05.02。

### M04-06.03

新增[客栈分支接口](scripts/choice_route.py)、[输入与指纹](tests/choice-route.json)、[路线测试](tests/test_choice_route.py)和[复验说明](docs/guides/choice-route.md)，用于自然按键分支及原版后继核对。

新增[整合回归记录](docs/decisions/ADR-003-prototype.md#客栈整合回归)。私有 `local/m04/` 下 `witness-0sisg6oy/`、`witness-xmcc1zhw/`、`witness-1c3yfbha/` 分别为 pick-f 双机全程、客栈四路、其他场景的采样及检查点。

修改[选择检查器](scripts/choice_witness.py)支持分支筛选和已有采样复核；新增[失败对照](tests/test_choice_witness.py)。修改[设计索引](docs/README.md)和[四路诊断](docs/decisions/ADR-003-prototype.md#四路失败对照)。私有 `local/m04/witness-7o63zrfd/` 为原版、`local/m04/witness-94xj7kqd/` 为未通过的 pick-a 采样。

G1.3b 隔离：[客栈四路复验](docs/decisions/ADR-003-prototype.md#客栈四路复验)。复用私有 `pick-e` 和 `pick-control-menu`，新增本地 `local/m04/witness-28f26bn3/` 双版本 SGB 姓名采样与 `steps.log`，仅作诊断。

G1.3b-06/07：修改[绘制分流](runtime/sample.asm)和[构建边界](scripts/prototype_build.py)，本地 `roms/build/pick-f/` 与 `local/m04/witness-h5pspyv8/` 为独立候选及 SGB 姓名采样。[指纹和限制](docs/decisions/ADR-003-prototype.md#客栈四路复验)。

### M04-06.04

新增[v0.4.0 验收报告](reports/v0.4.0/acceptance.md)，记录重建指纹、测试、范围与限制。修改[工程约定](CLAUDE.md) D01–D04、[测量结论](docs/decisions/ADR-002-tile-lifetime.md)、[样机取舍](docs/decisions/ADR-003-prototype.md#样机取舍与重新评估)、[决策索引](docs/decisions/README.md)与[总索引](docs/README.md)。本地 `roms/build/m04-review-a/`、`roms/build/m04-review-b/` 为独立复建，指纹见报告，镜像不提交。

## M04R · v0.4.1

### M04R-01

沿用原批[来源复核](scripts/dialogue_origin.py)与[入口身份校验](scripts/event_keys.py)。[双机证据](M04R-LOG.md)仅覆盖原批。

### M04R-02

沿用[分行数据](data/ordinary-lines.json)与[节拍编译器](scripts/dialogue_ticks.py)，[验收记录](M04R-LOG.md)限主机侧。

### M04R-03

沿用[事件流编码](scripts/event_stream.py)与[组合链接核验](scripts/combined_resources.py)，[验收记录](M04R-LOG.md)限离线容量及无损读回。

### M04R-09

新增[修订交付报告](reports/v0.4.1/acceptance.md)，记录原版、L 与独立重建指纹、改动范围、例外和未测项。私有 `roms/build/m04r09-a/prototype.gb`、`roms/build/m04r09-b/prototype.gb` 只用于逐字节复验，未替换 06/08 候选。2026-12-25 已签收。

### M04R-08

[历史分层及等待核验](scripts/legacy_windows.py)：`local/m04/` 下 `witness-6p8s65yg` 双机标题运行目录及 SGB 正常轨迹、`witness-xtthr3cd` SGB 去对象及关闭扫描、`witness-ng1f7bz9` 四支双版精确时钟与 `evidence/` 截图。[失败复现](reports/coverage/v0.5.0/regression.md)。

新增[战后自然回放](scripts/field_return.py)和[随机写入复算](scripts/field_scan.py)。`local/m04/witness-mw_14qgs` 原/L 总线，`witness-u8nf_kvn` 前战调用点，`witness-pyoep1_i` 住宿两支及存读档（均在 `local/m04/`）。

新增[野外遇敌首差检查](scripts/field_scan.py)与 `ONI_FIELD_SCAN` 只读探针。私有对照 `local/m04/witness-okfeyw53`、判定轨迹及截图 `local/m04/witness-crlcv28u/{base,full}-dmg/`。

历史回归私有证据：`local/m04/witness-s8d2liyl` 双机滚动、DMG 客栈两支及未完成采集；`local/m04/witness-fk1j_eot` 双机完整路线的锚点、存档副本和截图，详见[回归摘要](reports/coverage/v0.5.0/regression.md)。

新增[姓名场景分层与时钟核验](scripts/hero_layers.py)，扩展关闭探针至姓名窗口；本地分层 `local/m04/witness-dnpy9o2f`、时间戳 `local/m04/witness-1hejtxmm`。

新增[短句关闭扫描校验](scripts/close_scan.py)，[模拟器探针](scripts/prototype.h) 可选 `ONI_CLOSE_SCAN`，私有写入记录 `local/m04/witness-k7geinu1/`。DMG 姓名对照及截图 `local/m04/witness-f4qwxnu4/`。

新增[短句分层诊断](scripts/short_layers.py)，本地 `local/m04/witness-z4dp6wgk` 保存 DMG 双版本三种渲染输出，依赖下列历史短句正常输出作一致性检查。

新增[固定短按与首读归类](scripts/wait_follow.py)，复用六路总线；历史短句原始输出与首差截图在 `local/m04/witness-8jpi2bgd/`，见[局部截图索引](reports/coverage/v0.5.0/regression.md)。

新增[提示边界检查](scripts/prompt_check.py)，`local/m04/witness-z54obmjg` 保存 DMG 东五路按键与画面对照。

新增[两帧决策](docs/decisions/ADR-006-wait-tolerance.md)与[等待和单脉冲复现](scripts/wait_budget.py)，修改[观测起点](scripts/prototype.h)；本地 `local/m04/witness-jxte_7hs` 为固定六路，`local/m04/witness-w7hfuul3` 为 DMG 单脉冲对照。

阻塞中，新增[综合回归阶段表](reports/coverage/v0.5.0/regression.md)，修改[阶段检查](scripts/phase_check.py)适配 L 首写；私有 `local/m04/witness-5mpg62xj/phase-write.json` 记录逐次上界。旧 `phase-ready.json` 在此目录使用了含节拍的尾点，已否决。未生成新 ROM 或第三格截图。

### M04R-07

新增[逐次对照表](reports/coverage/v0.5.0/semantics.csv)、[采集与对照](scripts/dialogue_semantics.py)、[返回与确认负例](tests/test_dialogue_semantics.py)；修改[只读观测](scripts/prototype.h)，仅在事件计时加 `ONI_SEMANTICS` 时补采。私有 `local/m04/witness-kj1lnrr5` 原版、`local/m04/witness-007svd7z` 为 [06 L 版](#m04r-06)，沿用其固定输入像素，未另建 ROM。[复验说明](docs/guides/dialogue-program.md#原批-gb-语义复验07)。

### M04R-06

收口 L（替代 I，I 留作退出反例）：[地图同步](runtime/sample.asm)、[等待桶](runtime/wait_lookup.asm)、[生成器](scripts/combined_resources.py)、[原字节和入口守卫](scripts/prototype_build.py)、[框位和证据](data/glyph-display.json)、[普通速度入口](scripts/glyph_check.py)、[边缘测试](tests/test_display_check.py)。私有 `roms/build/draw-glyph-l/prototype.gb` 与 `draw-glyph-lcheck` 重建相同，SHA-256 `1c850e3ac25cebb1b8f9fd3401972fb3ecbd74d534aee6ede1796a90df331350`；`local/m04/` 下 `witness-5mpg62xj` 固定、`witness-1pqufc8q` 反色、`witness-1zg4vgg_` 普通速度。[复验说明](docs/reverse/tile-lifetime.md#单组实绘06)。

I 复核：新增[逐帧反色退出检查](scripts/exit_check.py)，修改[模拟器对照](scripts/prototype.h)、[采样开关](scripts/batch_check.py)。`local/m04/witness-shle1ga1` 普通速度，`local/m04/witness-hmzkin7f` 反色负样本；均使用下述 I 镜像。

I 固定输入：新增[确认序列对照](scripts/confirm_check.py)，修改[当组揭字加速](runtime/batch_column.asm)、[严格墨纸判定](scripts/cold_boot.c)、[完整列末探针](scripts/prototype.h)、[节拍校验](scripts/batch_check.py)与[反例](tests/test_display_check.py)。私有 `roms/build/draw-glyph-i/prototype.gb` SHA-256 `296a3449a1e9b0b0ec11e5110a8c52b4658437016ea9c83faffbfba7fcc6cb60`，`local/m04/witness-rf1scbya` 固定六路。

E 滚动试验：修改[网关](runtime/sample.asm)、[绘制与搬行](runtime/batch_column.asm)、[构建边界](scripts/prototype_build.py)、[读写探针](scripts/prototype.h)、[回放与坐标核验](scripts/batch_check.py)。私有 `roms/build/draw-glyph-e/prototype.gb` SHA-256 `e9467c47d48881c88d6a18f1435430097e91122d34c8600192b47478c0d18252`，`local/m04/witness-{xqvo2t9a,gzy9_jsu}` 分别延长、固定。

新增[全框前缀检测](scripts/display_check.py)、[半字与混帧反例](tests/test_display_check.py)，修改[核心采集](scripts/cold_boot.c)。私有 `local/m04/witness-{wimwipyj,ne96vosw}` 为 C/D 画面；`roms/build/draw-glyph-d/prototype.gb` SHA-256 `a3843f1c4842ca121972943aae12635c9967300823c2b14ff44592327ac23fee` 为滚动修复前对照。

新增[逐字核验](scripts/glyph_check.py)、[遮罩与容量反例](tests/test_glyph_ticks.py)，修改[流编码](scripts/event_stream.py)、[传输](runtime/probe_group.asm)、[绘制](runtime/batch_column.asm)、[组容量](scripts/ready_boundary.py)、[链接](scripts/combined_resources.py)、[构建](scripts/prototype_build.py)。本地 `roms/build/draw-glyph-c/prototype.gb` SHA-256 `f5bc0574ed02d7de37542f0e1e1386aee7a932b7d4cc76172d385756b0781c2f`，替代下列 A 供试玩；固定、延长和正常速度轨迹 `local/m04/witness-{w4xvpudo,oxh_9pk7,_6ru_uc0}`。

新增[单字编排](scripts/glyph_ticks.py)、[单字入口](runtime/glyph_probe.asm)，构建选项 `--draw-glyph`。`roms/build/draw-glyph-a/prototype.gb` SHA-256 `fe7a5f0cebacb9a5c6d1fd577a246f66bb8fb3332706676e7166d7a4c6d3ce64`，私有 `local/m04/witness-73_oqxyk`，有中间帧异常，仅诊断。

新增[多组逐拍核验](scripts/batch_check.py)，修改[模拟器采样](scripts/prototype.h)（仅开启批量审计时记录每拍结束），私有轨迹 `local/m04/witness-{r84_kxzj,lz5azocv}` 对应固定及调整对照。

新增[多组入口](runtime/batch_probe.asm)、[节拍解码](runtime/batch_column.asm)，同一构建器 `--draw-batch`，本地 `roms/build/draw-batch-a/prototype.gb` SHA-256 `a607deabc29ec2875f0b488ff492b8e2b915bc9c5bf64437a695e6fd030eb28d`，首轮试验，不替代单组基准。

新增[单组入口](runtime/draw_probe.asm)、[冷启动及确认对照](scripts/draw_check.py)，修改[列处理](runtime/sample.asm)、[构建参数](scripts/prototype_build.py)、[列编译](scripts/combined_resources.py)。本地独立 `roms/build/draw-first-a/prototype.gb` SHA-256 `3bd637be7c7d0fc22012853be1c2370434a053815ac81e32ebbf4d32bf7701b1`。仅单组实验，见[设计与复测](docs/reverse/tile-lifetime.md#单组实绘06)。

### M04R-05

05E-3 新增[双写入口](runtime/pair_probe.asm)，修改[复制循环](runtime/probe_group.asm)、[构建](scripts/prototype_build.py)、[链接](scripts/combined_resources.py)、[六路核验](scripts/cycle_check.py)。私有 `roms/build/pair-probe-a/prototype.gb` SHA-256 `3e35548ae156895553302bd7830a29f1c33a011c63af6e8c1f895c93b3853287`，仅实验，不替代单写。

05E-3 第八轮扩展[指定交接组](scripts/cycle_check.py)与[跨组写核验](scripts/cross_check.py)。`ONI_PICK_A=local/m04 python3 -m scripts.cycle_check --align --cross-pair 136BA:1,136EF:0`；复读用 `local/m04/witness-w5u35vhs` 替换 `--align`。

05E-3 第七轮新增[跨组槽位筛查](scripts/reuse_check.py)及[反例](tests/test_reuse_check.py)。`ONI_PICK_A=local/m04 python3 -m scripts.reuse_check local/m04/witness-jm83_a4g`，只筛选、不授权跳过恢复。

05E-3 第六轮新增[重装前分段](scripts/reload_path.py)，`python3 -m scripts.reload_path local/m04/witness-{k3jtssol,jm83_a4g}`（Bash）复核时钟与独立传输探针。

05E-3 第五轮修改[交叉采集](scripts/wake_check.py)，新增[四组输入复核](scripts/input_factor.py)。在第四轮命令追加环境变量 `ONI_SWAP_INPUT=1` 采 B/C；`python3 -m scripts.input_factor local/m04/witness-{k3jtssol,ihg43u5h}`（Bash）。

05E-3 第四轮修改[总线采样](scripts/prototype.h)和[延长采集](scripts/wake_check.py)，新增[相位与内存核对](scripts/state_bus_check.py)。`ONI_PICK_A=local/m04 ONI_STATE_BUS=1 python3 -m scripts.wake_check`；`python3 -m scripts.state_bus_check local/m04/witness-{k3jtssol,apx2j8sd}`（Bash）。

05E-3 第三轮修改[渲染开关](scripts/cold_boot.c)，新增[图层对照](scripts/layer_check.py)。分别附加 `ONI_HIDE_OBJ=1` 或 `ONI_HIDE_BG=1` 运行第二轮采集；复读 `python3 -m scripts.layer_check local/m04/witness-{apx2j8sd,8118i44f,kkpazw2x}`（Bash）。

05E-3 第二轮：修改[中断采样](scripts/prototype.h)，新增[唤醒与像素对照](scripts/wake_check.py)。`ONI_PICK_A=local/m04 python3 -m scripts.wake_check` 采集，`python3 -m scripts.wake_check local/m04/witness-apx2j8sd` 复读。退出成功表示反例复现，不是验收通过。

05E-3 修改[地图输入采样](scripts/prototype.h)，新增[交还与非目标对照](scripts/return_check.py)。`python3 -m scripts.return_check local/m04/witness-muyzxsu3 local/m04/witness-jm83_a4g` 复读原版与平移对照，预期五路时序失败。

05E-2 修改[指令时钟采样](scripts/prototype.h)，新增[阶段增量核验](scripts/phase_check.py)。复读 `python3 -m scripts.phase_check local/m04/witness-c0erg_l4 local/m04/witness-dby1un2_`，后者 `phase-ready.json` 为逐段结果；旧 `phase-results.json` 因截止过早废弃。

05E-1 新增[原版对照](scripts/original_check.py)，修改[等待识别](scripts/prior_wait.py)区分原版循环和展开版。私有 `local/m04/witness-e2lwazhu` 原版六路，复用 05D-4、6 对照。

05D-8 新增[交接诊断报告](reports/coverage/v0.5.0/05d-handoff.md)，修正[单路覆盖口径](scripts/cycle_check.py)，补[重入反例](tests/test_probe_input.py)，同步[设计](docs/reverse/tile-lifetime.md)及[索引](docs/README.md)。无新镜像。

05D-7 修改[驻留采样](scripts/prototype.h)，新增[污染检查](scripts/pollution_check.py)、[来源及掩码反例](tests/test_pollution.py)。私有六路 `local/m04/witness-1uw93zz7`，沿用 3C 镜像。

05D-6 新增[推进对照](scripts/advance_check.py)，修改[输入采样](scripts/prototype.h)、[按住反例](tests/test_probe_input.py)。私有 17 路次 `local/m04/witness-g_adh39u`，复用 04 与 3C 镜像。

05D-5 新增[逐写交接核验](scripts/cross_check.py)、[瞬态反例](tests/test_cross_check.py)，修改[回放入口](scripts/cycle_check.py)和[采样](scripts/prototype.h)。沿用 3C 镜像；私有六路 `local/m04/witness-53le8kdd`。

05D-4 复用 3C 镜像，修改[六路回放](scripts/cycle_check.py)、[边界检查](scripts/transfer_check.py)、[输入反例](tests/test_probe_input.py)。私有固定对照 `local/m04/witness-z0a9c27p`、按列对齐 `local/m04/witness-e4evtxow`。

05D-3C 新增[闭环入口](runtime/cycle_probe.asm)、[回放](scripts/cycle_check.py)，修改[恢复上界](scripts/ready_boundary.py)、[传输核验](scripts/transfer_check.py)及 3A/B 构建、分派、加载、采样。`roms/build/cycle-probe-a/prototype.gb` SHA-256 `33bf2c10b752c9257fb2015e75d58cb2b75f41c1ec5c6f705c01c4a2f56d6a31`；`local/m04/witness-zutqfxyz` 固定输入，`local/m04/witness-5cq0lkef` 语义对照。

05D-3B 新增[驻留入口](runtime/resident_probe.asm)、[有界核验](scripts/resident_check.py)，修改[加载](runtime/probe_group.asm)及 3A 分派、构建、链接与采样。`roms/build/resident-stop-b/prototype.gb` SHA-256 `47368808492073d31fbacafe228814768b21f03393e3b24df69d5061bea10f02`，`local/m04/witness-f4c9yg9d`，仅供首次释放前诊断。

05D-3A 新增[入口骨架](runtime/release_probe.asm)、[回放核验](scripts/bridge_check.py)、[反例](tests/test_bridge_check.py)，修改[分派](runtime/sample.asm)、[构建](scripts/prototype_build.py)、[链接](scripts/combined_resources.py)、[采样](scripts/prototype.h)。私有 `roms/build/release-bridge-a/prototype.gb` SHA-256 `47490ff5288de6ea42a52204cab0bdc07d2ff0efb6741e62fff12d9667dfde4d`，`local/m04/witness-rhovflnn` 双机东线，仅入口验证。

新增[释放点筛查](scripts/release_check.py)，修改[探针](scripts/prototype.h)记录绘框返回地址，私有六路基线 `local/m04/witness-0br5ud9a`，仅证明候选时序。

05C 对齐后六路私有轨迹 `local/m04/witness-587mp1ki`，由[逐写工具](scripts/transfer_check.py)复读；[脉冲移动测试](tests/test_probe_input.py)确保不合并、不改变采样位。原绝对帧失败仍保留。

新增[逐写核验](scripts/transfer_check.py)，修改[写回读探针](scripts/prototype.h)，私有 `local/m04/witness-eorykpk3`：DMG auto 缺第 25 次，未通过。

新增[首列探针](runtime/column_probe.asm)，修改 [Hook](runtime/sample.asm)、[跳槽](runtime/probe_group.asm)、[入口表](scripts/ready_boundary.py)、[流标签](scripts/event_stream.py)、[资源链接](scripts/combined_resources.py)与[构建选项](scripts/prototype_build.py)。私有 `roms/build/column-probe-a/prototype.gb` SHA-256 `15f4df4e37aeda992076c7c5cc659acb717e10a6e2fe14fec084c41d59dc0d73`，仅诊断，非驻留实现。

新增[高内存访问核对](scripts/scratch_check.py)，修改 [SameBoy 探针](scripts/prototype.h)，六路只读观察 `local/m04/witness-0yc2qly9`，仅供试验选址。

新增[回放输入边界测试](tests/test_probe_input.py)，防止纳入下一帧或采样标志。

新增[双机闭环读回](scripts/probe_check.py)，[执行探针](scripts/prototype.h) 可选记录入口、就绪、恢复；私有轨迹 `local/m04/witness-oz_fnst_`，见[时序与边界](docs/reverse/tile-lifetime.md#有界等待的起点)。

新增[诊断构建入口](runtime/probe.asm)及[加载恢复探针](runtime/probe_group.asm)，[构建器](scripts/prototype_build.py) `--keyed` 加 `--probe`。本地 `roms/build/bounded-probe-b/prototype.gb` SHA-256 `5671add174dd00e06ee476637ab2c61dc01a8deb49a5d787bc747b915c8f2953`，取代双写未验证的 bounded-probe-a，仅供诊断。

新增[入口释放核对](scripts/ready_boundary.py)：逐次匹配自然命中、中断状态和首列前槽位。

新增[ADR-005](docs/decisions/ADR-005-dialogue-timing.md)：有界等待、显示节奏与分阶段验收；旧零等待实验证据保留作对照。

新增[双限测试](tests/test_shadow.py)、[合流估算](scripts/packed_plan.py)与[读回测试](tests/test_packed_plan.py)，扩展联合排槽、退出预算与副本工具。

新增[负载分析](scripts/halt_load.py)、[隔离重放](scripts/shadow.py)和[副本执行](scripts/shadow.h)，调整冷启动跑具专用采样路径。见[副本实测](docs/reverse/tile-lifetime.md#等待状态副本实测)。

新增[批传输](runtime/batch_bench.asm)、[三行预取入口](runtime/triple_bench.asm)，扩展合成跑具的负载与批超支对照。

新增[时钟下界](scripts/clock_floor.py)、[分频边界测试](tests/test_clock_floor.py)，扩展入口探针与联合排槽模式 3。

新增[预留与继承求解](scripts/reserve_slots.py)、[合成测试](tests/test_reserve_slots.py)，联合排槽入口增加条件解模式。

新增[末行批写入口](runtime/row_bench.asm)，扩展合成跑具和[末行测量](scripts/deadline_cost.py)，见[实验范围](docs/reverse/tile-lifetime.md#末行批写实验)。

新增[联合排槽对照](scripts/joint_slots.py)及[释放顺序测试](tests/test_joint_slots.py)。

新增[首组成本](scripts/open_ceiling.py)、[连续引用](scripts/live_slots.py)、[返回成本](scripts/exit_cost.py)、[恢复来源](scripts/restore_source.py)与对应 tests/test_*.py。新增[合成跑具](scripts/tile_bench.py)、[读回](scripts/tile_bench.c)、[汇编入口](runtime/tile_bench.asm)、[单面展开](runtime/expand_tile.asm)，修改[编译入口](scripts/cold_boot.py)和[返回探针](scripts/prototype.h)。[证据与限制](docs/reverse/tile-lifetime.md#首组连续占用与返回)。

新增[相邻页固定槽筛查](scripts/fixed_carry.py)、[隔离测试](tests/test_fixed_carry.py)，修改[列末来源分析](scripts/column_pressure.py)以导出交集。私有 `local/m04/carry-h.json` 为[候选表](docs/reverse/tile-lifetime.md#相邻页固定槽候选)。

新增[跨页筛查](scripts/page_carry.py)与[临时引用测试](tests/test_page_carry.py)，复用逐拍轨迹，见[跨页提前量](docs/reverse/tile-lifetime.md#跨页提前量)。

新增[逐拍休眠筛查](scripts/tick_windows.py)与[边界测试](tests/test_tick_windows.py)，修改[探针](scripts/prototype.h)及[跨组分析](scripts/handoff.py)。私有 `local/m04/witness-_8h0_v_z/` 对应[逐拍窗口](docs/reverse/tile-lifetime.md#逐拍休眠窗口)。

修改[探针](scripts/prototype.h)，新增[后缀成本分析](scripts/deadline_cost.py)及[轮询测试](tests/test_deadline_cost.py)。私有 `local/m04/witness-_zqdw8xt/` 对应[串行预载反例](docs/reverse/tile-lifetime.md#首列前串行预载反例)。

新增[跨组窗口分析](scripts/handoff.py)、[排队边界测试](tests/test_handoff.py)，修改[只读探针](scripts/prototype.h)，私有 `local/m04/witness-1a6cq7b1/` 对应[释放窗口](docs/reverse/tile-lifetime.md#跨组释放窗口)。

修改[探针](scripts/prototype.h)和[容量分析](scripts/column_pressure.py)，新增[搬移与同值错源测试](tests/test_column_pressure.py)。私有 `local/m04/witness-qsf1oizl/` 记录[地图写入归属](docs/reverse/tile-lifetime.md#地图写入归属)。

新增[逐列容量对照](scripts/column_pressure.py)，私有六路快照 `local/m04/witness-hxcn2km4/`，见[口径及限制](docs/reverse/tile-lifetime.md#逐列容量对照)。

新增[首列前占用分析](scripts/slot_window.py)，修改[只读探针](scripts/prototype.h)；私有六路证据 `local/m04/witness-eh5vjcry/`，见[首列前窗口](docs/reverse/tile-lifetime.md#首列前窗口)。

### M04R-04

新增[查表入口](runtime/keyed.asm)、[GB 查表](runtime/wait_lookup.asm)、[分派验收](scripts/keyed_check.py)、[栈访问验证](scripts/stack_check.py)、[反例](tests/test_wait_lookup.py)，修改[采样回放](scripts/prototype_trace.py)与下列链接、探针、构建模块。私有 `roms/build/keyed-abi/`、`local/m04/witness-hgr80gq8/` 为[验收版本](docs/decisions/ADR-004-event-stream.md#gb-等待分派验收)，替代空分派作为下一阶段基线；`wait-keyed`、`keyed-stable` 因内部寄存器破坏废弃。

新增[双入口实验](runtime/dual.asm)、[断点对照](scripts/dual_compare.py)，修改[条件汇编](runtime/sample.asm)、[资源链接](scripts/combined_resources.py)、[构建器](scripts/prototype_build.py)。私有 `roms/build/dual-empty/`、`local/m04/witness-27hlf5jg/`，见[指纹及差异](docs/decisions/ADR-004-event-stream.md#双入口空分派对照)。

修改[只读采样](scripts/prototype.h)，新增[共享入口栈复验](scripts/dispatch_stack.py)。私有双机证据 `local/m04/witness-fbqulkvb/`，见[现场结果](docs/decisions/ADR-004-event-stream.md#共享入口栈实测)。

新增[六路入口审计](scripts/wait_routes.py)，修改[调用者入口重评](docs/decisions/ADR-004-event-stream.md#调用者入口重评)，只读原对照，尚未验证新路径自然执行。

<a id="m04-0202-修订候选"></a>
### M04R 修订证据

新增[执行记录](M04R-LOG.md)，承接原 M04-02.02 下的修订探索。按[工作包](TASKS.md#m04r)归属：来源、编译与资源为 01–03，入口探针为 04，时序与槽位测量为 05，旧样机对照供 08 使用。


新增[空调用基线汇编入口](runtime/wait_baseline.asm)、[稀疏链接核验](scripts/wait_baseline.py)、[布局与控制流测试](tests/test_wait_baseline.py)，修改[链接证据](docs/decisions/ADR-004-event-stream.md#空调用链接核验)。独立链接通过，未接入 ROM 构建；不含筛选和切库。

修改[空调用基线布局](docs/decisions/ADR-004-event-stream.md#空调用基线布局)，仅计算首次检查移位及无条件调用开销。

修改[等待现场基准](docs/decisions/ADR-004-event-stream.md#等待现场基准)，登记 B3 原版与压缩对照的指令边界及静态核验。

修改[等待键核验](scripts/prior_wait.py)及[守卫误选测试](tests/test_prior_wait.py)，记录[切库前筛选反例](docs/decisions/ADR-004-event-stream.md#切库前的筛选反例)。

修改[组合链接](scripts/combined_resources.py)和[重叠区间测试](tests/test_combined_resources.py)，登记[固定区容量反例](docs/decisions/ADR-004-event-stream.md#固定区容量反例)，未产生新镜像。

修改[等待分流的调用点边界](docs/decisions/ADR-004-event-stream.md#等待分流的调用点边界)，区分原版与压缩对照的开窗指令布局；仅静态复核。

新增[等待键及采样掩码](data/wait-keys.json)、[首绘前等待核验](scripts/prior_wait.py)、[双地图及精灵测试](tests/test_prior_wait.py)，修改[采集探针](scripts/prototype.h)。私有 `local/m04/witness-zk_ln9p7/` 对应[双机首绘前等待](docs/decisions/ADR-004-event-stream.md#首绘前的等待键)。

修改[等待探针](scripts/prototype.h)，新增[发布与返回相位分析](scripts/box_phase.py)、[扫描线边界测试](tests/test_box_phase.py)。私有 `local/m04/witness-50q12ogi/`、`local/m04/witness-zhxd5p17/` 对应[双机等待相位](docs/decisions/ADR-004-event-stream.md#等待发布与返回相位)。

新增[批量行填充](runtime/box.asm)、[写图及时序比较](scripts/box_compare.py)，修改[构建](scripts/prototype_build.py)、[组合链接](scripts/combined_resources.py)、[探针](scripts/prototype.h)、[采集](scripts/draw_cost.py)。私有 `roms/build/box-fill/prototype.gb` SHA256 `8d1631d031228e8b4b713c7f26ad911e307c9bd68cd0f4a46a1416c117e5e216`、`local/m04/witness-o0rjlyl2/` 仅作[拒绝合入的对照](docs/decisions/ADR-004-event-stream.md#批量行填充对照拒绝合入)。

新增[预载组键记录](data/preload-keys.json)、[组键与原版命令核验](scripts/preload_keys.py)、[冲突拒绝测试](tests/test_preload_keys.py)。私有 `local/m04/witness-r3xd1ti0/` 为[双机预载组键证据](docs/decisions/ADR-004-event-stream.md#预载组键证据)。

修改[全程框体探针](scripts/prototype.h)，新增[开窗与清空分析](scripts/box_cost.py)、[双轴回绕与预算测试](tests/test_box_cost.py)。私有 `local/m04/witness-zwnx0yni/` 为[提前开窗和写图顺序](docs/decisions/ADR-004-event-stream.md#提前开窗与框体写图)证据。

修改[可选地图及图案探针](scripts/prototype.h)，新增[组预载下限](scripts/group_preload.py)、[前缀及引用测试](tests/test_group_preload.py)。私有 `local/m04/witness-_ff6i4xo/` 为[双机组边界证据](docs/decisions/ADR-004-event-stream.md#预载下限与清空窗口)。

修改[可选中断与取字探针](scripts/prototype.h)，新增[逐行预算分析](scripts/line_cost.py)、[嵌套及连续中断测试](tests/test_line_cost.py)。私有 `local/m04/witness-m6trzink/` 为[双机首拍和整行反例](docs/decisions/ADR-004-event-stream.md#按行合并取字与宏仍缺首绘预载)。

修改[可选逐列探针](scripts/prototype.h)，新增[绘制成本核算](scripts/draw_cost.py)及[跨帧、轮询与组内去重测试](tests/test_draw_cost.py)。私有 `local/m04/witness-ujava17g/` 为[压缩对照六路计时](docs/decisions/ADR-004-event-stream.md#逐列替换的预算反例)。

修改[只读可选探针](scripts/prototype.h)，新增[入口时段分析](scripts/event_timing.py)与[取指反例](tests/test_event_timing.py)。私有 `local/m04/witness-mlizvpli/` 为[原版六路时序证据](docs/decisions/ADR-004-event-stream.md#取指到首绘的时间窗口)。

新增[空网关配置](runtime/empty_gateway.asm)，私有 `roms/build/gateway-cost/` 和 `local/m04/witness-6pgxzai2/` 供[固定成本隔离](docs/decisions/ADR-004-event-stream.md#单次索引和空网关对照)。

新增[直接索引配置](runtime/direct.asm)，修改[表生成](scripts/event_stream.py)、[查表](runtime/event_stream.asm)、[资源读回](scripts/combined_resources.py)、[构建](scripts/prototype_build.py)和[指令测试](tests/test_event_stream.py)。`roms/build/direct-probe/` 与 `local/m04/witness-v8iqwcmh/` 为直接索引失败对照。

新增[转发探针](runtime/forward.asm)、[双机复验](scripts/forward_witness.py)、[偏移反例](tests/test_forward_witness.py)，修改[断点](scripts/prototype.h)、[运行时](runtime/sample.asm)、[重链](scripts/combined_resources.py)及[构建开关](scripts/prototype_build.py)。私有 `roms/build/dispatch-probe/` 与 `local/m04/witness-cd0g_fl_/` 为[线性转发失败对照](docs/decisions/ADR-004-event-stream.md#查表转发反例)，不作候选。

新增[入口实测](scripts/event_keys.py)、[错键反例](tests/test_event_keys.py)，修改[独占构建](scripts/prototype_build.py)增加压缩对照。私有 `roms/build/compact-control/`（ROM、布局及指纹）、`local/m04/witness-{hl4o8yys,924xlarp,wgdnprc6,0mu7mgay}/` 依次为短句姓名与锚点、滚动、客栈、六路入口；前者短句与姓名分别留 15640、18540 帧 PNG。[指纹与复验](docs/decisions/ADR-004-event-stream.md#压缩对照和入口键)。

新增[组合入口](runtime/combined.asm)、[压缩样机读回](scripts/combined_resources.py)和[位面反例](tests/test_combined_resources.py)。修改[样机汇编](runtime/sample.asm)、[事件流汇编](runtime/event_stream.asm)、[资源生成](scripts/prototype_resources.py)与[包含路径](scripts/prototype_build.py)，保留原样机独立配置。详见[恢复源复核](docs/decisions/ADR-004-event-stream.md#共用恢复源)。

新增[ADR-004](docs/decisions/ADR-004-event-stream.md)、[查表汇编](runtime/event_stream.asm)、[离线链接与读回](scripts/event_stream.py)、[指令子集与拒绝测试](tests/test_event_stream.py)。修改[样机构建器](scripts/prototype_build.py)复用链接步骤，同步 D04、文档及决策索引。未合入游戏。

新增[原版绘制节拍转换](scripts/dialogue_ticks.py)和[坐标、截断与配对测试](tests/test_dialogue_ticks.py)。[复核命令与限制](docs/guides/dialogue-program.md#普通对白的接入边界)。

新增[逻辑组预排](scripts/dialogue_tiles.py)与[读回、缺字及超限测试](tests/test_dialogue_tiles.py)，修改[整句译文](data/ordinary-lines.json)与[滚动取证](docs/reverse/tile-lifetime.md#滚动)。仅静态预排，未分配物理槽。

新增[分段译文](data/ordinary-lines.json)、[编译器](scripts/dialogue_lines.py)及[反例](tests/test_dialogue_lines.py)。[旧稿](#m05-0301)仍作反例，非正式输入；新格式只用于主机编排。

新增[非地图来源检查](scripts/dialogue_origin.py)与[合成守卫测试](tests/test_dialogue_origin.py)，修改[编译边界](docs/guides/dialogue-program.md#普通对白的接入边界)，复用 [M05-02](#m05-02) 双机轨迹。未取代原地图校验。

## M05 · 普通对白批量接入验证

### M05-01

新增[首批术语表](data/glossary.json)（第 1 版 SHA-256 `6274cbeff30f85756281b70bacca8ab5b63baabcf570156986bfb20320bd7637`）与[普通对白译审基线](docs/guides/translation.md)，修改[文档索引](docs/README.md)。10 个 ID 唯一，8 条用词与 v0.4.0 样机对应字段一致、2 条与项目标题一致；主角模板与控制程序用例分别核对，非新对白译审结果。

### M05-02

新增[原版输入锁](data/ordinary-batch.json)、[触发清单](reports/coverage/v0.5.0/ordinary.jsonl)、[双机取证与差集](reports/coverage/v0.5.0/lock.md)，修改[总索引](docs/README.md)。私有原版轨迹 `local/batch-ga3t0zq3/{east,west,auto}-{dmg,sgb}/events.bin` 的六份摘要见取证报告。

### M05-03.01

新增[研究译稿与原槽序列](data/ordinary-draft.json)，仅用于 M04 回归，不是通过的词典或译稿。修改[编译边界](docs/guides/dialogue-program.md)、[总索引](docs/README.md)。离线排版效果 `local/m05-typeset-gdh41p_u/{story,npc}.png`，非 ROM 截图。

### M05-03.02

新增[来源、行数与字形预检及差异复核](reports/coverage/v0.5.0/preflight.md)，逐段需求见 [M05-03.01](#m05-0301)。修改[D01](CLAUDE.md#d01--数据与编译约束)和[台账](TASKS.md)。无可运行构建；[原批](#m05-02)只保留作回归反例。

## 后续登记格式

在对应里程碑下以任务 ID 作三级标题，沿用「变更｜类型｜产物与用途」三列。无独立产物时用一句「无独立产物，见[验收证据]」并链接实际记录。台账在任务行链接对应标题，例如 `[产物](ARTIFACTS.md#m01-03)`。
