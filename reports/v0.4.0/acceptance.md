# v0.4.0 · 中文编译器与资源验证样机

2026-12-24 · **技术复核通过，负责人确认签收并授权本地归档。** 前置版本 v0.3.0，提交 `d95ec5d28672130b5827b14f35c2a93115ba1077`。本次交付可重建的代表场景样机和验证工具，不是全游戏汉化补丁。M05 可在新触发点验证普通对白；不能直接批量复用样机地址。

## 验收范围

|任务|证据与结论|
|---|---|
|M04-01.01–02|[读感决定](../../docs/decisions/ADR-001-font-layout.md)选原生 12×12、步进 12、行高 16。8×8 只作比较。[索引](../../docs/guides/glyph-index.md)去重、定位缺字，字形 ID 不绑定显存。|
|M04-02.01–04|[原位](../../docs/guides/inline-dialogue.md)等长 17 字节；[主机读回](../../docs/guides/dialogue-program.md)覆盖姓名、三宏、分页等待、两条重定位及后继。超宽、未知宏、缺字故障按 ID 拒绝。非通用 GB 重定位验收。|
|M04-03.01–04|[原版自然路线](../../docs/reverse/tile-lifetime.md)核对短句与姓名、滚动五行共存、连续事件和选择。商店独占模型差 18/26 槽，是容量压力证据，不是实际译文缺口。|
|M04-04.01–04|[主机规划及合成边界](../../docs/guides/tile-plan.md)：重复图案 82→26，恰好容纳、少一槽、旧行未释放、增量替换和动画冲突有正负对照。|
|M04-05.01–04|[固定区、扩展区及转发](../../docs/decisions/ADR-003-prototype.md#空转发基线)检查原位字节、镜像、重叠、栈与 Bank。空转发和实际绘制分开验，标题及短句重入另有自然回放。|
|M04-06.01–03|[最终双机回归](../../docs/decisions/ADR-003-prototype.md#客栈整合回归)：短句、姓名、滚动、选择与连续事件按下表验收。|
|M04-06.04|[样机取舍与重新评估](../../docs/decisions/ADR-003-prototype.md#样机取舍与重新评估)、[D01–D04](../../CLAUDE.md)、[产物](../../ARTIFACTS.md#m04-0604)及本报告均已签收。|

## 自然回放与复核

以下是 06.03 的 `pick-f` 冷启动结果。06.04 从只读原版两次重建，两份输出与该候选逐字节相同，因而沿用其自然回放证据，未把它计作两轮新回放。06.04 重新执行 **120 项测试，0 失败、0 跳过**，含首版私有失败对照。

|检查|DMG-B|SGB NTSC|
|---|---:|---:|
|指定路线锚点 / 事件对 / 末尾存档|37 / 40 / 一致|37 / 40 / 一致|
|标题第 1200 帧|2/2|2/2|
|滚动 / 短句 / 姓名（帧对）|1113 / 522 / 321|1113 / 522 / 321|
|客栈是 / 否（帧对）|898 / 598|900 / 601|

两处对白锚点由连续回放单独验证。中文区按预期字模与阶段核对，其他区域对原版。客栈共 2997 帧对，覆盖光标、后继、余额、物品、关闭归还和存档。早期 `pick-a` 首显与恢复失败，后续 `pick-recheck1` 仍有 SGB 姓名及锚点异常；两者均不交付。最终版未复现这些异常。

## 输入、产物与重建

macOS arm64，Python 3.14.8，Apple Clang 21.0.0，rgbasm / rgblink 1.0.4，SameBoy 1.0.2。按[冷启动准备](../../docs/guides/m02-cold-boot.md)、[工具包校验](../../docs/decisions/ADR-003-prototype.md#空转发基线)和[字形配置](../../data/glyph-sample.json)准备本地资源。Fusion Pixel 2026.11.10 的[许可与署名](../../docs/guides/glyph-sample.md)须随将来字体分发另核；本次不发布字体、ROM 或 BPS。

|对象|SHA-256|
|---|---|
|只读原版 256 KiB|`870f83f781c103925f206f35b71cdda6a0493e5b4c70d70b49cade145c35f127`|
|样机 512 KiB，pick-f / m04-review-a / m04-review-b|`63afe8ccc5d482c98bd95cf62a5590920f7d938975f3388a2319c6e84c73e358`|
|工具及运行时（42 文件）|`c34b5d49369994d53f95b6c28c660f7a637596f410e8d5b1a36a0e332f86247a`|
|数据及测试（52 文件）|`b49e310bc92ad407a24817424dab361a3878efa45308764211fea07333940ee6`|
|[原尺寸样张](glyphs-1x.png)|`4abf56c7a4c51087e5df5b6a5553e20705e4083175ac588217e3acf57af31772`|
|[放大样张](glyphs-8x.png)|`8cac530a5313fc67165df2957a86e44c1c89580c7216c03c2280dc37ea60ab4d`|

联合摘要按相对路径排序，拼接每项 UTF-8 路径、零字节、文件 SHA-256 原始 32 字节，再取 SHA-256。工具组取 `scripts/*.{py,c,h}` 和 `runtime/*.asm`；数据组取 `data/*.json` 与 `tests/*.{json,py}`，均不递归。

在项目根目录执行，每次替换为两个不存在的构建名。本地私有负对照缺失时不能把跳过算作通过。末三条为完整重采方式。

```sh
set -e
a=m04-repro-a; b=m04-repro-b
python3 -m scripts.prototype_build --sample "$a"
python3 -m scripts.prototype_build --sample "$b"
image="roms/build/$a/prototype.gb"
cmp "$image" "roms/build/$b/prototype.gb"
shasum -a 256 "$image"
ONI_PICK_A=local/m04 python3 -m unittest discover -s tests
python3 -m scripts.short_witness "$image" --hero --choice
python3 -m scripts.choice_witness "$image"
python3 -m scripts.scroll_witness "$image"
```

## 审查与未测范围

- 核对构建边界、冷启动差异和 ADR：扩容读取限样机模式，原版仍按 256 KiB 加载。核查 M04 产物与本地文件链接，补登记客栈分支接口、夹具、测试和说明。原版、构建镜像、私有采样受忽略规则保护，未列入交付文件。
- 仅模拟器和指定输入，不代表真机、任意操作节奏、所有商店、战斗、旧玩家存档或通关。标题比较验证保真，不代表标题汉化。全游戏覆盖分母不变。
- 普通行返回点迁移，原探针不能直接证明 33 次返回等时。178 次取字入口中，第 1628、12689 帧各一次 LY 相差一条扫描线，已测像素、事件和存档未见对应偏差。扩展共享菜单前补足观测；不得放宽首显标准。
- 负责人签收前不创建签收提交或本地附注标签；推送与发布另行授权。
