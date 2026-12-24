# 12×12 字形索引 · M04-01.02

[视觉基线与字体授权](../decisions/ADR-001-font-layout.md) · [编译入口](../../scripts/glyph_index.py) · [离线回归](../../tests/test_glyph_index.py)

输入是已展开的纯显示文本片段列表，`id` 为唯一来源标识，`text` 非空。仅取所列文字，不处理宏、等待、分页或语义占位符。当前例子是合成样本，不是正式译文。空白排版指令应由上层处理，不把空图案当成可见字形。

同一构建内按 Unicode 码点排序，重复字符只占一项，不把长得像的不同码点合并。`glyphs[id]` 返回字符，`runs[记录ID]` 是字形 ID 序列。调换输入记录不改变编号；增删字符可能改变编号，因此索引、点阵和引用必须配套重建。记录 ID 仍独立稳定。

`font.bin` 每项从 `id × 18` 开始，12 行每行 12 位，左像素为高位、两行连续打包为 3 字节，无行补齐。索引记录原包和字形流 SHA-256，预览从打包结果反解，按 ID 从左至右、从上至下。此格式仅供主机侧资源实验，不是 GB 2bpp Tile，不分配 VRAM，不决定脚本编码或 ROM 地址。字体子集仅留本地，分发前须按 ADR-001 附齐声明。

## 复验

按 ADR-001 准备 12px 原包，无需游戏画面。输出目录必须是 `local/m04/` 下的新名字；重复执行需更换名称。只有成功退出才能使用产物。

```sh
python3 -m scripts.glyph_index tests/glyph-records.json index01
python3 -m scripts.glyph_index tests/glyph-records.json index02
for f in index.json font.bin preview.png; do cmp local/m04/index01/$f local/m04/index02/$f || exit 1; done
python3 -m unittest discover -s tests
# 故意缺字：预期退出 1，仅生成 missing.json
python3 -m scripts.glyph_index tests/glyph-missing.json reject01
```

2026-12-23，Python 3.14.8：3 段共 31 次引用，25 项，450 字节（不含索引），两次输出逐字节相同；字模 SHA-256 `066a7f4c327621302ed98f91f23f1ec667c60a027ecfbecb1c19044d2c35a986`，反解 25 项逐行等于输入点阵。负例 U+10FFFF 同时报 `negative.first` 第 2 位和 `negative.second` 第 1 位，位置按 Unicode 码点从 1 计；没有半成品字库。82 项回归通过，其中合成 300 码点得到 0–299，无 8 位截断。不能由此推断能同时在显存放置 300 项。
