# 操作系统检测与平台依赖矩阵

## 1. 目的

本文件规定 `pdf-to-cn-latex-book` 在 Linux、Windows、macOS 上的环境预检、隔离安装和版本契约。目标是把“模型版本固定”扩展为“版本＋平台安装路径固定”，避免 Agent 在另一台电脑上照搬 Linux 命令或静默替换依赖。

## 2. 强制检测

正式解析前运行：

```bash
python3 scripts/detect_environment.py --json environment_preflight.json --pretty
```

Windows 使用：

```powershell
py -3 scripts/detect_environment.py --json environment_preflight.json --pretty
```

脚本只读，不安装、不升级、不修改环境。必须记录：

- `os_family`：`linux`、`windows`、`darwin` 或 `unknown`。
- Python 版本、可执行文件、是否在虚拟环境。
- 包实际版本与固定版本是否一致。
- XeLaTeX/LuaLaTeX、Pygments、字体检测命令是否存在。
- 必需字体是否可见。
- 当前平台的验证状态。

`unknown` 平台或检测失败时停止，不得猜测平台。

## 3. 固定版本契约

以下版本跨平台保持不变；平台差异只允许出现在解释器、虚拟环境、安装命令、wheel 通道、TeX 发行版和字体安装方式上。

| 依赖 | 固定版本 | 用途 |
|---|---|---|
| Python | 已验证基线 `3.12.11` | 运行环境；其他版本必须额外冒烟测试 |
| PyMuPDF | `2.2` | PDF 读取、坐标、渲染 |
| Pillow | `10.4.0` | 图像处理 |
| requests | `2.34.2` | MinerU API |
| Pygments | `2.21.0` | minted 代码高亮 |
| doclayout-yolo | `0.0.4` | DocLayout-YOLO |
| pymupdf-layout | `2.2` | PyMuPDF-Layout 发行包 |
| pymupdf4llm | `2.2` | PyMuPDF-Layout 实际导入模块 |
| transformers | `5.27.0` | Heron-101 加载与推理 |
| torch | `2.15.0+cpu` | YOLO/Heron 推理后端；macOS 见平台说明 |
| safetensors | `0.8.0` | 模型权重加载 |
| huggingface-hub | `2.6.0` | 固定 revision 权重下载 |

版本不匹配时，先报告再处理；禁止 Agent 为了“能跑通”静默升级、降级或换包。某平台没有对应固定 wheel 时，停止并报告，不得把“最新版”当替代品。

## 4. 平台矩阵

| 项目 | Linux | Windows | macOS |
|---|---|---|---|
| 解释器 | `python3` | `python` 或 `py -3` | `python3` |
| 虚拟环境 | `python3 -m venv .venv` | `py -3 -m venv .venv` | `python3 -m venv .venv` |
| 激活 | `source .venv/bin/activate` | `.venv\Scripts\Activate.ps1` | `source .venv/bin/activate` |
| PyTorch CPU | `torch==2.15.0+cpu`，PyTorch CPU index | `torch==2.15.0+cpu`，PyTorch CPU index | `torch==2.15.0`，官方 wheel；需冒烟测试 |
| TeX | TeX Live | MiKTeX 或 TeX Live | MacTeX 或 TeX Live |
| 字体 | fontconfig、系统字体目录 | Windows 字体目录或 MiKTeX 字体管理 | fontconfig、用户字体目录 |
| 命令检查 | `which`、`kpsewhich` | `where`、MiKTeX 路径 | `which`、`kpsewhich` |
| HuggingFace 缓存 | `~/.cache/huggingface` | `%USERPROFILE%\.cache\huggingface` | `~/.cache/huggingface` |
| Token 临时文件 | 权限 `600` | 优先环境变量；文件需限制 ACL | 权限 `600` |
| 当前验证状态 | 已验证 | 需独立冒烟测试 | 需独立冒烟测试 |

Linux 跑通不代表 Windows/macOS 跑通。每个新平台首次使用必须完成第 7 节冒烟测试并记录结果。

## 5. Linux 安装路径

在独立虚拟环境中执行：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install torch==2.15.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip install \
  PyMuPDF==2.2 \
  Pillow==10.4.0 \
  requests==2.34.2 \
  Pygments==2.21.0 \
  doclayout-yolo==0.0.4 \
  pymupdf-layout==2.2 \
  pymupdf4llm==2.2 \
  transformers==5.27.0 \
  safetensors==0.8.0 \
  huggingface-hub==2.6.0
```

TeX 与字体按当前 Linux 发行版安装；必须确保 `xelatex`、`pygmentize`、`kpsewhich` 可执行，且第 6 节字体可被 fontconfig 发现。

## 6. Windows 安装路径

在 PowerShell 中执行：

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install torch==2.15.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip install `
  PyMuPDF==2.2 `
  Pillow==10.4.0 `
  requests==2.34.2 `
  Pygments==2.21.0 `
  doclayout-yolo==0.0.4 `
  pymupdf-layout==2.2 `
  pymupdf4llm==2.2 `
  transformers==5.27.0 `
  safetensors==0.8.0 `
  huggingface-hub==2.6.0
```

额外要求：

- 安装 MiKTeX 或 TeX Live，并把 `xelatex`、`pygmentize` 加入 PATH。
- 安装 TeX Gyre、Noto CJK 和 DejaVu 字体；仅把字体文件放进任意目录不算完成，必须让 TeX 与字体系统能找到。
- 如果 PowerShell 禁止激活脚本，使用 `py -3` 直接运行脚本，或按用户安全策略处理；不得关闭系统安全机制。
- MinerU Token 优先使用用户级环境变量，不写入命令行、日志或仓库。

## 7. macOS 安装路径

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install torch==2.15.0
python -m pip install \
  PyMuPDF==2.2 \
  Pillow==10.4.0 \
  requests==2.34.2 \
  Pygments==2.21.0 \
  doclayout-yolo==0.0.4 \
  pymupdf-layout==2.2 \
  pymupdf4llm==2.2 \
  transformers==5.27.0 \
  safetensors==0.8.0 \
  huggingface-hub==2.6.0
```

macOS 的 PyTorch wheel 命名与 Linux/Windows 不同，不使用 `+cpu` 后缀。若 `2.15.0` 无可用 wheel，停止报告，不得自动换成其他版本。MacTeX/TeX Live 与字体安装后同样执行冒烟测试。

## 8. 每平台冒烟测试

完成安装后必须执行：

1. 重新运行 `detect_environment.py`，确认固定版本全部匹配。
2. 加载 DocLayout-YOLO，确认 10 类且权重 SHA256 正确。
3. 加载 Heron-101，确认 17 类并对一页推理。
4. 调用 PyMuPDF-Layout，确认输出 `pages[].boxes`。
5. 编译一个最小 XeLaTeX 文档，包含中文、minted 代码和一张图片。
6. 将平台、实际版本、命令路径、字体结果和冒烟测试结果写入 `environment_preflight.json`。

任一步失败即停止正式处理，不得静默降级为单工具、旧模型或模糊版本。
