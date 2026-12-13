# MinerU 精准解析 API（VLM 模式）

## 1. 命名与范围

本文件中的 MinerU 一律指：

**MinerU 精准解析 API（VLM 模式，云端接口）**

不指本地 MinerU 工具。即使环境安装了本地 MinerU，也不得在本流程中默认调用。

官方接口文档：https://mineru.net/apiManage/docs

输出文件说明：https://opendatalab.github.io/MinerU/reference/output_files/

## 2. 使用场景

### 原生文字版

- 三工具第一轮先运行。
- 只把有争议、不确定、source-only 内容块的页面批量送审。
- 禁止全文调用。
- 禁止逐页调用。

### 扫描版/混合来源

- 直接以 MinerU API VLM 模式作为主解析通道。
- 一次取得版面、Markdown/OCR 内容、图片、表格、公式。

## 3. 限制

- 单文件最大 200MB。
- 单文件最多 200 页。
- 超过限制时拆成多个合并 PDF。
- 每个批次必须保留原书页码映射。

## 4. 批量流程

1. 收集争议页或全部扫描/混排页。
2. 按原顺序合并成一个 PDF。
3. 超过 200 页时按 200 页分批。
4. 生成 `mineru_batch_manifest.json`。
5. 提交 API 任务。
6. 轮询直到完成。
7. 下载 ZIP 并解压。
8. 适配输出到 Canonical Block，并保留图片资源路径与批次页码映射。
9. 按谨慎投票规则写回。
10. 对批准为 `G` 的块按 `figure-assets.md` 决定是否采用 MinerU 图片；未通过门禁的块进入批准 bbox 裁切回退。
11. 未解决页进入第二轮整页 VLM。

## 5. 批次映射

```json
{
  "batch_id": "batch_001",
  "source_pdf": "book.pdf",
  "batch_pdf": "mineru_batch_001.pdf",
  "page_count": 200,
  "mapping": [
    {"batch_page": 1, "original_page": 14},
    {"batch_page": 2, "original_page": 346}
  ]
}
```

写回结果时必须通过映射恢复原书页码，禁止把批次页码当成原书页码。

## 6. 请求参数

关键参数：

```json
{
  "model_version": "vlm",
  "enable_formula": true,
  "enable_table": true,
  "language": "en",
  "is_ocr": false,
  "extra_formats": ["latex"]
}
```

扫描或混合来源文档是否需要 `is_ocr=true`，应根据文档探测结果决定；VLM 模式通常仍由模型完成内容识别。

## 7. API Key

- 从环境变量 `MINERU_API_TOKEN` 读取。
- 或由用户在当前会话临时提供。
- 不写入 Skill、脚本、日志、任务确认卡或交付物。
- 不在进度消息中回显。

## 8. 输出文件

| 文件 | 用途 | 坐标 |
|---|---|---|
| `layout.json` | 版面块、父子结构 | 通常为 PDF 点坐标；需用 `page_size` 校验 |
| `model.json` | 模型输出 | 0–1 归一化 |
| `content_list.json` | 扁平内容清单 | bbox 单位随版本变化，禁止直接当点坐标 |
| `content_list_v2.json` | 按页内容清单、图片路径 | bbox 单位随版本变化，禁止直接当点坐标 |
| `full.md` | Markdown/OCR 内容 | 文本 |
| `full.tex` | LaTeX 中间产物 | 不保证可直接作为成品 |
| `origin.pdf` | 原版 PDF | — |
| `images/` | 图、表、公式裁剪 | 文件 |

`images/` 中可能包含图、表、公式裁剪，不能把文件数量当图数量。只有 Canonical Block 已批准为 `G`，且通过 `figure-assets.md` 的类别、位置、覆盖、数量、跨页关系和分辨率门禁后，才能作为最终图片素材采用。

## 9. Canonical Block 适配

- 类别映射：`text→X`、`title→H`、`code→K`、`image→G`、`table→T`、`interline_equation→F`。
- 图注、表注、代码说明优先作为子块。
- 使用 `layout.json` 的 bbox 作为几何来源。
- 使用 `content_list_v2.json` 的图片路径作为候选素材来源，并记录到 `mineru_image_path`。
- 采用 MinerU 图片前计算并记录 SHA256；`images/` 中的表、公式、代码裁剪不得仅因文件存在就设为 `G`。
- 不直接使用 `content_list*.json` 的 bbox 作为点坐标。

## 10. 失败处理

- 提交失败：检查 Token、网络、文件大小和页数。
- 轮询超时：指数退避重试，最多 3 次。
- 部分完成：记录成功页，失败页单独成批重试，仍禁止逐页调用。
- ZIP 损坏：重新下载，不静默使用不完整结果。
- 输出缺文件：记录缺失项，进入降级评估；关键文件缺失时停止。
- API 不可用且任务依赖 MinerU：报告阻塞并询问用户，不得伪造解析成功。
