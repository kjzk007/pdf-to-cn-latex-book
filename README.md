# pdf-to-cn-latex-book

一个面向 AI Agent 的通用 Skill：把英文 PDF 翻译成中文，并交付 **中文 PDF＋可编译 LaTeX 源码**。

它同时处理三类内容：

- 学术论文：LaTeX 重排，或按需求保留原版结构做对照。
- 结构化出版书：LaTeX 重排，优先使用 MinerU 已裁图片，异常图片回退到批准的 bbox 裁切。
- 杂志/设计型文档：保留原版视觉结构，输出原位翻译 PDF；LaTeX 源码用于生成翻译文字区或覆盖层。

来源轴与内容轴分开处理：原生文字版、扫描/图片版、混合来源 PDF 使用不同解析通道，但共享同一套 Canonical Block、质量门禁与交付契约。

## 主要能力

- 任务确认卡与环境预检。
- Linux / Windows / macOS 平台检测与固定版本依赖矩阵。
- DocLayout-YOLO、Heron-101、PyMuPDF-Layout 三工具版面分析。
- MinerU 精准解析 API 争议页批量复核。
- 高风险页整页 VLM 复核。
- Canonical Block 阅读顺序、图区与素材统一管理。
- 图片素材门禁：MinerU 图片优先，批准 bbox 裁切回退。
- 杂志分类 PDF 与原位覆盖翻译。
- LaTeX 编译检查、分段抽检与 QA 交付。

## 目录结构

```text
pdf-to-cn-latex-book/
├── SKILL.md
├── references/
│   ├── canonical-block.md
│   ├── environment-preflight.md
│   ├── figure-assets.md
│   ├── layout-tools.md
│   ├── magazine-text-area.md
│   ├── mineru-api.md
│   ├── os-environment.md
│   ├── pitfalls.md
│   ├── qa-sampling.md
│   ├── requirements-matrix.md
│   ├── task-confirmation.md
│   └── user-confirmation.md
├── scripts/
│   ├── compile_check.py
│   ├── detect_environment.py
│   ├── mineru_api.py
│   ├── ocr_pages.py
│   ├── page_index.py
│   ├── pdf2tikz.py
│   ├── probe_pdf.py
│   ├── render_crops.py
│   └── select_figure_assets.py
└── templates/
    ├── main.tex
    └── preamble.tex
```

## 快速开始

1. 先阅读 `SKILL.md`，按任务确认卡确认翻译范围、内容类型、输出形态与 API 使用许可。
2. 运行环境检测：

   ```bash
   python3 scripts/detect_environment.py --json environment_preflight.json --pretty
   ```

   Windows 使用：

   ```powershell
   py -3 scripts/detect_environment.py --json environment_preflight.json --pretty
   ```

3. 根据 `references/os-environment.md` 安装当前平台的固定版本依赖。
4. 运行 PDF 探测：

   ```bash
   python3 scripts/probe_pdf.py --pdf input.pdf --sample 12 --json preflight.json
   ```

5. 按来源轴与内容轴进入对应流程。

## 平台与版本策略

- Python 已验证基线：`3.12.11`。
- PyMuPDF：`2.2`。
- PyTorch CPU 推理环境仅用于原生文字版三工具分支。
- Transformers 与 Heron-101 权重版本在 `references/layout-tools.md` 中固定。
- Linux 已完成实际环境检测；Windows 与 macOS 明确要求独立冒烟测试，不能沿用 Linux 结论。
- 所有平台命令、依赖名称和验证项集中在 `references/os-environment.md`。

## MinerU 与凭据

本 Skill 只调用 MinerU 云端精准解析 API，不调用本地 MinerU 工具。

API Token 只从环境变量或用户临时输入读取，不写入仓库、日志或脚本。默认环境变量名为：

```bash
MINERU_API_TOKEN
```

## 质量原则

- Canonical Block 是版面、阅读顺序、图区语义和坐标的唯一事实来源。
- 脚本不得在仲裁后重新分类正文、图题或图区。
- 原生文字版只把争议页批量送 MinerU，禁止全文调用或逐页调用。
- 高风险页不能被脚本或低分辨率局部图替代整页 VLM 复核。
- 不静默跳过错误，不把未完成复核的草稿当成品。

## 许可证

本项目使用 [MIT License](LICENSE)。
