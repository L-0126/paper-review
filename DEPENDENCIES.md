# 依赖和分发边界

本仓库包含 Skill 文本、辅助脚本、依赖清单、合成测试和[公开论文示例](examples/qd-detr.md)。
示例是对公开论文的中文转述与评价，不包含论文原件或页面截图。未捆绑私人笔记、其他 Skill、
第三方库或 OCR 权重。仓库的 MIT 许可不替代原论文及各依赖的许可。下表仅描述上游项目。

| 路径 | 主要上游项目 | 许可说明 |
|---|---|---|
| PDF 文本与几何 | [pdfplumber](https://github.com/jsvine/pdfplumber/blob/stable/LICENSE.txt)、[pdfminer.six](https://github.com/pdfminer/pdfminer.six/blob/master/LICENSE) | MIT |
| PDF 图像 | [Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE)、[pypdfium2](https://github.com/pypdfium2-team/pypdfium2#licensing) | Pillow 为 MIT-CMU；pypdfium2 代码为 Apache-2.0 或 BSD-3-Clause。PDFium 的二进制分发另有第三方通知要求。 |
| 可选 OCR | [RapidOCR](https://github.com/RapidAI/RapidOCR#license)、[ONNX Runtime](https://github.com/microsoft/onnxruntime/blob/main/LICENSE) | RapidOCR 代码为 Apache-2.0，ONNX Runtime 为 MIT。权重归上游权利人，分发须逐项核对。 |

在 Python 3.11 下测试。纯文本结构检查、跨页候选行整理与矩阵生成只用标准库；
布局抽取、渲染及布局测试需要 `requirements.txt`。OCR 需要 `requirements-ocr.txt`
和已安装的 RapidOCR 包内以下本地文件：

- `PP-OCRv6_det_small.onnx`
- `ch_ppocr_mobile_v2.0_cls_mobile.onnx`
- `PP-OCRv6_rec_small.onnx`

依赖清单不是包含所有传递依赖的锁文件或完整授权清单。分发安装器、镜像、库、字体、
其他权重或论文材料前，另查所用版本和文件的版权及许可条件。回归测试使用合成材料和仓库内的示例笔记，不会获取论文或模型。

## 仅用于维护

[GitHub Actions 工作流](.github/workflows/ci.yml)引用 [checkout](https://github.com/actions/checkout)、
[setup-python](https://github.com/actions/setup-python)，并从官方发行页下载并校验
[Gitleaks](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1)。
这些工具不随 Skill 分发，正常使用不需要安装它们。
