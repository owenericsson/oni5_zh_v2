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

## 后续登记格式

在对应里程碑下以任务 ID 作三级标题，沿用「变更｜类型｜产物与用途」三列。无独立产物时用一句「无独立产物，见[验收证据]」并链接实际记录。台账在任务行链接对应标题，例如 `[产物](ARTIFACTS.md#m01-03)`。
