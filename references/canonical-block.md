# Canonical Block、对齐与仲裁

## 1. 坐标契约

所有 Canonical Block 使用：

- 坐标系：PDF 页面坐标。
- 原点：页面左上角。
- 单位：pt。
- bbox：`[x0, y0, x1, y1]`。
- 页面尺寸：`[width, height]`。
- 页码：同时记录 0-based `page_index` 和用户可见的 `original_page_number`。

MinerU 输出适配：

- `layout.json`：通常为 PDF 点坐标；适配前必须用该页 `page_size` 校验，不能盲信坐标单位。
- `model.json`：0–1 归一化坐标，需要乘页面宽高。
- `content_list.json` / `content_list_v2.json`：bbox 单位可能随 MinerU 版本变化（实测见过约为点坐标 2 倍），不能直接当点坐标；必须用 `page_size` 和已知块反推缩放，或直接忽略其 bbox。
- `content_list_v2.json`：图片路径有效，但 bbox 仍需转换或忽略。

## 2. 类别

| 代码 | 类别 |
|---|---|
| X | 正文文本 |
| H | 标题 |
| K | 代码 |
| F | 公式 |
| T | 表格 |
| G | 图片/Graph/Picture 图区 |
| M | 页眉、页脚、页码、边注等辅助区 |

图注、表注、代码说明、脚注优先作为对应父块的子块，不强行并入正文。

## 3. Schema 示例

```json
{
  "page_index": 0,
  "original_page_number": 1,
  "page_size": [595.0, 842.0],
  "block_id": "p0001_b003",
  "parent_id": null,
  "children": [],
  "class": "K",
  "bbox": [34.0, 30.0, 398.0, 611.0],
  "reading_order": 3,
  "text": "template <typename Comparable> ...",
  "image_path": null,
  "source_votes": {
    "yolo": "K",
    "heron": "K",
    "pymupdf": "K",
    "mineru": null
  },
  "status": "consensus",
  "crop_approved": false,
  "asset_source": null,
  "asset_approved": false,
  "mineru_image_path": null,
  "mineru_image_sha256": null,
  "merge_group": null,
  "merge_order": null,
  "provenance": [
    {"tool": "heron", "raw_type": "code", "raw_bbox": [34, 30, 398, 611]}
  ],
  "evidence_level": "high",
  "notes": []
}
```

## 4. 对齐规则

### 4.1 块粒度

- 一个工具的块可能对应另一个工具的多个块。
- 使用 IoU、包含率和中心距离做一对多、多对一匹配。
- 不因粒度不同直接判冲突。

### 4.2 区域树

- 粗 text 父框同时覆盖多种语义子区时，父框弃权。
- 图表/公式父区可继承 text、caption、footnote 子块。
- 反向不成立：text 子块不能吞并图表/公式父区。
- 保留 parent_id 和 children，避免扁平化后误判。

### 4.3 非对称包含

- 大框包含小框不等于同类。
- 包含关系必须结合类别和语义层级。
- 图区包含图注是合法父子关系；正文包含代码区通常是冲突。

## 5. 状态

- `consensus`：内部工具一致。
- `majority`：内部多数一致。
- `conflict`：工具间冲突。
- `source_only`：只有一个工具检出。
- `heron_code_ambiguous`：Heron 同 bbox 同时给出 text/code，且其他工具倾向 text。
- `mineru_resolved`：MinerU 外部专家按谨慎规则解决。
- `vlm_resolved`：第二轮整页 VLM 解决。
- `rejected`：确认是噪声或误检。

## 6. 投票与仲裁

### 6.1 原生文字版第一轮

- 三工具一致：放行。
- 2:1：多数方为第一轮结论；若属于已知高风险模式，仍可进入复核。
- 1:1:1 或无法对齐：标记冲突。
- 单工具内容块：标记 source_only。
- Heron 同 bbox 同时输出高重叠 text/code，且 YOLO、PyMuPDF 都判 text：标记 `heron_code_ambiguous`，不得自动执行 code 优先。

### 6.2 MinerU 外部专家

只对争议页批量调用，不全文调用。

硬规则：MinerU 必须至少得到一个内部工具支持，不能一票推翻内部多数意见。

谨慎通过条件：

1. MinerU 结果坐标适配成功。
2. MinerU 与至少一个内部工具支持同一类别。
3. 几何校验通过。
4. 无高风险模式。
5. 不是 MinerU 单独提出、内部工具完全不支持的新类别。

典型情况：

- 内部 `{X:2, K:1}`，MinerU=X：通过。
- 内部 `{X:2, K:1}`，MinerU=K：不通过，进入第二轮。
- 内部 `{T:1, K:1, X:1}`，MinerU=T：T 属高风险类，还需几何校验和无裁图风险，否则进入第二轮。
- 内部只有一个工具检出 G，MinerU 独立检出 G 且坐标吻合：可合并。
- 内部只有一个工具检出 G，MinerU 未检出：不能直接删除，进入复核。

### 6.3 第二轮整页 VLM

必须满足：

- 输入整页，不只看冲突局部。
- 输出整页所有 Canonical Block。
- 写回整页所有块，不仅修冲突块。
- 保留原始值和修订值。
- 裁剪后再做一次整页基准校验。

## 7. 几何校验

- bbox 在页面内，面积大于 0。
- 页面尺寸和坐标单位一致。
- 块覆盖合理，无无法解释的大片空洞。
- 父子关系合理，无不合理重叠。
- 单栏/双栏阅读顺序正确。
- 图区、表区、代码区边界完整。
- 裁图不切树根、表头、数据列，不混入正文、习题或相邻图。
- 最终裁剪框放回整页复核。

仲裁阶段可把同一基线上的 x 簇数量、相对版心宽度、父子关系作为几何证据：多簇行优先考虑表格/单元行，单簇满宽行优先考虑正文。这些只用于 Canonical Block 仲裁，不构成裁图层脚本规则。

几何校验不能替代语义复核。例如表格被拆成 text、正文被误判 code，仍需要 VLM 或人工判断。

## 8. 图区批准、图片素材采用与裁图执行契约

- `G` 块的 bbox 是语义图区的唯一坐标来源。仲裁状态与批准状态分离：只有 `crop_approved: true` 的块才能进入图片素材流程；`majority` 本身不等于已批准。
- 最终图片素材还必须 `asset_approved: true`，并明确 `asset_source: "mineru" | "bbox"`。`crop_approved` 保留批准 bbox 作为审计和回退坐标，不要求最终素材一定由该 bbox 渲染。
- 优先采用 MinerU 已裁图片，但必须按 `figure-assets.md` 检查类别、位置、覆盖、数量、跨页关系和分辨率。MinerU 图片不能覆盖 Canonical Block 的类别、边界或图号映射。
- MinerU 缺图、裁错对象、拆错子图、跨页不完整或无法可靠对应时，使用批准 bbox 从原 PDF 渲染。
- 仲裁完成后，禁止再用脚本从原始 PDF 重新识别图题、正文、阅读顺序或图区；禁止用第二套分类结果覆盖 Canonical Block。
- 素材分流和裁图工具只做确定性操作：复制已批准 MinerU 图片，或按已批准 bbox 输出 PNG。它们不分类、不定界、不裁剪修正、不输出 A/B/W 评分。
- bbox 不确定时，返回本轮版面仲裁或整页 VLM；不要通过逐图阈值补丁强行放行。
- 图注、表注、代码说明、脚注作为对应父块的子块处理；文字型图注由 LaTeX 重排，不留在图片里。
- 纯文字表格归 `T`，图片形式代码归 `K`，不得为了套用图片素材流程改成 `G`。
- 跨页图不使用单个跨页 bbox，而应表示为多个已批准矩形，并记录 `merge_group` 与 `merge_order`。素材分流和渲染器分别输出每页矩形；后续严格按合并方案组合，不在渲染阶段猜测拼接边界。
- 最终质量复核使用整页上下文：把最终图片放回原页位置，检查是否混入正文、习题、相邻图或发生切边。该复核由具有视觉能力的整页 VLM 或人工完成，不使用自动裁图识别脚本替代。
