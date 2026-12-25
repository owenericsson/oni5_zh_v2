# M05-03 · 原批仅数据接入未通过

2026-12-24，基线 v0.4.0，未写 ROM。保留[输入锁](lock.md)作回归反例，不从中删难例；下次盲验不得复用。原有主机验证和定址样机仍可复现，不能替代通用接入。

## 已完成的离线工作

[研究译稿](../../../data/ordinary-draft.json)按锁定顺序覆盖 31 条、33 个触发。逐条用 `event_codec.decode` / `encode` 复核原字节，按原令牌顺序比对所有非字面量（含 16 个 hero、95 个宏引用、清屏、换行、等待、结束）。`next` 是返回游标，不是执行后继证明。静奈、常磐丸、弥生为暂译。`occurrence_renderings` 仅以出现顺序标识句内译文片段，不能当独立词义或共用宏表；55、57、68、74、85 在不同语境的片段不唯一。不能将助词等机械地译成该位置的字。未计入译审、编译或自然验证通过。

按[术语](../../../data/glossary.json)解析主角，再按等待分段、换行分行。42 段，最长 12 字。用 `glyph_index.compile_runs` 依锁定顺序送入每条展开文本（去控制），沿用样机 `dialogue-study` 与本地 `fusion12.zip`：187 个字形、3366 字节、缺字 0，字模 SHA-256 见研究译稿。每段各行分别用 `tile_plan.compose`，以完整 16 字节图案去重（含空图案）。`demand` 逐段列宽和图案数；10 段超过 56 个候选槽，峰值 EV-57-ROM135EA 为 75。仅为整段共存估算，非实测同屏上限，不代表有安全传输窗口或已分配。无可执行 ROM 空间计划。

## 可复查的首个拒绝点

在仓库根目录以原版执行（仅复核入口、原控制和宏位置，不调用 ROM 写入）：

```sh
python3 - <<'PY'
import json
from collections import Counter
from pathlib import Path
from scripts.dialogue_program import source_span, Record, layout
from scripts.event_codec import decode, encode, digest
d=json.loads(Path('data/ordinary-draft.json').read_text())
p=Path('data/ordinary-batch.json').read_bytes()
assert digest(p)==d['batch_sha256']
a=json.loads(p); b=Path('roms/original/oni5_original.gb').read_bytes()
assert digest(b)==a['original']
c=Counter()
for r,x in zip(d['records'],a['records'],strict=True):
    k=r['id']; s=x['offset']; e=r['next']; raw=b[s:e]; errors=[]
    assert k==x['record'] and digest(raw)==x['sha256']
    q=decode(raw[1:],87,s+1,k); assert encode(q,87)==raw[1:]
    assert [dict([t]) for t in q if t[0]!='glyph']==[t for t in r['tokens'] if isinstance(t,dict)]
    try: source_span(r,b)
    except ValueError as err: errors.append(str(err).split(': ')[-1])
    controls=tuple(t for t in q if t[0]=='control')
    try: layout(Record(k,s,e,controls,()),'琥金丸',{})
    except ValueError as err: errors.append(str(err).split(': ')[-1])
    assert errors and errors==r['issues'], k
    c.update(errors)
print(c)
PY
git diff --exit-code v0.4.0 -- scripts runtime
git status --short --untracked-files=all -- scripts runtime
```

- 29 条 `missing or ambiguous source`，首条 EV-57-ROM13395。现有 `inline_dialogue.source_span` 仅关联地图清单和独占根；不能把剧情读取证据伪装成地图事件。
- 独立将原控制送入 `dialogue_program.layout`，不带字面量也有 14 条 `third line without reset`，其中 12 条与上项重叠。仅两条通过入口的 EV-57-0E44、EV-57-0E6B 也被拒。拒绝发生在输入阶段，非实际烧录失败。
- [原样机](../../../runtime/sample.asm)按定址条件分流，扩充译文表不等于新记录能被 GB 执行。未加特例，未改脚本或核心。回开 M04，先补入口、排版与运行时通用分派，再用原批回归，最后独立锁定新批。未进入 M05-04、05。
