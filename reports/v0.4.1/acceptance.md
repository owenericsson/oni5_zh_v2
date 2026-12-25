# M04R-09 · v0.4.1 修订交付报告

2026-12-25 · **负责人已签收 v0.4.1**。01–09 已关闭，签收对象为 08 单写 L，不是双写实验版。保留 v0.4.0 与本次严格对照失败记录；M05 解锁，原批仅作回归。仅本地归档，不推送或发布。

## 对象与范围

| 对象 | 字节 | SHA-256 |
|---|---:|---|
| 只读日版，构建前后相同 | 262144 | `870f83f781c103925f206f35b71cdda6a0493e5b4c70d70b49cade145c35f127` |
| L、m04r09-a、m04r09-b，三者逐字节相同 | 524288 | `1c850e3ac25cebb1b8f9fd3401972fb3ecbd74d534aee6ede1796a90df331350` |

独立新目录、独立进程，均由指定原版和相同私有采集输入生成；非从 L 打补丁。前 256 KiB 有 208 字节变化，均在[构建器声明区](../../scripts/prototype_build.py)、容量及校验字段内。MBC1 类型及 RAM 容量字段不变。扩展 Bank 16 用 16207 字节，余 177 字节为 FF；Bank 17–31 等于改后 Bank 1–15。校验和、链接边界、原位原字节与未申报输出检查通过。

## 复现

macOS arm64，Python 3.14.8、Apple Clang 21.0.0、项目本地 rgbasm / rgblink 1.0.4、[SameBoy 1.0.2](../../data/cold-boot.json)。先准备[冷启动](../../docs/guides/m02-cold-boot.md)、[工具链](../../docs/decisions/ADR-003-prototype.md#空转发基线)、[字形及许可](../../docs/guides/glyph-sample.md)与[修订私有输入](../../ARTIFACTS.md#m04r-修订证据)。复跑换用两个未占用的构建名。

```sh
set -e
export ONI_PICK_A=local/m04 ONI_MAP_LY=1 ONI_GLYPH_TEST=l:1c850e3ac25cebb1b8f9fd3401972fb3ecbd74d534aee6ede1796a90df331350
shasum -a 256 roms/original/oni5_original.gb
for name in m04r09-a m04r09-b; do
  python3 -m scripts.prototype_build "$name" --keyed local/batch-ga3t0zq3 --probe local/m04/witness-z30hfre8 --draw-glyph
  cmp roms/build/draw-glyph-l/prototype.gb "roms/build/$name/prototype.gb"
done
cmp roms/build/m04r09-a/prototype.gb roms/build/m04r09-b/prototype.gb
shasum -a 256 roms/original/oni5_original.gb roms/build/m04r09-*/prototype.gb
unset ONI_MAP_LY ONI_GLYPH_TEST
python3 -m unittest discover -s tests
git diff --check
```

## 验收依据与例外

- 01–04：[原批](../coverage/v0.5.0/lock.md) 31 条、33 上下文、42 组；[入口与分派](../../docs/decisions/ADR-004-event-stream.md#gb-等待分派验收)六路 218 次识别、30818 次排除。
- 05–07：[实绘与复跑](../../docs/reverse/tile-lifetime.md#单组实绘06) 40629 帧揭示、73806 帧退出与重入，250 次确认；[语义表](../coverage/v0.5.0/semantics.csv)覆盖 158 次入口与后继、82 次姓名、484 次宏。双写未交付。
- 08：[综合回归及失败复现](../coverage/v0.5.0/regression.md)。前两格通过；历史双机五类已运行。负责人接受本版 DMG 随机分流及自然战后补证、已核实的动画和显示时序差异、SGB 客栈否等待多 142256 dots（超上限 1808）。严格断言仍失败，不改通用门槛。未将战后补证算作原输入完全相同。
- 09：复用与重建逐字节一致的 08 运行证据，不重复采集；224 项单测通过、无失败或跳过。审查[台账](../../TASKS.md)、[产物](../../ARTIFACTS.md#m04r-09)、[技术索引](../../docs/README.md)、回归、生命周期及[执行记录](../../M04R-LOG.md)相对链接目标文件。原版、重建目录和私有证据被忽略，无 ROM 或电池文件纳入索引。签收提交前仍须复查暂存内容。

未测或不主张：真机、全流程通关、未见批次、全局随机分布、全部旧档互通、双写安全余量、无私有输入的全新环境构建及正式 BPS 发布演练。签收后才执行本地提交、附注标签和指向核验；推送与发布另行授权。
