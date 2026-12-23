# 文本清单 v1：一份译文，分支分别验证

按 D01 把内容与调用者分开。先看[合成例](../../tests/catalog.json)：首谈和重谈都引用同一条逻辑记录。若只找到首谈证据，重谈仍是 `pending`，不可复制通过状态。相同字节也不强制共用译文，说话人或语义不同可拆记录。

## 如何录入

1. 在[正式清单](../../data/catalog.json)维护 `version: 1`、`scope: original` 及[登记原版](../../data/original.json)的 `rom_sha256`。只记引用，不提交原文转储。四张表的 ID 分别为 `R` 记录、`E` 触发、`T` 术语、`M` 宏，加六位十进制序号。新项取该类历史未用号；排序、改译、移动地址不改 ID，退役号不复用。跨版本身份延续靠版本审查，校验器只查单份清单。
2. `terms` 登记 `meaning` 和 `zh`；`macros` 登记 `meaning` 和不重名的有序 `parameters`。记录中的 `terms` 为术语 ID 列表，`macros` 为有序调用（`id` 和对应数量的字符串 `args`）。`controls` 按次序登记控制符名称。没有引用时写空数组。这里不推断编码或参数字节。
3. `records` 登记 `source`（`inline` 内嵌、`pointer` 指针所指内容、`table` 表项、`graphic` 图形）、`location` 和上述三组引用。`review` 为 `pending` 时 `zh` 为 null，`draft` 或 `approved` 时必须有非空译文。允许静态记录暂时没有触发点，不能据此认定不可达。
4. `triggers` 每个调用上下文一行。`record` 指向记录，`entry` 描述入口而不是正文；填写区域 `region`、类型 `kind`、分支 `condition` 和 `speaker`（无人物可明确写 `system`）。`compiled` 是布尔值；`verification` 为 `pending` 时 `evidence` 为 null，`failed`、`synthetic` 或 `natural` 时写证据索引。后两种通过状态要求已审定且该分支已编译。证据真实性须另行复核，合成通过不等于自然通过。
5. `entry` 和 `location` 都用整数 `offset`（从文件头起算）、`bank`（逻辑 Bank）、`cpu`、`length`（字节）。沿用[原版地址换算](../../scripts/rom_address.py)，允许真实镜像映射；单段长度必须为正且不得跨 Bank。地址未证实的候选留在调查清单，不能填假地址凑数。

## 如何检查

在仓库根目录运行 `python3 -m scripts.oni5 catalog`。检查正式表；加 `--fixture` 只读合成表。两者不能混用范围。未知字段、缺字段、重复键或 ID、失效引用及地址不符均返回非零，按报错表名、行号或 ID 修正后再跑。表为空也可以通过结构检查，**不是全游戏零条文本**。详见[测试结果](../../reports/v0.3.0/M03-01.md)。
