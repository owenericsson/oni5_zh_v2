# 8×8 中文样字验证

M04-01.01 选取 [Fusion Pixel 2026.11.10](https://github.com/TakWolf/fusion-pixel-font/releases/tag/2026.11.10) 等宽 8px 简中 BDF。原包来源、SHA-256、成员和五份许可路径见[配置](../../data/glyph-sample.json)。禁止借用旧汉化字库。方舟像素字体同版 BDF 最小 10px，缩放有丢笔风险；首轮自绘样字密集字连排粘连，未采用。

版权：Fusion Pixel Font © 2022 TakWolf，SIL OFL 1.1；随包 Boutique Bitmap 7×7、Galmuri、Miseki Bitmap 附 OFL，美咲字体许可允许修改、使用、复制与再分发，无担保。许可支持嵌入和子集化。发布时随字形带齐原包五份声明和版权，转换后的字体部分继续遵守 OFL，不单卖、不以原作者背书，衍生字体另起名。预览图为排版样张；本阶段不分发字体、ROM 或补丁。

```sh
mkdir -p local/m04
curl -fL "$(python3 -c 'from scripts.glyph_sample import SAMPLE,json; print(json.loads(SAMPLE.read_bytes())["source"])')" -o local/m04/fusion-2026.11.10.zip
python3 -m scripts.glyph_sample
```

生成器先查原包散列及许可成员，再按 BDF 左上角 `(x,7-y-h)` 放置点阵；固定每字符一格，拒绝越界、空字与样本撞形。离线检查 [160×144 原图](../../reports/v0.4.0/glyphs-1x.png)及[整数放大图](../../reports/v0.4.0/glyphs-8x.png)：左右黑白反色，底部单字格。19 字含 10 个汉字和 9 个标点，句号、顿号、逗号位置偏左下，省略号两格。密集字「琥、隐、继」笔画简化，须确认读感；不能从单色样张推定 DMG/SGB 游戏内可读、容量或时序合格。
