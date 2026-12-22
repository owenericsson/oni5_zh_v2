# M01 · 统一命令入口与无改动构建

**结论与状态：** v0.1.0 基线通过[命令验收 M01-03](../../reports/v0.1.0/M01-03.md)、[原版双构建 M01-05](../../reports/v0.1.0/M01-05.md)及[干净目录复现 M01-06](../../reports/v0.1.0/acceptance.md)。

项目只支持从仓库根目录运行 `python3 -m scripts.oni5 ...`。脚本仅使用 Python 3 标准库，不隐式安装依赖；解释器版本和测试命令由里程碑报告记录。源码 ROM 只读，输出必须是另一个、尚不存在的路径。

```bash
python3 -m unittest discover -s tests -p 'test_m01_03.py'
python3 -m scripts.oni5 verify-rom roms/original/oni5_original.gb
```

## 无改动构建与复核

准备[登记的原版](../../data/original.json)，在仓库根目录用 Bash 运行下列命令。第一次可直接使用示例标识；重跑时同时换成两个未用过的标识，不能清空或复用旧目录。标识限 1–64 个 ASCII 字母、数字、下划线或短横线，以字母或数字开头。

```bash
(
set -e
first=m01-05-a
second=m01-05-b
src=roms/original/oni5_original.gb
a=roms/build/$first/oni5.gb
b=roms/build/$second/oni5.gb
python3 -m unittest discover -s tests -p 'test_m01_*.py'
python3 -m scripts.oni5 verify-rom "$src"
python3 -m scripts.oni5 baseline "$first"
python3 -m scripts.oni5 baseline "$second"
python3 -m scripts.oni5 verify-rom "$a"
python3 -m scripts.oni5 verify-rom "$b"
cmp "$src" "$a"
cmp "$src" "$b"
cmp "$a" "$b"
shasum -a 256 "$src" "$a" "$b"
for f in "$src" "$a" "$b" local/check.sav check.sav check.srm check.state; do
  git check-ignore -v "$f"
done
tracked=$(git ls-files -- roms/original roms/build local '*.gb' '*.gbc' '*.sav' '*.srm' '*.s[0-9]*' '*.state*' '*.rtc')
test -z "$tracked" || { echo "$tracked"; exit 1; }
echo 'PASS baseline and Git isolation'
)
```

`baseline` 每次只读登记路径，先核对大小、SHA-256 和校验和，再独占创建目录。跳过补丁和扩容，与普通构建共用校验和重算、独占写入与回读；最后对照最初读取的字节检查原版和输出。若写入阶段失败，保留现场，用新标识重试。`verify-rom` 单独执行只检查容量和校验和，不替代身份验证。三个 `cmp` 应静默成功，三个摘要均应与登记值一致。存档路径仅用于匹配忽略规则，无需准备存档。Git 检查需在工作树内执行。

## 普通补丁构建

构建命令需要一个带 `schema_version: 1`、源 ROM SHA-256 和逐项 expected/replacement 字节的 manifest：

```bash
python3 -m scripts.oni5 build <source.gb> <manifest.json> <new-output.gb>
```

入口拒绝缺失输入、源指纹错误、源/目标相同、目标已存在、字节预期不匹配、重叠补丁及校验失败；失败时不修改源文件，也不留下目标文件。M01-03 的合成回归位于 `tests/test_m01_03.py`。
