# STM32 固件逆向分析工具

基于 Python 的 STM32 微控制器固件分析和逆向工具链。

## 项目目标

创建一个无需依赖 Ghidra 和动态模拟的轻量级固件分析工具，结合静态分析和 LLM 辅助分析，支持自动化批量分析。

> **设计理念**：在 LLM 时代，静态分析 + LLM 理解足以覆盖大部分逆向场景，动态模拟仅在特定时序敏感场景中使用。

---

## 技术选型

### 编程语言

**Python（主框架）**

| 优势 | 说明 |
|-----|------|
| 生态丰富 | 大量二进制分析库 |
| 快速开发 | 适合工具脚本 |
| LLM 集成 | 易于调用 OpenAI/Claude/本地模型 API |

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

---

### 静态分析

**控制流分析 (CFG)**

| 工具 | 用途 |
|-----|------|
| `angr` | CFG 生成、基础符号执行 |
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

### LLM 辅助分析（核心创新）

**为什么需要 LLM？**

| 传统动态分析 | LLM 时代 | 优势 |
|------------|-----------|------|
| QEMU 模拟耗时 | 静态分析 + LLM 理解 | ⚡ 速度快 100-1000 倍 |
| 需要编写大量 Hook | LLM 自动识别模式 | 🤖 自动化程度高 |
| 路径爆炸问题 | 上下文理解能力强 | 🎯 覆盖更全面 |
| 难以模拟外设 | 代码模式识别即可 | 💰 无需硬件模拟 |

**LLM 功能**

```python
class LLMAnalyzer:
    """LLM 辅助分析引擎"""

    def summarize_function(self, asm_code, context):
        """生成函数摘要"""
        prompt = f"""
        分析以下 ARM 汇编代码，生成摘要：
        {asm_code}

        上下文：{context}

        请识别：
        1. 函数主要功能
        2. 使用的寄存器和外设
        3. 潜在的安全问题
        """
        return self.llm.generate(prompt)

    def detect_protocol(self, strings, code_patterns):
        """检测通信协议"""
        prompt = f"""
        基于以下字符串和代码模式，识别通信协议：
        字符串：{strings}
        代码特征：{code_patterns}
        """
        return self.llm.generate(prompt)

    def generate_report(self, analysis_result):
        """生成结构化分析报告"""
        prompt = f"""
        整合以下分析结果，生成专业报告：
        {analysis_result}

        报告应包含：
        1. 固件概述
        2. 关键功能分析
        3. 潜在风险点
        """
        return self.llm.generate(prompt)
```

**支持的 LLM**

| LLM | 用途 | 推荐场景 |
|-----|------|---------|
| GPT-4 | 强大的代码理解 | 复杂逻辑分析 |
| Claude | 精确的模式识别 | 协议逆向 |
| 本地模型 (Llama) | 隐私保护 | 敏感固件分析 |

---

### 动态分析（实验性，可选）

**注意**：动态分析仅在以下场景中使用

| 场景 | 必要性 | 替代方案 |
|-----|-------|---------|
| 通用逻辑分析 | ❌ 不需要 | 静态分析 + LLM |
| 协议逆向 | ❌ 不需要 | 字符串 + 代码模式 + LLM |
| 漏洞挖掘 | ⚠️ 部分需要 | 静态模式匹配 + LLM |
| 加密算法识别 | ❌ 不需要 | 常量识别 + SMT 求解器 |
| **时序敏感攻击** | ✅ 需要 | 真实硬件或精确模拟 |
| **硬件漏洞利用** | ✅ 需要 | 物理设备 |

**动态分析工具（可选）**

| 工具 | 用途 |
|-----|------|
| `QEMU` | ARM Cortex-M 完整仿真 |
| `Unicorn Engine` | 轻量级 CPU 仿真 |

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

### 阶段 4：LLM 辅助分析（核心创新）

```
反汇编代码 + 字符串 + CFG
   ↓
LLM 理解和总结
   ↓
生成智能报告
   ↓
交互式问答
```

**功能**：
- [ ] LLM API 集成（OpenAI/Claude/本地模型）
- [ ] 代码片段智能摘要
- [ ] 自动生成分析报告
- [ ] 协议识别
- [ ] 潜在漏洞检测
- [ ] 问答系统（针对固件代码提问）

**工具链**：
```python
openai + anthropic + ollama (本地模型)
```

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
│   ├── llm/               # LLM 辅助分析（核心）
│   │   ├── __init__.py
│   │   ├── analyzer.py    # LLM 分析引擎
│   │   ├── prompts.py     # 提示词模板
│   │   └── providers.py   # LLM 提供商适配
│   ├── advanced/          # 高级功能（实验性）
│   │   ├── __init__.py
│   │   └── emulation.py  # QEMU/Unicorn 封装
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

# LLM 集成
openai>=1.0      # OpenAI GPT
anthropic>=0.18   # Claude
ollama>=0.1      # 本地模型（可选）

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

### 插件系统

```python
# 支持自定义分析插件
class AnalysisPlugin:
    def analyze(self, firmware): ...
```

### Web 界面

```python
# 在线分析平台
FastAPI + React/Vue + LLM 实时分析
```

### 本地 LLM 支持

```python
# 使用 Ollama 运行本地模型
llm = LLMAnalyzer(provider="ollama", model="llama2:13b")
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

# LLM 辅助分析
stm32_reveng llm firmware.bin --function 0x08000100 --model gpt-4

# 交互式问答
stm32_reveng chat firmware.bin
> 这个函数在做什么？
> 有哪些安全风险？
```

---

## 性能对比

| 分析类型 | 传统动态模拟 | LLM 辅助静态分析 | 速度提升 |
|---------|------------|----------------|---------|
| 函数摘要 | 数分钟 | 数秒 | 100-1000x |
| 协议识别 | 数小时 | 数十秒 | 100x |
| 符号恢复 | 人工数天 | 自动数十秒 | 10000x |
| 批量分析 | 不可行 | 完全自动化 | ∞ |

---

## 许可证

MIT License
