---
name: pdf-to-cn-latex-book
description: 把英文 PDF 翻译成中文并交付「中文 PDF＋可编译 LaTeX 源码」。支持学术论文、结构化出版书、杂志/设计型文档，以及原生文字版、扫描/图片版、混合来源 PDF。包含任务确认卡、环境预检、来源与内容双轴分流、三工具版面分析、MinerU 精准解析 API 争议页批量复核、整页 VLM 复核、Canonical Block 对齐、杂志分类 PDF、原位覆盖翻译、LaTeX 重排、编译与分段抽检。用于“翻译这本书/论文/杂志并做成 LaTeX”“扫描件也要翻”“保留原版杂志版式”“中英对照”“代码注释也要翻”等任务。
---

# 英文 PDF → 中文 PDF＋LaTeX（通用 Skill）

## 1. 交付契约

所有任务最终必须交付：

1. 中文 PDF。
2. 可编译的 LaTeX 源码。

可选附加交付：分类 PDF、QA 报告、审计清单、术语表。

输出形态随内容轴变化：

- 学术论文：LaTeX 重排，或按用户要求保留原版结构做对照。
- 结构化出版书：默认 LaTeX 重排，插图优先采用通过门禁的 MinerU 图片资源，未通过时使用原版 PDF 批准 bbox 高质量裁切。
- 杂志/设计型文档：保留原版视觉结构，输出原位翻译 PDF；LaTeX 源码生成翻译文字区/覆盖层，再与原版页面合成。

来源轴只决定解析通道，不改变基本交付契约。

## 2. 不可违反的硬规则

- 第一步先询问并填写任务确认卡，用户确认后才能继续。
- 用户没有说明且会影响结果的事项，必须询问，不得默认。
- 环境缺失时先报告安装计划、磁盘占用和安装位置，用户同意后才能安装。
- 必须先检测操作系统，按 Linux/Windows/macOS 平台矩阵安装固定版本；禁止跨平台照搬命令或静默替换版本。
- MinerU 一律指 **MinerU 精准解析 API（VLM 模式，云端接口）**，不是本地 MinerU 工具。
- API Key 只从环境变量或用户临时输入读取，不写入 Skill、不写入日志。
- 原生文字版只把争议页批量送 MinerU，禁止全文调用，禁止逐页调用。
- MinerU 必须至少得到一个内部工具支持，不能一票推翻内部多数意见。
- 扫描版/混合来源 PDF 直接走 MinerU API 主解析。
- 分类 PDF 只用于杂志/设计型文档，不是所有文档的通用确认节点。
- 表格一律重排为 LaTeX 表格；MinerU 表格也转 LaTeX；跨页表格合并成一个表格。
- 表格识别错误时先 ReAct 分析修正，失败则人工复核，禁止静默使用截图。
- 数学公式必须正确渲染，不得静默丢失或缺漏。
- 代码本体不改，代码注释默认翻译。
- Picture 默认不重绘；Graph 询问用户是否 TikZ 重绘，并明确提示“不建议，大量图片场景下容易出错”。
- 不使用脚本或低分辨率局部图替代高风险页整页 VLM 复核。
- Canonical Block 是版面、阅读顺序、图区语义与坐标的唯一事实来源；仲裁完成后禁止用脚本重新识别图题、正文、阅读顺序或图区。
- 最终图片素材优先采用 MinerU 已裁图片，但必须通过 `references/figure-assets.md` 的门禁；MinerU 缺图或图片不完整时，才使用已批准的 G bbox 裁切。
- `crop_approved` 只表示语义图区已批准；最终素材还必须 `asset_approved: true`，并明确 `asset_source: mineru | bbox`。素材分流脚本不得分类、重新定界或输出质量评分。
- 不静默跳过错误，不伪造成功，不把未完成复核的草稿当成品。

## 3. 流程总览

```text
用户提供 PDF
  → 任务询问与任务确认卡
  → 环境能力预检（必要时申请安装）
  → PDF 基础探测
  → 来源轴分流
  → 内容轴判定（不清楚就问用户）
  → 解析与 Canonical Block
  → 争议处理 / 高风险复核
  → 批准各类块 bbox（G 图区坐标锁定）
  → 图片素材门禁：MinerU 图片优先，异常图走批准 bbox 裁切
  → 杂志分类 PDF 确认（仅杂志）
  → 翻译与重建
  → 生成最终图片素材（MinerU 复制或 bbox 渲染）
  → 编译 / 原位合成
  → 质量门禁与分段抽检
  → 交付中文 PDF＋LaTeX 源码
```

## 4. 第一步：任务确认卡

正式解析、安装和调用 API 前，先读取 `references/task-confirmation.md`，向用户询问并填写任务确认卡。

至少确认：

- 翻译方向与范围。
- 中文 only 或双语对照。
- 内容类型：论文、结构化书、杂志/设计型，或暂不确定。
- 输出形态：LaTeX 重排或保留原版结构。
- 是否允许调用 MinerU API。
- 是否有保密、页数、文件大小、截止时间限制。
- 可选交付物。

任务确认卡必须经用户确认。用户未确认时停止。

## 5. 第二步：环境能力预检

读取 `references/environment-preflight.md`、`references/os-environment.md` 与 `references/layout-tools.md`，先运行 `scripts/detect_environment.py` 检测系统和实际依赖，再检查：

```bash
python3 scripts/detect_environment.py --json environment_preflight.json --pretty
```

Windows 使用 `py -3`。检测到 Windows/macOS 时，必须按平台矩阵重新验证，不能沿用 Linux 的安装路径或验证结论。

- Python、PyMuPDF、Pillow。
- 三工具版面分析环境。
- MinerU API Token。
- 整页 VLM。
- XeLaTeX/LuaLaTeX、中文字体、minted/Pygments。
- 磁盘空间。

缺环境时，报告：

- 缺什么。
- 打算安装什么。
- 预计磁盘占用。
- 安装位置。
- 安装影响。

给用户三个选项：**同意安装 / 不安装 / 用户填空回答**。用户选择“不安装”时，说明阻塞项并暂停，不得静默降级。

## 6. 第三步：PDF 基础探测与来源轴分流

运行：

```bash
python3 scripts/probe_pdf.py --pdf input.pdf --sample 12 --json preflight.json
```

同时检查加密、损坏页、旋转页、页面尺寸、书签、文字层覆盖率、整页栅格底图比例、图片密度和字体异常。

来源轴只分三类：

| 来源轴 | 判定 | 解析通道 |
|---|---|---|
| 原生文字版 PDF | 主体是稳定文字层和矢量内容 | 三工具第一轮 |
| 扫描/图片版 PDF | 主体是整页栅格图像，即使有少量文字层 | MinerU API 主解析 |
| 混合来源 PDF | 一部分页是原生文字，另一部分页是扫描或整页截图 | 统一按扫描件处理，MinerU API 主解析 |

整页栅格底图覆盖接近 100% 时，判为扫描/图片版，不因存在少量文字层而判为原生文字版。

## 7. 第四步：内容轴判定

内容轴只分三类：

- 学术论文。
- 结构化出版书。
- 杂志/设计型文档。

“图文混排”是内容特征，不是分流类型。

文档级先判主类型。用户没有说明且 Agent 无法确定时，暂停询问用户，不得默认。

页面级覆盖只用于明显偏离主类型的页面，例如书中夹有杂志式广告页。覆盖页只改变翻译和输出策略，不轻易改变整本文档的输出形态。

## 8. 第五步：解析与 Canonical Block

读取 `references/canonical-block.md` 与 `references/figure-assets.md`。

所有工具输出必须先转为 Canonical Block：

- 坐标统一为 PDF 点坐标，原点左上。
- 记录页面尺寸。
- 类别统一为 `X/H/K/F/T/G/M`。
- 保留父子关系、阅读顺序、来源工具、投票和状态。
- 保留原始值与修订值，确保可审计。

### 8.1 原生文字版

读取 `references/layout-tools.md`，严格使用其中固定的工具、模型仓库、revision、权重哈希和冒烟测试；不得用同名旧模型或未记录版本静默替换。

1. 同时运行 DocLayout-YOLO、Docling Heron-101、PyMuPDF-Layout。
2. 做区域树、一对多、多对一和非对称包含对齐。
3. 无争议页直接放行。
4. 有争议、不确定、source-only 内容块的页面，按原顺序合并成一个 PDF，批量送 MinerU API。
5. 超过 200 页时拆成若干个 200 页以内的合并 PDF，仍禁止逐页调用。
6. MinerU 返回后，只对满足谨慎投票条件的块写回。
7. 仍争议或高风险的页进入第二轮整页 VLM。

### 8.2 扫描版/混合来源

1. 直接调用 MinerU API VLM 模式。
2. 同时取得版面、Markdown/OCR 内容、图片、表格、公式。
3. 转为 Canonical Block。
4. 做坐标、覆盖、父子关系、阅读顺序和图区坐标校验。
5. 低风险页放行。
6. 高风险或不确定页进入第二轮整页 VLM。

### 8.3 MinerU 接口

读取 `references/mineru-api.md`。

官方接口文档：https://mineru.net/apiManage/docs

本 Skill 只调用云端精准解析 API，不调用本地 MinerU 工具。

### 8.4 翻译输入与阅读顺序

- 翻译 dump 必须从 Canonical Block 按 `reading_order` 导出，保留 `block_id`、类别和父子关系。
- 禁止用原始 PDF 行排序、双栏启发式或页眉页脚脚本重新排列已仲裁内容。
- 代码、公式、表格仍按 Canonical Block 类别进入对应重建流程；`@@FIG` 占位必须关联已批准的 `G` block_id。
- MinerU 图片资源只作为候选素材，不能覆盖 Canonical Block 的类别、图区边界或图号映射；采用前按 `figure-assets.md` 检查位置、覆盖、数量、跨页关系和分辨率。

## 9. 第六步：杂志分类 PDF 确认

仅杂志/设计型文档执行。读取 `references/user-confirmation.md`。

先给用户页面处理清单，再生成分类 PDF：

- 只包含需要决策的杂志页面。
- 每张分类页放 3 个完整原版页面。
- 使用 A3 横向或自定义大幅面，保证看得清。
- 每个原版页面标注类别、计划处理方式、证据等级和理由。
- 用户可以全部采用或修改指定页。
- Agent 将用户修改规范化为结构化清单，并做一次差异确认。
- 用户确认后锁定决策。

学术论文、结构化书、扫描版论文、扫描版图书不生成分类 PDF。

## 10. 第七步：翻译问答与规则

读取 `references/requirements-matrix.md`。

先询问只有用户能决定的问题；显然规则直接执行。

硬规则：

- 正文、标题、摘要、关键词、图注、表注翻译。
- 代码本体不改，代码注释默认翻译。
- 表格一律 LaTeX 重排，跨页表格合并。
- 公式必须正确渲染，不得静默丢失。
- 图号、表号、公式号、引用编号保留。
- Picture 默认不重绘；优先采用通过门禁的 MinerU 图片，未通过时使用批准 bbox 从原 PDF 裁切。
- Graph 询问用户是否 TikZ 重绘，并提示风险；不重绘时同样按图片素材门禁执行。

## 11. 第八步：翻译与重建

### 11.1 学术论文

- 逆向识别原版 LaTeX 排版套路。
- 按用户选择的模板重排。
- 处理单栏/双栏、定理、公式、算法、图表、参考文献。
- 保留引用编号和公式编号。
- 每章编译，保持 0 error。

### 11.2 结构化出版书

- 按章节、目录、页眉页脚、脚注边注重建。
- 代码、公式、表格、插图分类处理。
- 图注与图区关联，跨页图表合并。
- 术语全书统一。
- 插图优先采用通过 `figure-assets.md` 门禁的 MinerU 图片资源；MinerU 缺图、裁错对象、拆错子图、跨页不完整或与 Canonical Block 不一致时，使用批准 bbox 从原 PDF 高质量裁切。
- 图区坐标必须来自 Canonical Block 中 `crop_approved: true` 的 `G` 块。将批准块导出为 CSV，先运行 `scripts/select_figure_assets.py` 分流；`mineru` 行直接复制，`bbox` 行再使用 `scripts/render_crops.py` 原样渲染。
- 跨页图导出多个已批准矩形，并保留 `merge_group`、`merge_order`；素材分流和渲染器都只分别输出，不自动拼接。
- 禁止在仲裁完成后运行自动图题识别、正文分类、阅读顺序重排或图区重算脚本；坐标不确定时返回 Canonical Block/VLM 复核，不用阈值补丁硬裁。

### 11.3 杂志/设计型文档

读取 `references/magazine-text-area.md`。

- 保留原版视觉结构。
- 以目标文字区及其局部邻域判断背景，不按整页判断。
- 纯色背景局部覆盖。
- 渐变、纹理、照片、跨背景边界等复杂情况进入分类 PDF。
- 中文排版尽量保持原版对齐、居中、行距和字体层级。
- 不溢出、不扭曲、不合理叠加。

## 12. 第九步：编译与 PDF 生成

- LaTeX 主源文件使用 XeLaTeX，中文使用 ctex。
- 代码优先 minted，缺失时按环境预检结果处理。
- 每次编译至少两遍，确保目录和交叉引用稳定。
- 杂志最终 PDF 由原版页面与翻译覆盖层合成。
- 所有输出保留可复现的工程结构和素材。
- `templates/main.tex` 只是骨架模板；必须补齐 `preamble.tex`、章节文件与实际章节目录后才能编译。
- 执行高风险页整页 VLM 复核时，确保当前模型具有视觉能力；无视觉能力时不得用文本脚本替代该复核。

运行：

```bash
python3 scripts/compile_check.py --dir book --main main.tex
```

## 13. 第十步：质量门禁与抽检

读取 `references/qa-sampling.md`。

必须满足：

- LaTeX 0 error。
- 图片无缺失、无低分辨率替代。
- 无文字溢出、无框外内容。
- 图区 bbox 已经 Canonical Block 仲裁批准，并完成必要的整页复核。
- 最终图片素材已 `asset_approved: true`；MinerU 图片通过位置、覆盖、数量、跨页关系和分辨率门禁，bbox 回退图严格使用批准坐标。所有图片不得混入正文、习题或相邻图，不切边。
- 无未翻译的合格文字区。
- 图号、表号、公式号连续。
- 公式无静默丢失。
- 表格结构完整，跨页表格已合并。

图片素材不设第二套自动识别/评分门禁。高风险页和边界不确定页必须回到整页 VLM 或人工复核；复核的是最终图片放回整页后的上下文，而不是让脚本重新分类。MinerU 图片与 bbox 回退图适用同一最终质量门禁。

抽检按总页数分段，不固定 10%；高风险页 100% 复核。抽检发现错误时扩大同类页面检查范围。

## 14. 交付

交付：

- 中文 PDF。
- LaTeX 源码工程或 ZIP。
- 可选：分类 PDF、QA 报告、术语表、审计清单。

交付前明确列出未解决项。未完成高风险复核的文档不得标记为最终成品。

## 15. References

按需读取：

- `references/task-confirmation.md`：第一步任务询问与确认卡。
- `references/environment-preflight.md`：环境检查、安装征询和降级边界。
- `references/os-environment.md`：Linux/Windows/macOS 自动检测、固定版本与平台依赖矩阵。
- `references/layout-tools.md`：三工具固定包版本、模型仓库、revision、权重哈希、安装加载与冒烟测试。
- `references/canonical-block.md`：Schema、坐标、对齐、投票与几何校验。
- `references/mineru-api.md`：MinerU 精准解析 API 批量送审、输出和错误处理。
- `references/figure-assets.md`：MinerU 图片优先门禁、素材批准状态与 bbox 裁切回退。
- `references/user-confirmation.md`：杂志分类 PDF 与用户决策协议。
- `references/requirements-matrix.md`：翻译问答清单与分类规则。
- `references/magazine-text-area.md`：杂志文字区局部分类与覆盖方案。
- `references/qa-sampling.md`：质量门禁与分段抽检。
- `references/pitfalls.md`：历史 PDF/LaTeX 踩坑记录。

## 16. Scripts

| 脚本 | 用途 |
|---|---|
| `scripts/detect_environment.py` | 只读检测 Linux/Windows/macOS、Python、固定包版本、TeX 命令和字体，输出平台预检 JSON |
| `scripts/probe_pdf.py` | PDF 基础探测、来源轴分流、整页栅格检测 |
| `scripts/mineru_api.py` | MinerU 精准解析 API 批量提交、轮询、下载 |
| `scripts/page_index.py` | 杂志分类 PDF；幅面、分栏、DPI、字体路径均可配置 |
| `scripts/select_figure_assets.py` | 按 `asset_source` 确定性分流已批准素材：MinerU 图片复制或 bbox 回退 CSV；不识别、不分类、不评分 |
| `scripts/render_crops.py` | 按 `crop_approved: true` 的 G bbox 原样渲染 bbox 回退图；支持跨页图分组字段，不识别、不分类、不评分 |
| `scripts/ocr_pages.py` | 可选本地 Tesseract OCR 回退；不是扫描件主流程 |
| `scripts/compile_check.py` | 编译、overfull、缺文件、页数和抽样渲染 |
| `scripts/pdf2tikz.py` | 用户明确选择 Graph TikZ 重绘时生成 TikZ；不属于通用裁图流程 |

除 `page_index.py` 的标签页码和 `compile_check.py --samples` 使用 1-based 外，
PDF 处理脚本的页码统一为 0-based。保留脚本的参数均为可覆盖配置，不包含某本书的专用常量。
命令示例中的 `python3` 在 Windows 上改用 `python` 或 `py -3`。

## 17. 核心经验

这类任务的主要返工来自版面还原，而不是翻译本身。先确认任务契约，再把页面拆成正确的 Canonical Block，最后才翻译和重排。任何坐标、裁剪、表格或公式错误，都会在后续被放大。
