# M02-01 · 原版冷启动与标题判定

已在 macOS arm64、Python 3.14.8、Apple Clang 21.0.0 验证。仅为原版标题观察基线，不是整套回放器或硬件认证。核心、固件、原版绑定和整帧指纹见[锁定配置](../../data/cold-boot.json)，实测见[验收报告](../../reports/v0.2.0/M02-01.md)。

## 准备与复跑

在仓库根目录按 [M01 指南](m01-build.md)准备只读原版。需要 Python 3.14、Clang 和初次获取依赖用的 curl。只从 [SameBoy 1.0.2 官方发行](https://github.com/LIJI32/SameBoy/releases/tag/v1.0.2)取源码及开源替代启动程序，不需要任天堂 BIOS、旧工程或桌面模拟器。仅首次在空缓存执行：

```bash
mkdir -p local/m02
curl -fLsS https://codeload.github.com/LIJI32/SameBoy/tar.gz/refs/tags/v1.0.2 -o local/m02/source.tgz
curl -fLsS https://github.com/LIJI32/SameBoy/releases/download/v1.0.2/sameboy_winsdl_v1.0.2.zip -o local/m02/release.zip
```

随后可离线执行：

```bash
python3 -m scripts.oni5 cold-boot
```

预期 `PASS 4/4`。每次只在 `local/m02/title-*/` 新建私有证据目录，保存每次运行的 PNG 与诊断。归档不匹配时不要更新期望值绕过检查；核对版本和官方 [SHA2-256SUMS](https://github.com/LIJI32/SameBoy/releases/download/v1.0.2/SHA2-256SUMS)，源码包重新打包也需复核。工具不会下载或安装依赖。只编译经校验的 Core 源码（`-std=gnu11 -O2 -DGB_INTERNAL` 和版本宏）；从 ZIP 仅读两个 256 字节的启动程序，不执行包内 Windows 程序。

## 运行约定

- [Python 驱动](../../scripts/cold_boot.py)在内存中校验输入和归档，临时编译[无界面运行器](../../scripts/cold_boot.c)。每个机型启动两次，全新进程和工作目录，随机种子 1。启动程序和 ROM 通过标准输入交付，无 ROM 路径、旧缓存、补丁、即时存档或跳过开机。编译限 120 秒，单例限 30 秒；墙钟只用于超时保护。
- `GB_MODEL_DMG_B` 和 `GB_MODEL_SGB_NTSC`，后者启用 SGB 宿主模拟而非 NO_SFC；`GB_BORDER_SGB`、关闭色彩校正和按键抖动，不接音频输出。保留机型默认时钟。帧 0 是首次运行前，输入在第 n 次 `GB_run_frame` 前设置并保持到返回，返回后采样第 n 帧（n 从 1 开始）。本任务每帧键掩码为 0。核心按 VBlank 推进且不跳帧，不用墙钟 60 Hz 近似，也不认为两种模式同帧号必然同进度。
- **存档隔离**：本用例只用核心新建的卡带 RAM，不自动读取相邻存档，不导出电池 RAM。后续有档用例必须保留只读母本、记录指纹，按用例在 `local/` 另建独立副本，加载副本数据，写回只允许指向测试目录的新文件，结束复核母本。当前命令不提供有档入口。
- **判定**：整帧自顶向下、逐行 RGBX（每像素 R/G/B/0，arm64 小端），不以 PNG 容器或边框出现作判据。DMG 160×144；SGB 256×224，中心游戏区从 (48,40) 起 160×144。最初人工核对标题、菜单和版权行，后续比对第 1200 帧全屏 SHA-256；这是采样点，不是首个可见标题帧。尺寸不符、摘要变化、未知核心日志均失败。仅允许报告列出的 SGB 已知诊断；核心日志走 stderr，不能混入原始像素流。
- 核心、启动程序、时基或像素格式变更时重验双机型，保留旧证据，不直接以新输出改写基准。当前不承诺其他编译器或架构产生相同输出。
