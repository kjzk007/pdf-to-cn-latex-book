# 任务确认卡

## 用途

在正式解析、安装环境、调用外部 API 之前，先把用户目标固定下来。该文件是所有文档类型的第一个执行步骤。

## 执行顺序

1. 读取用户提供的 PDF 路径或附件。
2. 只做只读基础探测：文件是否存在、页数、是否加密、文件大小。
3. 询问用户下列问题。
4. 填写任务确认卡。
5. 展示任务确认卡，等待用户明确确认。
6. 用户确认前，不安装、不上传、不解析、不翻译。

如果用户不知道内容类型，Agent 可在只读探测后给出建议类型，但仍需用户确认，不得自行默认。

## 必问问题

- 翻译方向是什么？
- 中文 only 还是双语对照？
- 全文翻译还是指定页/指定章节？
- 内容类型是学术论文、结构化出版书、杂志/设计型文档，还是不确定？
- 输出形态是 LaTeX 重排，还是保留原版结构？
- 是否允许调用 MinerU 精准解析 API？文档是否可以上传到外部服务？
- 是否有保密、页数、文件大小、截止时间限制？
- 杂志/设计型文档是否需要生成分类 PDF；非杂志文档跳过此项。
- 是否有指定术语表、模板、字体、参考文献样式？
- Graph 类结构图是否允许 TikZ 重绘？询问时必须说明“不建议，大量图片场景下容易出错”。

## 任务确认卡模板

```yaml
task:
  source_file: ""
  source_pages: null
  encrypted: false
  translation_direction: "英文 → 中文"
  language_output: "中文 only | 双语对照"
  scope: "全文 | 指定页 | 指定章节"
  content_type: "学术论文 | 结构化出版书 | 杂志/设计型文档 | 待确认"
  output_mode: "LaTeX 重排 | 保留原版结构"
  required_deliverables:
    - 中文 PDF
    - 可编译 LaTeX 源码
  optional_deliverables: []
  external_api_allowed: false
  confidentiality_limit: ""
  deadline: ""
  template: ""
  glossary: ""
  graph_redraw: "不重绘 | 询问后重绘"
  user_confirmed: false
```

## 示例

```yaml
task:
  source_file: "book.pdf"
  source_pages: 320
  encrypted: false
  translation_direction: 英文 → 中文
  language_output: 中文 only
  scope: 全文
  content_type: 结构化出版书
  output_mode: LaTeX 重排
  required_deliverables: [中文 PDF, 可编译 LaTeX 源码]
  optional_deliverables: [QA 报告, 术语表]
  external_api_allowed: true
  confidentiality_limit: 仅用于争议页批量复核
  graph_redraw: 不重绘
  user_confirmed: true
```

## 暂停条件

- 用户未确认任务确认卡。
- 用户未说明中文 only 或双语对照。
- 内容类型无法判断且用户未确认。
- 外部 API 许可不明确。
- 输出形态与用户目标冲突。
