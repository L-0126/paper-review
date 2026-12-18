# paper-review · 中文文献综述精读

**这篇论文能支持综述里的哪句话？** 把论文和综述问题一起交给 AI，得到一份带出处的中文 Markdown 笔记。先看关键对照和引用边界，再按需查看方法、图表、可改写句和 20 项自检。

[看完整笔记](examples/qd-detr.md) · [安装](#安装) · [使用示例](#使用示例) · [复现校验](#复现校验) · [常见问题](#常见问题) · [版本记录](CHANGELOG.md)

## 实际效果

> **提问**：引入动态锚点后，能不能写“高光检测的各项指标均有提升”？

**不能。** 在 QVHighlights 验证集上，最高分片段的命中率升了，但反映整体排序的 mAP 略降。表内两行的配置只差一个组件：动态锚点（DAM）。

| QD-DETR 配置 | 时刻检索 R1@0.7 | 高光检测 mAP | 高光检测 HIT@1 |
|---|---:|---:|---:|
| (i) 不加 DAM | 42.39 | **39.21** | 62.76 |
| (j) 加入 DAM | **46.66** | 39.13 | **63.03** |

原文数据：[Moon 等，PDF 第 7 页，Table 4](https://openaccess.thecvf.com/content/CVPR2023/papers/Moon_Query-Dependent_Video_Representation_for_Moment_Retrieval_and_Highlight_Detection_CVPR_2023_paper.pdf#page=7)。两行均启用交叉注意力、负配对训练和显著性标记。高光判定阈值为 ≥ Very Good；数值是 5 次运行的均值，粗体标出两行中较高的值。

**可写入综述的转述**：在 QVHighlights 验证集上，QD-DETR 在配置 (i) 的基础上加入动态锚点后，高光检测的 HIT@1 从 62.76 升至 63.03，而 mAP 从 39.21 降至 39.13。

**AI评价**：可以报告均值的变化方向。表中没有给出这组差值的显著性检验，不能断言变化显著，也不能断言没有差异。

[查看这篇论文的完整示例 →](examples/qd-detr.md) 包含 0–10 节、5 幅图和 5 张表的索引、3 句综述转述及全部 20 项自检。其中两项保留空框：只核对所给 PDF，未从文件名或下载页补填出版年份、卷期等信息。

## 安装

这是给 AI 客户端使用的 **Skill**，不是独立的论文生成器。阅读标题、摘要或粘贴的正文不需要安装 Python。想在本机核对 PDF 数值，再看[复现校验](#复现校验)。

### 1. 获取文件

在 GitHub 选择 **Code → Download ZIP** 并解压，或用 Git：

```sh
git clone https://github.com/L-0126/paper-review.git
cd paper-review
```

进入能同时看到 `README.md` 和 `paper-review/` 的目录。**只安装内层的 [paper-review/](paper-review/) 文件夹**，不要复制整个仓库，也不要只取 `SKILL.md`。

### 2. 复制到客户端的技能目录

`~` 代表用户主目录。可以按下表手动复制，也可以用后面的命令。

| 客户端 | 安装后的入口文件 | 如何选中 |
|---|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | `~/.agents/skills/paper-review/SKILL.md` | 输入 `$paper-review` |
| [Antigravity App / CLI](https://antigravity.google/docs/skills/) | 同上，可共用一份 | 在技能菜单选择 `paper-review` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/paper-review/SKILL.md` | 输入 `/paper-review` |

使用 T3 Code 时，先看当前本地提供方是否已识别该技能，再在输入框键入 `$paper` 查找。若已经有共享链接或同名技能，先确认来源，不要重复安装或直接覆盖。

<details>
<summary><strong>Windows · PowerShell</strong>（点击展开）</summary>

在仓库根目录运行。仅安装到 Claude Code 时，将 `.agents/skills` 改成 `.claude/skills`。

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $root = Join-Path $HOME '.agents/skills'
    if (-not (Test-Path -LiteralPath './paper-review/SKILL.md' -PathType Leaf)) {
        throw '请先进入含 README.md 的仓库根目录。'
    }
    [IO.Directory]::CreateDirectory($root) | Out-Null
    if (Get-ChildItem -LiteralPath $root -Force | Where-Object Name -eq 'paper-review') {
        throw '已存在 paper-review，未覆盖。'
    }
    Copy-Item -LiteralPath './paper-review' -Destination $root -Recurse
    Get-Item -LiteralPath (Join-Path $root 'paper-review/SKILL.md')
}
```

</details>

<details>
<summary><strong>macOS / Linux · 终端</strong>（点击展开）</summary>

在仓库根目录运行。仅安装到 Claude Code 时，将 `.agents/skills` 改成 `.claude/skills`。

```sh
(
    set -eu
    dest="$HOME/.agents/skills/paper-review"
    if [ ! -f ./paper-review/SKILL.md ]; then
        echo "请先进入含 README.md 的仓库根目录。" >&2
        exit 1
    fi
    if [ -e "$dest" ] || [ -L "$dest" ]; then
        echo "已存在 paper-review，未覆盖。" >&2
        exit 1
    fi
    mkdir -p "$(dirname "$dest")"
    cp -R ./paper-review "$dest"
    ls "$dest/SKILL.md"
)
```

</details>

### 3. 确认安装成功

新建对话，选中 `paper-review`，发送下面的**虚构标题**。无需 PDF 或其他 Skill。

```text
$paper-review 我只提供标题《查询文本与视频高光检测》。
综述方向：文本对视频检索的影响。请注明仅有标题时能判断什么。
```

应看到第 0 节速览表和第 10 节的 20 项自检。作者、样本量和实验结果没有依据，应保留缺口，不能根据题名编出结论。

## 使用示例

以下按 Codex 写法展示。其他客户端先选中同名技能，再输入后面的内容。**请附上材料并给出综述问题**。缺少方向时，主题关联会标为“无法判断”。技能不负责找论文、全文翻译、模拟同行评审或联网补齐书目。

### 精读一篇 PDF

附上 [QD-DETR 原文](https://openaccess.thecvf.com/content/CVPR2023/papers/Moon_Query-Dependent_Video_Representation_for_Moment_Retrieval_and_Highlight_Detection_CVPR_2023_paper.pdf)，可以直接这样问：

```text
$paper-review 我的综述关注视频时刻检索和高光检测的评价指标。
请精读附件，重点比较 Table 4 的 (i) 和 (j)。保留对照条件和原值，
区分作者结论与 AI 评价，给出能写进综述的句子和不能据此推出的结论。
```

读结果时，先看第 0 节能否支撑你的论点，再去第 5 节核数字、第 7 节找图表、第 10 节查缺口。

### 只拿到综述论文的摘要

```text
$paper-review 综述方向：视频理解的评价方法。下方只有一篇综述的摘要。
请区分作者汇总的已有研究和作者自己做的评测。若摘要没写检索范围、
纳入标准或筛选数量，请说明材料不足，不要反推全文。
（在这里粘贴摘要）
```

理论、综述和案例论文沿用相同章节，但分别关注推导前提、文献筛选和案例边界，不强行填写实验步骤。

### 比较多篇论文

```text
$paper-review 请对两份附件逐篇保留 0–10 节和 20 项自检，另给证据矩阵。
我的问题是：哪些训练设计与高光检测 mAP 的改善有关？
标出每篇改变了什么、对照是什么，哪些结果不能直接比较。
```

**证据矩阵节选**：两篇都在 QVHighlights 验证集上报告高光检测 mAP（≥ Very Good），但改变的因素不同。

| 论文与定位 | 篇内对照 | 原文 mAP | 引用边界（AI评价） |
|---|---|---:|---|
| [Moment-DETR，PDF 第 9 页，Table 4](https://proceedings.neurips.cc/paper_files/paper/2021/file/62e0973455fd26eb03e91d5741a4a3bb-Paper.pdf#page=9) | 从头训练，其他损失不变，无 → 有显著性损失 | 17.84 → 35.65 | 比较的是损失项，不是是否输入文本 |
| [QD-DETR，PDF 第 7 页，Table 4](https://openaccess.thecvf.com/content/CVPR2023/papers/Moon_Query-Dependent_Video_Representation_for_Moment_Retrieval_and_Highlight_Detection_CVPR_2023_paper.pdf#page=7) | 在交叉注意力基础上加入负配对，(b) → (g) | 37.14 → 38.64 | 比较的是配对训练，不能用两篇的增幅给组件排名 |

## 复现校验

**无需调用模型。** 下列命令检查仓库里的示例笔记，不会从 PDF 自动撰写综述。请在仓库根目录运行；输出文件必须是新路径。

### 只检查结构

安装 Python 3.11 后即可运行，无需第三方库。若系统命令是 `python3`，相应替换 `python`。

```sh
python -I -X utf8 paper-review/scripts/finish_notes.py examples/qd-detr.md --output work/structure.md
```

预期输出 `Sections: 11; checklist: 20; open: 2`。`open: 2` 表示元数据、参考文献这两项有明确缺口，不是少了两项检查。

### 用原始 PDF 核对数字

1. 下载[示例使用的 CVF 版 PDF](https://openaccess.thecvf.com/content/CVPR2023/papers/Moon_Query-Dependent_Video_Representation_for_Moment_Retrieval_and_Highlight_Detection_CVPR_2023_paper.pdf)，保存为 `work/qd-detr.pdf`。若跳过上一节，先创建 `work/`。不要换成排版不同的版本。
2. 使用 [uv](https://docs.astral.sh/uv/getting-started/installation/) 创建独立的 `.venv` 环境。已有该项目的 `.venv` 时跳过第一条，不要重建。

```sh
uv venv --python 3.11 .venv
uv pip install --python .venv -r requirements.txt
```

3. 用该环境的 Python 生成索引和带页码链接的 `work/checked.md`。以下为 Windows PowerShell 命令；macOS / Linux 把两处 `./.venv/Scripts/python.exe` 换成 `./.venv/bin/python`。

```powershell
./.venv/Scripts/python.exe -I -X utf8 paper-review/scripts/pdf_evidence.py work/qd-detr.pdf --output work/layout.json
./.venv/Scripts/python.exe -I -X utf8 paper-review/scripts/finish_notes.py examples/qd-detr.md --pdf work/qd-detr.pdf --index work/layout.json --strict-columns --output work/checked.md
```

本例实测：第 5 节的 **15 个数值格**按 PDF 列位置核对，输出添加 **57 组页码链接**。在副本中只交换 (j) 行的 `39.13` 和 `63.03`，严格模式会报 `column mismatch`，不写出错误结果。想自己试一次，可以复制示例为 `work/swapped.md`，只交换第 5 节这一对数值；然后在第二条命令中将输入改为 `work/swapped.md`、输出改为尚不存在的 `work/rejected.md`。

> 校验依赖草稿里预先标好的 `<!-- pdf-x: … -->` 列坐标，换论文必须重新读表头和坐标。通过检查不代表模型选对了对照组，也不能证明统计解释正确。方法名、阈值、单位和脚注仍需回看原文。

<details>
<summary><strong>扫描页、跨页表、公式、证据矩阵与测试</strong></summary>

- **扫描页**：仅在需要时运行 `uv pip install --python .venv -r requirements-ocr.txt`。`ocr_pages.py` 使用本地模型。识别结果是核查线索，不当作已验证的数值。
- **跨页表**：`stitch_table.py` 依据人工确认的列位、表头和单位整理跨页行，不自动推断续表中的组名和脚注。
- **公式**：给 `pdf_evidence.py` 增加 `--previews work/formulas` 可生成候选公式预览，需人工核符号与编号。
- **多篇比较**：`evidence_matrix.py` 核查各篇笔记及其哈希，提取关键证据与边界，不自动合并效应量。
- **开发测试**：在装有 PDF 依赖的环境中运行 `python -I -X utf8 -m unittest discover -s tests`。测试使用合成材料和仓库内的示例笔记，不下载论文。

参数、坐标标注与 JSON 格式见[本地取证说明](paper-review/references/local-evidence.md)。

</details>

## 常见问题

- **搜不到技能？** 确认路径中只有一层 `paper-review`，且里面直接有 `SKILL.md`。检查当前客户端、提供方和同名技能，再刷新技能列表或重启客户端。
- **命令行可用，AI 却说缺依赖？** 安装目录与 Python 环境是分开的。让客户端使用你刚测试过的虚拟环境解释器；无法运行时，请它标注哪些步骤仅做了人工核对。
- **如何更新？** 先备份已有版本，检查是否为共享链接。如果是链接，只更新它指向的来源；若是手动副本，确认无本地改动后再替换整个内层目录。

## 自动检查

向 `main` 推送、提交拉取请求，或在 Actions 中手动运行[检查工作流](.github/workflows/ci.yml)时，会执行两项独立检查：

- **回归测试**：使用 Python 3.11 运行测试、检查示例能否用于证据矩阵，并通过命令行验证示例的章节与自检格式。CI 不下载论文、不运行 OCR，也不验证论文事实。
- **密钥扫描**：校验 [Gitleaks](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1) 的下载摘要，再扫描检出的 Git 历史，隐藏命中值。没有命中不等于绝对安全。发现真实密钥时请先撤销或轮换，勿在 Issue 中粘贴原值。

已安装 Gitleaks 8.30.1 时，可在仓库根目录分别检查已提交的历史和待提交的改动：

```sh
gitleaks git --redact=100 --ignore-gitleaks-allow --log-opts="--all --full-history --diff-merges=first-parent" .
gitleaks git --redact=100 --ignore-gitleaks-allow --staged .
```

## 隐私与许可

辅助脚本在本地处理文件。**把论文作为附件发给模型是另一回事**，请先确认你有权这样做及客户端的数据处理方式。示例命令使用被 Git 忽略的 `work/`；提交前仍须检查暂存区，不要提交论文、私人笔记、凭证或模型权重。

仓库自有内容按 [MIT](LICENSE) 授权。示例为公开论文的中文转述与评价，不含论文原件；论文、第三方库和模型权重保留各自的许可条件。详见[依赖与分发边界](DEPENDENCIES.md)和[技能规范](paper-review/SKILL.md)。
