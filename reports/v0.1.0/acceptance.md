# v0.1.0 · M01 原版与工程基线验收

**2026-12-22｜技术复现通过，负责人已确认签收并授权本地打标。** 交付原版身份记录、地址模型、主机工具和可复查的构建步骤。无中文改动，不发布 ROM、存档或补丁。未授权推送或公开发布。

复现基线提交 `bcf25aec2e3bae4dc799f206277231cc7e726f95`。签收提交仅更新报告、指南、索引和台账；本地附注标签 `v0.1.0` 应指向签收提交而非基线提交，可用 `git cat-file -t v0.1.0` 和 `git rev-parse 'v0.1.0^{commit}'` 复核。

## 逐项核对

| 任务 | 结果与证据 |
|---|---|
| M01-01 | 主分支 main，origin 路径为 `owenericsson/oni5_zh_v2.git`；[工程约定](../../CLAUDE.md)和[忽略规则](../../.gitignore)齐备。未测试远端写入。 |
| M01-02 | [日版身份](M01-02.md)与[指纹](../../data/original.json)一致，原件只读。独立输入通过容量、SHA-256、头部与全局校验。 |
| M01-03 | [命令回归](M01-03.md) 5/5，合成成功及缺文件、错指纹、同路径、目标已存在四种拒绝路径通过。 |
| M01-04 | [地址回归](M01-04.md) 6/6；全偏移和镜像往返、跨界与非法输入通过。重新导表与[登记表](../../data/rom-addresses.csv)无差异。 |
| M01-05 | [原工作树双构建](M01-05.md)及新增回归 4/4 通过。复核原工作树两份已登记私有输出。 |
| M01-06 | 另建空目录、独立 Git 索引，只提供只读日版作为私有输入。15/15 通过、0 失败、0 跳过。三次 `cmp` 均退出 0，构建后候选树不变。 |

## 指纹和复现环境

- macOS 27.2.1 arm64，Python 3.14.8 标准库，Git 2.51.0，Bash 3.2.57，shasum 6.02，系统 `cmp`、`diff`。同机隔离目录，非跨平台验证。
- 原版及两份独立输出均为 262144 字节，SHA-256 `870f83f781c103925f206f35b71cdda6a0493e5b4c70d70b49cade145c35f127`。地址表 SHA-256 `1533370822bfdc5d23a7ff6847aecf01007753ca389e6526c16b36a2d9487146`。
- 首次提交前用临时索引按清单导出 25 个文件，`git checkout-index` 导出前与独立仓库 `git init`、`git add` 后树 ID 均为 `ed832db407e25ddea1e6e5e8d5a79bb71b243b59`（签收文档更新前，非提交号）。用 `git ls-tree "$(git write-tree)" scripts tests data` 核对：`scripts` 为 `2f3cb8a323ed5ee4e66c584fdadcf417399b3fa4`，`tests` 为 `af271bb0d94864c4a753a049a1ba2c6745ef12a0`，`data` 为 `1063a03a2b71367d6b59393020eb1ac2fb71e01a`。附加采证时直接用 `:scripts` 查询索引目录失败，改查树对象成功。

## 独立复现方法

1. 签收后可用 `git clone --no-local --branch v0.1.0 <本地仓库> <新目录>` 获取同版源码，进入新目录。不得复制已有构建、缓存、旧项目或其 ROM。由持有人在 `roms/original/` 准备[指定输入](../../data/original.json)并设为只读。
2. 执行 `unset PYTHONPATH PYTHONHOME`、`export PYTHONNOUSERSITE=1`，逐条执行[无改动构建与复核](../../docs/guides/m01-build.md#无改动构建与复核)完整命令块。独立仓库内输出为 `roms/build/m01-05-a/oni5.gb` 与 `roms/build/m01-05-b/oni5.gb`。核对三份摘要和 `PASS baseline and Git isolation`。
3. 执行 `set -o pipefail`、`python3 -m scripts.oni5 address --table | diff -u data/rom-addresses.csv -`、`git diff --exit-code`、`git ls-files --others --exclude-standard`，均应无差异、无额外文件。

## 文档、产物与限制

- 按[产物索引](../../ARTIFACTS.md)逐项核对工具、数据、测试、报告及本地私有路径；[文档索引](../../docs/README.md)可定位指南与[地址模型](../../docs/reverse/rom-addresses.md)。指南的 `baseline` 与普通补丁入口分开，静态镜像结论未外推至运行时。相对文件链接已核对。
- 三份 ROM 与四个存档示例路径均命中忽略规则，私有索引匹配 0 项。未创建存档；临时复现工作树仅在被忽略的 `local/` 内，不纳入交付。
- 使用真实原版文件与合成测试，没有自然游戏场景；未运行模拟器、真机、存读档或通关测试，不证明玩法、汉化覆盖或跨平台兼容。冷启动与回放从 M02 开始。
