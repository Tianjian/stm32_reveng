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
pyelftools>=0.29
IntelHex>=2.3

# binwalk (可选，通过系统包管理器或 pip 安装)
# Ubuntu/Debian: sudo apt install binwalk
# macOS: brew install binwalk
# pip: pip install binwalk

# 反汇编
capstone>=5.0

# 静态分析
angr>=9.2
networkx>=3.0

# LLM 集成（可选）
openai>=1.0      # OpenAI GPT
anthropic>=0.18   # Claude
ollama>=0.1      # 本地模型

# 可视化
graphviz>=0.20
rich>=13.0

# 命令行
click>=8.1

# 动态模拟（可选，实验性）
unicorn>=2.0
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
# 使用虚拟环境中的 Python
/home/toby/Code/venv_reveng/bin/python cli.py analyze firmware.bin

# 或先激活虚拟环境
source /home/toby/Code/venv_reveng/bin/activate

# 基础分析
python cli.py analyze firmware.bin

# 生成详细报告
python cli.py analyze firmware.bin --report json --output report.json

# 字符串提取
python cli.py strings firmware.bin --min-len 4

# 生成控制流图
python cli.py cfg firmware.bin --address 0x08000100 --output cfg.dot

# LLM 辅助分析（OpenAI）
python cli.py llm firmware.bin --llm openai --address 0x08000100

# LLM 辅助分析（通用 API，如 DeepSeek）
python cli.py llm firmware.bin --llm generic --api-url https://api.deepseek.com/v1 --api-key YOUR_KEY --llm-model deepseek-chat --address 0x08000100

# **反编译为 C 语言**
python cli.py decompile firmware.bin --llm openai --address 0x08000100 --output decompiled.c

# 交互式问答
python cli.py chat firmware.bin --llm openai
> 这个函数在做什么？
> 有哪些安全风险？
> 能否生成 C 代码？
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

## 配置方法

### 环境配置

#### 1. 创建虚拟环境

```bash
# 创建虚拟环境
python3 -m venv /home/toby/Code/venv_reveng

# 激活虚拟环境
source /home/toby/Code/venv_reveng/bin/activate  # Linux/Mac
# 或
/home/toby/Code/venv_reveng/bin/Scripts/activate  # Windows
```

#### 2. 安装 Python 依赖

```bash
# 安装核心依赖（使用虚拟环境中的 pip）
pip install -r requirements.txt

# 或直接使用虚拟环境的 python
/home/toby/Code/venv_reveng/bin/pip install -r requirements.txt
```

#### 2. LLM API 配置（可选）

**OpenAI:**
```bash
export OPENAI_API_KEY="sk-..."
```

**Anthropic Claude:**
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

**Ollama（本地模型）:**
```bash
# 启动 Ollama 服务
ollama serve

# 拉取模型
ollama pull llama2:13b
ollama pull codellama:7b
```

**通用 OpenAI 兼容 API:**
```bash
# 通过命令行参数
python cli.py decompile firmware.bin --llm generic --api-url https://api.example.com/v1 --api-key YOUR_KEY --llm-model MODEL_NAME

# 支持的服务：
# - DeepSeek: https://api.deepseek.com/v1
# - 智谱 AI: https://open.bigmodel.cn/api/paas/v4
# - 其他兼容 OpenAI API 的服务
```

#### 3. 系统工具（可选）

```bash
# binwalk - 固件文件系统提取
sudo apt install binwalk    # Ubuntu/Debian
brew install binwalk         # macOS

# graphviz - CFG 可视化
sudo apt install graphviz    # Ubuntu/Debian
brew install graphviz        # macOS
```

### 配置文件

项目支持通过环境变量或配置文件设置参数：

```bash
# 环境变量配置
export STM32_REVENG_LLM_PROVIDER="openai"
export STM32_REVENG_LLM_MODEL="gpt-4"
export STM32_REVENG_API_TIMEOUT=60
```

---

## 测试方法

### 快速测试脚本（推荐）

```bash
# 运行快速测试
bash tests/run_tests.sh
```

测试脚本会自动：
1. 检查依赖
2. 创建测试固件
3. 测试各个 CLI 命令
4. 生成测试输出

### 手动测试

#### 1. 固件解析测试

```bash
# 创建测试固件
python tests/create_test_firmware.py

# Binary 格式
python cli.py analyze tests/samples/test_firmware.bin

# Intel Hex 格式
python cli.py analyze tests/samples/test_firmware.hex
```

#### 2. 静态分析测试

```bash
# 字符串提取
python cli.py strings tests/samples/test_firmware.bin --output strings.txt
head -20 strings.txt

# CFG 生成
python cli.py cfg tests/samples/test_firmware.bin --address 0x08000100 --output cfg.dot

# 可选: 转换为图片（需要 graphviz）
dot -Tpng cfg.dot -o cfg.png
```

#### 3. LLM 分析测试（可选）

```bash
# 函数摘要
export OPENAI_API_KEY="sk-..."
python cli.py llm tests/samples/test_firmware.bin --llm openai --address 0x08000100

# 交互式问答
python cli.py chat tests/samples/test_firmware.bin --llm openai
```

#### 4. Generic LLM API 测试

使用测试脚本验证 Generic API Provider 配置：

```bash
# 交互式配置测试
python test_generic_llm.py --interactive

# 命令行参数测试（以 DeepSeek 为例）
python test_generic_llm.py \
  --api-url https://api.deepseek.com \
  --api-key YOUR_API_KEY \
  --model deepseek-chat

# 环境变量测试
export GENERIC_API_URL="https://api.deepseek.com"
export GENERIC_API_KEY="your_api_key"
export GENERIC_MODEL="deepseek-chat"
python test_generic_llm.py

# 详细输出模式
python test_generic_llm.py \
  --api-url https://api.deepseek.com \
  --api-key YOUR_API_KEY \
  --model deepseek-chat \
  --verbose

# 使用自定义测试提示词
python test_generic_llm.py \
  --api-url https://api.deepseek.com \
  --api-key YOUR_API_KEY \
  --model deepseek-chat \
  --test-prompt "分析以下汇编代码并生成 C 语言实现"
```

**常见 OpenAI 兼容 API 配置示例：**

| 服务商 | API URL | 模型示例 |
|--------|---------|----------|
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat`, `deepseek-coder` |
| 智谱 AI (GLM) | `https://open.bigmodel.cn/api/paas/v4/` | `glm-4`, `glm-3-turbo` |
| Moonshot (Kimi) | `https://api.moonshot.cn/v1` | `moonshot-v1-8k`, `moonshot-v1-32k` |
| 通义千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-turbo`, `qwen-plus` |

### 单元测试（可选）

如需运行单元测试，先安装 pytest：

```bash
# 安装 pytest
pip install pytest

# 运行测试
python -m pytest tests/
```

### 测试固件样本

测试固件通过脚本生成，包含：
- STM32 向量表结构
- 模拟 Thumb 指令
- 测试字符串
- 多个函数示例

---

## 许可证

MIT License
