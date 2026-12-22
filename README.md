# ONI 5：隐忍的继承者 · 简体中文汉化

本项目以日版 Game Boy 原版为基础，目标是制作一份可直接应用到原版的简体中文 BPS 补丁，保留原有玩法、日版电池存档兼容性和 Super Game Boy（SGB）特性。

**当前还没有可玩的中文版，也没有可供安装的汉化补丁。** 已签收的 [v0.1.0](reports/v0.1.0/acceptance.md) 是工程基线：可以核对原版身份、查询 ROM 地址，并构建与原版逐字节一致的副本。副本仍为日文。

下一阶段将验证 Game Boy（DMG）和 SGB 冷启动并建立自动回放。各阶段进度见[任务台账](TASKS.md#进度看板)。工程验收率不代表游戏文本翻译率。

## 快速开始

以下命令在仓库根目录执行。工具只使用 Python 标准库；已验证环境为 macOS arm64、Python 3.14.8。完整复现步骤见[构建指南](docs/guides/m01-build.md)。

### 不需要 ROM：运行测试、查询地址

```bash
python3 -m unittest discover -s tests -p 'test_m01_*.py'
python3 -m scripts.oni5 address --offset 0x4000
```

地址查询会同时列出规范地址和镜像地址。两者指向同一处数据，详见[原版 ROM 地址与 MBC1 镜像](docs/reverse/rom-addresses.md)。

### 使用自己的日版原版：验证并构建副本

目前只支持以下[日版修订](data/original.json)：

| 项目 | 要求 |
|---|---|
| 标题与修订 | `ONI 5`，日本，修订 `00` |
| 文件大小 | 262,144 字节（256 KiB） |
| SHA-256 | `870f83f781c103925f206f35b71cdda6a0493e5b4c70d70b49cade145c35f127` |

自行创建 `roms/original/`，将有权使用的原版副本放在 `roms/original/oni5_original.gb`，并设为只读。不要使用改版或已打补丁的镜像。

```bash
python3 -m scripts.oni5 verify-rom roms/original/oni5_original.gb
python3 -m scripts.oni5 baseline first-check
```

`verify-rom` 检查容量与校验和并打印 SHA-256；`baseline` 还会核对登记指纹。成功后，副本位于 `roms/build/first-check/oni5.gb`。再次运行时请换一个未使用的构建标识，已有目录不会被覆盖。

## 仓库导航

| 入口 | 内容 |
|---|---|
| [工程约定](CLAUDE.md) · [任务台账](TASKS.md) · [产物索引](ARTIFACTS.md) | 开发规则、验收进度和每项任务的交付文件 |
| [技术文档](docs/README.md) | 构建指南、逆向分析和技术决策 |
| [data/](data/) | 原版指纹与机器可读的地址表 |
| [scripts/](scripts/) · [tests/](tests/) | 命令入口、构建工具与自动化测试 |
| [reports/](reports/) | 各里程碑的验收证据和未测范围 |

## 版权与文件边界

原游戏及相关素材的权利归各自权利人所有。本仓库不提供游戏 ROM、存档或下载来源。原版、构建副本与本地测试资料仅供本地验证，请勿提交到 Git 或附在问题报告中。
