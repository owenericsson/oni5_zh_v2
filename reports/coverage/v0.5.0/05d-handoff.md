# M04R-05D｜普通对白交接与退出诊断

**判定：交接机制在本批诊断窗口通过；固定短按不等价。** 这不是 05E、正式中文显示或里程碑签收。SameBoy 冷启动，DMG/SGB × 东、西、自动。对照是 keyed-abi，不是未经修改的原版。运行时只接管上下两格诊断引用；不据此推断全部真实字形已经显示。见[生命周期设计](../../../docs/reverse/tile-lifetime.md)、[构建指纹与工具](../../../ARTIFACTS.md#m04r-05)。

## 结论与反例

|阶段|依据与适用范围|
|---|---|
|1–2 释放点|绘制返回并不代表旧格已清。首次 `$1BAE` 有 28 次过早；改按调用栈筛选，地图路径在清理后 `$1BD5` 接入，返回 `$1BD8`。|
|3A–C 机制|双机东线各 133 对入口；单状态遇续页提前命中失败，改用一个排队位。首组驻留各 50 列，随后三类实际出口各机 17/9/16 次。东线 42 次含一次重入，只有 41 个不同组。3C 占 16122 B，余 262 B。|
|4 六路|整段平移一段 A 的五路加一条不动路线，各机 42+42+25 次，三路并集各 42 个不同组。合计 218 次、排队 88 次、三类释放 88/48/82 次。加载与恢复分别最高 142216、156396 dots，非对原版的增量。|
|5 同帧|`13671:0 → 13699:0` 六路恢复末写至下一加载首写最小 3128 dots；双图间隙无借槽引用。|
|6 推进|另做保持按下沿、仅延长加速段的对照，22 次滚动、250 次手动退出关联、6 次自动返回一致。关联不证明内部消费。|
|7 污染|对齐六路 69472 次地图写，直接借槽 11064、滚动复制 1532；40 个 OAM 项含双高配对未见冲突；259136 次图案写无额外写或恢复差异。范围为驻留期指令级观测。|

固定输入不能按对齐结果签收。DMG 东西各 42 次完整但第 15 次确认关联已晚 40 帧，自动线第 24 次未闭环；SGB 东西第 28 次关联晚 40 帧、各缺末两次，自动线完整且关联一致。即 **3/6 路生命周期完整，1/6 路确认关联不变**。疑因按键释放早于后续加速采样，不据此认定吞键或已修复。

## 本地证据复核

在仓库根执行，需本地私有轨迹、构建及授权资源。下列命令复读证据，不重新冷启动；前三个实验镜像及闭环镜像指纹见产物索引。固定输入命令单列，预期非零。

```sh
python3 -m scripts.release_check local/m04/witness-0br5ud9a
python3 -m scripts.bridge_check local/m04/witness-rhovflnn
python3 -m scripts.resident_check local/m04/witness-f4c9yg9d
python3 -m scripts.cycle_check local/m04/witness-5cq0lkef
python3 -m scripts.cycle_check --full local/m04/witness-e4evtxow
python3 -m scripts.cycle_check --full --cross local/m04/witness-53le8kdd
python3 -m scripts.advance_check local/m04/witness-g_adh39u
python3 -m scripts.pollution_check local/m04/witness-1uw93zz7
ONI_PICK_A=local/m04 python3 -m unittest discover -s tests
```

反例：`python3 -m scripts.cycle_check --full local/m04/witness-z0a9c27p`，预期 DMG 自动、SGB 东西三路 missing transfer。错误中的 109 仅为完整路线小计，不是全部成功次数。

**交给 05E**：按 ADR-005 对原版分阶段计算最坏增量，分列固定、平移、延长三种输入，保留绝对帧和控制后继；检查非目标偏差，裁定短按风险。扫描线、中文首帧和逐字像素归 06。未覆盖窗口外动画、其他模块或真机。
