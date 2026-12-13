# 环境能力预检

## 用途

任务确认卡确认后、正式处理前，检查当前 Agent 是否具备完成该任务所需能力。环境缺失时不得静默安装或静默降级。

## 检查清单

### 0. 操作系统与平台契约

正式检查包和命令前，先运行：

```bash
python3 scripts/detect_environment.py --json environment_preflight.json --pretty
```

Windows 使用 `py -3`。读取 `os-environment.md`，按检测出的 `os_family` 选择 Linux、Windows 或 macOS 的安装与验证路径。禁止把 Linux 命令、路径或验证结果直接套用到 Windows/macOS。

### PDF 与图像

- Python 3。
- PyMuPDF。
- Pillow。
- requests（MinerU API 脚本）。
- 足够的磁盘空间和内存。

### 版面分析

读取 `layout-tools.md`，按其中的固定契约检查，不得只检查工具名或做模糊的 import 测试。

- DocLayout-YOLO 0.0.4 + 指定 DocStructBench 权重与 SHA256。
- Docling Heron-101 指定仓库与 revision，能够加载 17 类模型。
- PyMuPDF-Layout 2.2（实际导入模块为 `pymupdf4llm`）。
- Canonical Block 对齐脚本或等价实现。

### 外部服务

- MinerU 精准解析 API Token。
- 整页 VLM 能力（执行复核的模型必须具有视觉能力）。
- 网络访问许可。

### LaTeX

- XeLaTeX 或 LuaLaTeX。
- ctex。
- minted 与 Pygments。
- 中文字体。
- 常用宏包：booktabs、tabularx、longtable、multirow、adjustbox、fancyvrb。

## 检查命令示例

```bash
python3 scripts/detect_environment.py --json environment_preflight.json --pretty
python3 -c "import pymupdf, PIL, requests; print('pdf/image/api ok')"
python3 -c "import pygments; print('pygments', pygments.__version__)"
xelatex --version
kpsewhich ctexbook.sty
kpsewhich minted.sty
```

Windows 将 `python3` 替换为 `py -3`，并用 `where xelatex`、`where pygmentize` 或 MiKTeX 路径检查替代不适用的 POSIX 命令。三工具环境按 `layout-tools.md` 的固定契约检查。必须记录实际包版本、模型仓库、revision、权重 SHA256 和冒烟测试结果；不得假设所有 Agent 使用相同路径或相同平台。

## 缺环境时的报告模板

```text
当前环境缺少：<能力/包/模型>
计划安装：<包或模型>
预计磁盘占用：<大小>
安装位置：<路径>
可能影响：<哪些步骤>
```

然后给用户三个选项：

1. 同意安装。
2. 不安装。
3. 用户填空回答。

## 用户选择“不安装”

- 不继续安装。
- 明确说明阻塞步骤。
- 让用户选择替代方案或暂停。
- 不得把缺少关键能力的输出标记为最终成品。

## API Key 规则

- 优先从环境变量读取，例如 `MINERU_API_TOKEN`。
- 用户临时提供时只保存在当前会话或权限 600 的临时文件中。
- 不写入 Skill、脚本、日志、任务确认卡或交付物。
- 不在命令行参数、错误信息或进度消息中回显 Key。

## 预检记录

保存 `environment_preflight.json`，记录：

- 检查时间。
- `os_family`、平台、架构、Python 版本与虚拟环境状态。
- 已具备能力。
- 缺失能力。
- 用户安装决定。
- 实际安装位置。
- 实际包版本、模型仓库、revision、权重 SHA256。
- 命令路径与字体检测结果。
- 当前平台验证状态：Linux 已验证；Windows/macOS 必须记录独立冒烟测试结果。
- 安装后的版本与冒烟测试结果。
