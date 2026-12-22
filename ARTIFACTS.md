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

## 后续登记格式

在对应里程碑下以任务 ID 作三级标题，沿用「变更｜类型｜产物与用途」三列。无独立产物时用一句「无独立产物，见[验收证据]」并链接实际记录。台账在任务行链接对应标题，例如 `[产物](ARTIFACTS.md#m01-03)`。
