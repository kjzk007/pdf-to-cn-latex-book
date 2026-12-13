# 版面分析工具固定契约

## 0. 平台与版本总契约

正式安装前必须运行 `scripts/detect_environment.py`，并读取 `os-environment.md`。Python、PyTorch、Transformers、TeX 和字体按 Linux/Windows/macOS 平台矩阵安装；模型仓库、revision、权重哈希和包版本不得因平台不同而静默改变。

固定版本如下：Python 已验证基线 `3.12.11`；`doclayout-yolo==0.0.4`；`pymupdf-layout==2.2`；`pymupdf4llm==2.2`；`PyMuPDF==2.2`；`transformers==5.27.0`；`torch 2.15.0+cpu`（macOS 为 `2.15.0`）；`safetensors==0.8.0`；`pillow==10.4.0`；`huggingface-hub==2.6.0`；`requests==2.34.2`；`Pygments==2.21.0`。任何平台缺少固定 wheel 时停止报告，不得自动升级或替换。

## 1. 适用范围

本契约用于原生文字版 PDF 的三工具版面分析。默认使用下列已验证组合，不自动升级，不用同名旧模型或未记录版本静默替换。

用户明确要求“最新版”时，先查询仓库当前 revision，记录实际 revision 与加载结果，再开始正式分析；不得只写“latest”。

## 2. DocLayout-YOLO

- Python 包：`doclayout-yolo==0.0.4`
- 官方代码仓库：https://github.com/opendatalab/DocLayout-YOLO
- 固定权重仓库：https://huggingface.co/juliozhao/DocLayout-YOLO-DocStructBench
- 固定 revision：`8c3299a30b8ff29a1503c4431b035b93220f7b11`
- 权重文件：`doclayout_yolo_docstructbench_imgsz1024.pt`
- 权重 SHA256：`9a2ee0220fe3d9ad31b47e1d9f1282f46959a54e4618fce9cffcc9715b8286e2`
- 预期类别数：10
- 预期类别：`title`, `plain text`, `abandon`, `figure`, `figure_caption`, `table`, `table_caption`, `table_footnote`, `isolate_formula`, `formula_caption`

下载与加载：

```python
from huggingface_hub import hf_hub_download
from doclayout_yolo import YOLOv10

weights = hf_hub_download(
    repo_id="juliozhao/DocLayout-YOLO-DocStructBench",
    filename="doclayout_yolo_docstructbench_imgsz1024.pt",
    revision="8c3299a30b8ff29a1503c4431b035b93220f7b11",
)
model = YOLOv10(weights)
assert len(model.names) == 10
```

推理固定使用 `imgsz=1024`、`conf=0.15`。权重哈希不一致时停止，不得继续。

## 3. Docling Heron-101

本 Skill 不使用名称含糊的“Heron 2”，也不使用旧仓库 `ds4sd/docling-layout-heron`。固定使用：

- 模型仓库：https://huggingface.co/docling-project/docling-layout-heron-101
- 固定 revision：`2e4993cf6bb211112084a2f80938f26138008917`
- 预期类别数：17
- 已验证依赖：`torch 2.15.0+cpu`、`transformers 5.27.0`、`safetensors 0.8.0`、`pillow 10.4.0`

加载：

```python
from transformers import AutoProcessor, AutoModelForObjectDetection

repo = "docling-project/docling-layout-heron-101"
revision = "2e4993cf6bb211112084a2f80938f26138008917"
processor = AutoProcessor.from_pretrained(repo, revision=revision)
model = AutoModelForObjectDetection.from_pretrained(repo, revision=revision).eval()
assert len(model.config.id2label) == 17
```

推理使用 `processor(images=page_image, return_tensors="pt")`，随后调用 `post_process_object_detection(..., threshold=0.15)`。模型加载失败或类别数不是 17 时停止，不得退回旧 Heron。

## 4. PyMuPDF-Layout

- 发行包：`pymupdf-layout==2.2`
- 实际导入模块：`pymupdf4llm==2.2`
- 基础依赖：`pymupdf==2.2`
- 注意：不要检查 `import pymupdf_layout`；该发行包可能没有同名可导入模块，必须检查 `pymupdf4llm`。

启用与输出：

```python
import pymupdf
import pymupdf4llm

pymupdf4llm.use_layout(True)
doc = pymupdf.open(pdf_path)
raw = pymupdf4llm.to_json(
    doc,
    image_dpi=150,
    image_format="png",
    write_images=False,
    embed_images=False,
    use_ocr=False,
    force_text=True,
)
```

原生文字版默认 `use_ocr=False`。输出必须包含 `pages`，且每页包含 `page_number`、`page_size`、`boxes`；`boxes` 中应出现 `boxclass` 与 `x0/y0/x1/y1`。

## 5. 安装命令

完整安装命令按 `os-environment.md` 的 Linux、Windows、macOS 分支执行，必须使用独立 Python 环境。三工具本身的固定包为：

```bash
python -m pip install \
  doclayout-yolo==0.0.4 \
  pymupdf-layout==2.2 \
  pymupdf4llm==2.2 \
  transformers==5.27.0 \
  safetensors==0.8.0 \
  pillow==10.4.0 \
  huggingface-hub==2.6.0
```

`torch` 按平台安装固定 CPU 构建：Linux/Windows 使用 `2.15.0+cpu` 与 PyTorch CPU index；macOS 使用 `2.15.0`。模型权重通过上面的 `hf_hub_download` 与 `AutoProcessor/AutoModelForObjectDetection` 下载，不使用来源不明的本地模型。

## 6. 强制冒烟测试

正式跑全书前，至少执行：

1. 检查三个包版本与 `layout-tools.md` 一致。
2. 加载 DocLayout-YOLO，确认 10 类且权重 SHA256 正确。
3. 加载 Heron-101，确认 17 类，并对一页做一次推理。
4. 对一页调用 PyMuPDF-Layout，确认 JSON 中含 `pages[].boxes`。
5. 将实际版本、仓库、revision、权重哈希、冒烟测试结果写入 `environment_preflight.json`。

任一项失败时停止并报告，不得静默降级为旧模型、单工具或模糊版本。
