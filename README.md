# STM32 固件逆向分析工具

基于 Python 的 STM32 微控制器固件分析和逆向工具链。

## 项目目标

创建一个无需依赖 Ghidra 的轻量级固件分析工具，支持自动化批量分析和灵活扩展。

---

## 技术选型

### 编程语言

**Python + Rust 混合**

| 层级 | 技术 | 用途 |
|-----|------|------|
| 主框架 | Python | 工具脚本、自动化流程 |
| 核心引擎 | Rust (可选) | 高性能固件解析模块 |

**优势**：
- Python 生态丰富，快速开发
- Rust 提升性能，适合大规模固件解析
- 两者通过 FFI 或 subprocess 集成

---

### 固件解析

**ELF/Bin/Hex 解析**

| 工具 | 用途 |
|-----|------|
| `pyelftools` | ELF 格式解析 |
| `pwntools` | 架构/段/符号识别 |
| `binwalk` | 自动提取文件系统 |
| `IntelHex` | Intel Hex 格式支持 |

**STM32 特性检测**

```python
- 检测启动向量表 (Vector Table)
- 识别 STM32 系列型号 (STM32F1/F4/H7 等)
- 提取 Flash/RAM 配置
- 中断向量表解析
```

---

### 反汇编

**Capstone** - 轻量级反汇编引擎

| 特性 | 说明 |
|-----|------|
| 支持 ARM/Thumb 指令集 | STM32 使用 ARM Cortex-M |
| 多语言绑定 | Python API 友好 |
| 无外部依赖 | 可独立运行 |
| 高性能 | 适合大规模分析 |

**替代方案**：
- `keystone-engine` - 汇编引擎（用于补丁生成）
- `Zydis` - 另一个反汇编引擎选择

---

### 静态分析

**控制流分析 (CFG)**

| 工具 | 用途 |
|-----|------|
| `angr` | CFG 生成、符号执行 |
| `networkx` | 图数据结构（CFG 可视化） |

**符号恢复**

| 技术 | 说明 |
|-----|------|
| 字符串恢复 | 提取固件中的字符串 |
| 启发式规则 | 基于 STM32 HAL/LL 库识别 |
| 函数签名匹配 | 常用函数模式识别 |

**外设寄存器检测**

```python
- 识别 GPIO/UART/SPI/I2C 外设访问
- 检测中断服务函数 (ISR)
- 分析系统初始化序列
```

---

### 动态分析（可选）

**模拟执行**

| 工具 | 用途 |
|-----|------|
| `QEMU` | ARM Cortex-M 完整仿真 |
| `Unicorn Engine` | 轻量级 CPU 仿真 |
| `Panda` | 动态分析框架 |

**调试器**

```bash
# 硬件调试
OpenOCD + GDB + pwndbg/gef
```

---

### 交互和可视化

**命令行界面 (CLI)**

| 工具 | 用途 |
|-----|------|
| `Click` / `Typer` | 命令行框架 |
| `Rich` | 终端美化、进度条 |
| `Textual` | TUI 界面（可选）|

**数据导出**

| 格式 | 用途 |
|-----|------|
| JSON | 结构化数据交换 |
| Markdown | 生成分析报告 |
| GraphViz (DOT) | CFG 可视化 |

**图形界面（未来扩展）**

```python
# 可选：桌面应用
PyQt / PySide - 跨平台 GUI

# 可选：Web 界面
FastAPI + Three.js - 在线分析平台
```

---

## 技术路线

### 阶段 1：固件解析 (MVP)

```
固件文件 (.elf/.bin/.hex)
   ↓
检测格式
   ↓
提取二进制数据
   ↓
识别 STM32 系列
   ↓
输出基本信息
```

**功能**：
- [ ] 支持 ELF/Bin/Intel Hex 格式
- [ ] 检测 ARM/Thumb 指令集
- [ ] 识别 STM32 系列型号
- [ ] 提取段信息（代码段、数据段）
- [ ] 生成基础报告

**工具链**：
```python
pyelftools + capstone + binwalk
```

---

### 阶段 2：静态分析

```
固件二进制
   ↓
反汇编 (Capstone)
   ↓
控制流分析 (angr)
   ↓
字符串/资源提取
   ↓
生成分析报告
```

**功能**：
- [ ] 反汇编核心代码段
- [ ] 生成控制流图 (CFG)
- [ ] 字符串提取和分类
- [ ] 函数边界识别
- [ ] 外设寄存器访问检测
- [ ] 中断向量表解析
- [ ] 导出分析结果（JSON/Markdown/GraphViz）

**工具链**：
```python
capstone + angr + networkx + regex
```

---

### 阶段 3：符号恢复

```
反汇编代码
   ↓
启发式匹配
   ↓
与 STM32 HAL/LL 库对比
   ↓
生成符号表
```

**功能**：
- [ ] 基于字符串的符号恢复
- [ ] 常用函数模式识别（memcpy, printf, HAL_Init）
- [ ] 外设初始化序列识别
- [ ] 生成符号文件（可用于调试器）

---

### 阶段 4：动态分析（高级，可选）

```
固件 + QEMU 模拟
   ↓
加载到虚拟内存
   ↓
Hook 关键函数
   ↓
记录执行流
   ↓
分析行为
```

**功能**：
- [ ] QEMU 仿真支持
- [ ] 函数 Hook 和记录
- [ ] 内存访问追踪
- [ ] 外设模拟（UART, GPIO）

---

## 项目结构

```
stm32_reveng/
├── stm32_reveng/
│   ├── __init__.py
│   ├── core/               # 核心引擎
│   │   ├── __init__.py
│   │   └── firmware.py     # 固件基类
│   ├── parser/             # 固件解析
│   │   ├── __init__.py
│   │   ├── elf_parser.py   # ELF 解析
│   │   ├── bin_parser.py   # Binary 解析
│   │   └── hex_parser.py   # Intel Hex 解析
│   ├── disasm/            # 反汇编
│   │   ├── __init__.py
│   │   ├── capstone_engine.py
│   │   └── keystone_engine.py
│   ├── analysis/          # 静态分析
│   │   ├── __init__.py
│   │   ├── cfg.py         # 控制流图
│   │   ├── strings.py     # 字符串提取
│   │   ├── symbols.py     # 符号恢复
│   │   └── peripherals.py # 外设检测
│   ├── emulation/          # 动态分析（可选）
│   │   ├── __init__.py
│   │   └── unicorn_wrapper.py
│   ├── reporters/          # 报告生成
│   │   ├── __init__.py
│   │   ├── json_report.py
│   │   ├── md_report.py
│   │   └── dot_report.py
│   └── utils/             # 工具函数
│       ├── __init__.py
│       └── stm32_detect.py # STM32 系列识别
├── cli.py                # 命令行接口
├── requirements.txt
└── README.md
```

---

## 关键依赖

```txt
# 固件解析
pyelftools>=0.30
pwntools>=4.12
binwalk>=2.4
IntelHex>=2.3

# 反汇编
capstone>=5.0
keystone-engine>=0.9.2

# 静态分析
angr>=9.2
networkx>=3.2

# 可视化
graphviz>=0.20
rich>=13.0

# 命令行
click>=8.1
```

---

## MVP 功能清单

- [x] 项目初始化和依赖规划
- [ ] 固件格式检测 (ELF/Bin/Intel Hex)
- [ ] STM32 系列识别
- [ ] 反汇编核心代码段
- [ ] 字符串提取
- [ ] 基础报告生成（JSON/Markdown）
- [ ] CLI 命令行接口

---

## 未来扩展

### 集成 Ghidra（可选）

```python
# 后期可选集成
if ghidra_available:
    decompiled = ghidra_decompile(address)
    report.add(decompiled)
```

### Web 界面

```python
# 在线分析平台
FastAPI + React/Vue
```

### 插件系统

```python
# 支持自定义分析插件
class AnalysisPlugin:
    def analyze(self, firmware): ...
```

---

## 使用示例

```bash
# 基础分析
stm32_reveng analyze firmware.bin

# 生成详细报告
stm32_reveng analyze firmware.bin --report json --output report.json

# 字符串提取
stm32_reveng strings firmware.bin --min-len 4

# 生成控制流图
stm32_reveng cfg firmware.bin --func 0x08000100 --output cfg.dot
```

---

## 许可证

MIT License
