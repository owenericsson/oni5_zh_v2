# 原版 ROM 地址与 MBC1 镜像

**结论：** 同一文件字节有两个逻辑地址，镜像不是额外空间。**状态：** 静态模型已验证，游戏实际选库待追踪。**范围：** 仅[登记的日版原版](../../data/original.json)。**最近验证：** v0.1.0 基线，M01-04，见[报告](../../reports/v0.1.0/M01-04.md)。

## 如何读表

[地址表](../../data/rom-addresses.csv)各列是十六进制，首尾均含。`logical_bank` 与 CPU 区间一起描述一次 ROM 读取；`physical_bank` 和文件区间描述同一批字节的位置。`selectors` 列用 `|` 分列能选中该逻辑 Bank 的五位值，空白表示固定窗口，无需选择。

依据 [Pan Docs · MBC1](https://raw.githubusercontent.com/gbdev/pandocs/master/src/MBC1.md)，先判断五位寄存器是否为零（零按一处理），再按原版容量取低四位。若反过来，会把 `$10` 错判为 Bank 1。逻辑 Bank 0 专指固定窗口，不是写零；固定窗口的镜像位于切换窗口，CPU 地址也随之改变。第二寄存器不参与本容量的 ROM 寻址。

从偏移反查时以物理 Bank 号为规范逻辑号，同时列出高位镜像。比较补丁重叠应按物理偏移；追踪调用现场仍须保留原逻辑地址。文件连续不保证 CPU 连续，跨界应按表拆段，不能假定程序自动换库。扩容后需重新验证映射，不复用本表。

## 查询

仓库根目录执行，输入十进制或带 `0x` 的十六进制。`--selector` 只接收已提取的五位值和切换窗口地址，不接受任意总线写入字节。命令纯计算，不读取 ROM，也不验证输入镜像身份。

```bash
python3 -m scripts.oni5 address --offset 0x3ffff
python3 -m scripts.oni5 address --logical 0x10 0x4000
python3 -m scripts.oni5 address --selector 0 0x4000
python3 -m scripts.oni5 address --table
```
