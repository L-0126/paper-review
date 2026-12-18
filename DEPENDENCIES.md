# 依赖和分发边界

本仓库仅提供 Skill 文本、辅助脚本、依赖清单和合成测试。未捆绑第三方库、其他 Skill、
论文、阅读笔记、页面截图或 OCR 权重。下表描述上游项目，不是本仓库的授权声明。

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
其他权重或论文材料前，另查所用版本和文件的版权及许可条件。测试代码只用虚构材料，不会获取论文或模型。
