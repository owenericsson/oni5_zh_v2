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

## 后续登记格式

在对应里程碑下以任务 ID 作三级标题，沿用「变更｜类型｜产物与用途」三列。无独立产物时用一句「无独立产物，见[验收证据]」并链接实际记录。台账在任务行链接对应标题，例如 `[产物](ARTIFACTS.md#m01-03)`。
