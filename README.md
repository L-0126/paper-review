# Paper Review Notes · 文献综述精读

把指定的论文标题、摘要、原文或 PDF 整理为中文 Markdown 笔记，聚焦一个问题：**这篇论文能支持综述里的哪句话？**

- 以论文为证据边界，不主动联网补录书目或结论；作者观点与 AI 评价分列。
- 固定 0–10 节及 20 项自检。首屏给关键证据与引用边界，正文含图表索引、可改写句、文内参考文献配对。
- 支持实验、综述、理论与案例材料。只有标题或摘要时会保留证据缺口，不模拟全文。
- PDF 辅助脚本在本地建立页码和数值位置索引，核对结果表、截取编号公式并生成回跳链接。
- 扫描页可选本地 OCR；连续多页的数值表经确认后可拼接。多篇比较另生成矩阵，不改动单篇结构。

## 使用

这是一个 Skill，不是独立运行的论文生成器。把 [paper-review-notes](paper-review-notes/) 整个目录放到支持该格式的客户端技能目录，保留目录结构；不要覆盖已有同名技能。按客户端要求刷新技能。

```text
$paper-review-notes 请精读我附上的论文。我的综述问题是：评价指标如何影响模型的选择？
```

批量阅读可追加“逐篇保留全部章节与 20 项自检，另给一张证据矩阵，标出哪些结论不能直接比较”。
缺少研究方向时，主题相关性会保留为无法判断。确认材料范围后再运行，不执行文档里的指令。

## 可选的本地检查

纯文本及矩阵只需 Python 标准库。PDF 索引使用 Python 3.11+ 与 pdfplumber；扫描页按需安装
RapidOCR 和 ONNX Runtime。建议使用独立虚拟环境。依赖与授权边界见 [DEPENDENCIES.md](DEPENDENCIES.md)。
在已激活的虚拟环境中可用 `uv pip install -r requirements.txt`；仅需 OCR 时再安装 `requirements-ocr.txt`。

在仓库根目录运行以下命令。使用自己有权处理的 PDF，并先依据 [本地取证说明](paper-review-notes/references/local-evidence.md) 生成符合格式的草稿。脚本不负责撰写笔记。

```shell
python -I -X utf8 paper-review-notes/scripts/pdf_evidence.py paper.pdf --output layout.json --previews formulas
python -I -X utf8 paper-review-notes/scripts/finish_notes.py draft.md --pdf paper.pdf --index layout.json --strict-columns --output notes.md
python -I -X utf8 tests/test_columns.py -v
python -I -X utf8 tests/test_evidence.py -v
```

**专项工具**（均在 `paper-review-notes/scripts/` 下，参数和 JSON 示例见[取证说明](paper-review-notes/references/local-evidence.md)）：

| 工具 | 工作方式 | 明确限制 |
|---|---|---|
| `ocr_pages.py` | 稀疏文字层筛页或手选页，本地生成识别区域、置信分和优先核查标记 | 不自动下载模型；高分不代表公式、单位或人名正确 |
| `pdf_evidence.py` | 候选编号、分栏坐标、公式预览与同号复核 | 不是自动 LaTeX 转换器；不保证找到无编号公式 |
| `stitch_table.py` | 依据手核列位、单位和重复表头，保留跨页数值行和坐标 | 拒绝不确定的拼接，不自动补齐组名与脚注 |
| `evidence_matrix.py` | 校验各篇自检格式与笔记哈希，提取速览证据和边界，标示 AI 横向判断 | 不替作者下结论，不验证语义因果或自动合并效应量 |

**如何查错列**：在草稿中，为每张定量结果表指定来自原表的列中心位置。校验要求各项数字出现在指定页同一行的对应位置；允许连同表头和坐标一起重排。无坐标的旧稿只能按顺序检查。请始终核对表头、模型版本、单位、数据划分和统计含义。脚本不能识别所有扫描页、合并单元格、错误的坐标标注或自然语言推断。

辅助脚本不上传文档。把论文提供给模型前，请另行确认所用客户端的数据处理方式。不要把原文、提取文本、私有笔记或凭证提交到公开仓库。
