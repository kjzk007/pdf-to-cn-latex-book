# 图片素材采用与 bbox 裁切回退

## 1. 目标

在保证图区语义正确、内容完整的前提下，优先复用 MinerU 已裁好的图片资源；只有 MinerU 缺图、裁错对象、拆错子图、跨页不完整或与 Canonical Block 不一致时，才使用已批准的 VLM/Canonical bbox 从原 PDF 渲染。

本文件不引入第二套版面识别。类别、图区边界、图号映射和跨页关系仍由 Canonical Block 决定；MinerU 图片只是候选素材。

## 2. 两个批准状态

每个最终作为图片交付的 `G` 块必须同时具有：

- `crop_approved: true`：Canonical 语义图区已经批准。即使最终使用 MinerU 图片，也必须保留批准 bbox 作为审计与回退坐标。
- `asset_approved: true`：最终图片素材已经批准。`asset_source` 只能是 `mineru` 或 `bbox`。

建议字段：

```json
{
  "class": "G",
  "bbox": [104.0, 443.0, 466.0, 598.0],
  "crop_approved": true,
  "asset_source": "mineru",
  "asset_approved": true,
  "mineru_image_path": "result/images/fig_9_41.png",
  "mineru_image_sha256": "<sha256>",
  "merge_group": null,
  "merge_order": null,
  "asset_note": "三方类别与位置一致；整页VLM确认图片完整。"
}
```

`asset_source: "bbox"` 时，`mineru_image_path` 可为空，最终素材由 `scripts/render_crops.py` 从批准 bbox 渲染。

## 3. MinerU 图片优先的门禁

只有全部满足以下条件，才能设置 `asset_source: "mineru"` 和 `asset_approved: true`：

1. Canonical Block 的最终类别为 `G`，且 `crop_approved: true`。
2. MinerU 在同一页输出图片块或图片资源，且与 Canonical 图区位置一致。
3. 类别一致：内部版面分析、MinerU 和必要的风险 VLM 都认为该区域是图片，而不是表格、代码、公式或正文。
4. 覆盖关系一致：MinerU 图片没有明显少截、多截、只覆盖半张图、混入正文/习题/相邻图，或把图注作为图片内容。
5. 数量关系一致：多子图、跨页图、重复图没有被错误合并、去重或拆散。
6. 分辨率满足交付要求，文件存在且可解码；记录 SHA256。
7. 高风险页已由具有视觉能力的整页 VLM 确认；低风险页至少完成位置、尺寸和覆盖关系检查。

MinerU `images/` 中可能包含表格、公式、代码或装饰裁剪，不能仅凭文件存在就采用。

## 4. 推荐决策表

| Canonical 结论 | MinerU 结果 | 处理 |
|---|---|---|
| G | 有对应图片且门禁通过 | 直接采用 MinerU 图片 |
| G | 未检出图片 | 保留 G；走批准 bbox 裁切 |
| G | 有图片但少截、多截、混入文字、拆图或跨页不完整 | 整页 VLM 复核；确认问题后用批准 bbox 裁切 |
| G | 图片与 Canonical 位置无法可靠对应 | 进入 VLM/人工复核，不猜映射 |
| T/K/F/X | MinerU 输出图片 | 不因 MinerU 有图片就改类别；按 Canonical 类别重建，或进入风险复核 |
| 有争议 | 任意 | 先完成 Canonical 仲裁，再决定素材来源 |

## 5. 执行脚本

将已批准的 `G` 块导出为 CSV，至少包含：

```text
page_index,block_id,x0,y0,x1,y1,file,crop_approved,asset_source,asset_approved,mineru_image_path,merge_group,merge_order
```

运行：

```bash
python3 scripts/select_figure_assets.py \
  --blocks approved_figures.csv \
  --mineru-root result \
  --out-assets book/figs \
  --bbox-csv bbox_figures.csv \
  --manifest book/figs/asset_manifest.csv
```

脚本只做确定性分流：

- `asset_source=mineru`：检查批准状态、文件存在和 SHA256（可选），复制到目标路径并记录来源。
- `asset_source=bbox`：写入 `bbox_figures.csv`，随后交给 `render_crops.py`。
- 未批准、来源非法、MinerU 文件缺失或哈希不符：停止，不静默回退。

脚本不分类、不判断图区边界、不评估图片质量。

## 6. bbox 回退

```bash
python3 scripts/render_crops.py \
  --pdf book.pdf \
  --blocks bbox_figures.csv \
  --out book/figs \
  --dpi 300 \
  --manifest book/figs/render_manifest.csv
```

跨页图使用多个批准矩形，保留 `merge_group` 和 `merge_order`；渲染器只分别输出，不自动拼接。最终合并方案必须来自 Canonical Block/VLM。

## 7. 最终复核

无论素材来自 MinerU 还是 bbox，都把最终图片放回整页上下文复核：

- 是否少截、切边、混入正文/习题/相邻图。
- 图注是否仍由 LaTeX 重排，没有被烧进图片。
- 多子图、跨页图、重复图数量是否正确。
- 与旧译稿或重建稿的图号映射是否一致。

复核由具有视觉能力的整页 VLM 或人工完成，不使用自动裁图识别脚本替代。
