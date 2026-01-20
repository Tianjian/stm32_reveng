# STM32 固件逆向分析工具 - 设计文档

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
| `networkx` | 图数据结构（CFG 可视化） |
| 自定义算法 | 基本块识别、分支分析 |

**字符串提取和分类**

```python
class StringExtractor:
    # 支持的编码
    - extract_ascii()      # ASCII 字符串
    - extract_utf16()      # UTF-16 字符串
    - extract_utf8_chinese()  # UTF-8 中文字符串
    - extract_gbk_chinese()   # GBK 中文字符串
    
    # 编码检测
    - detect_encoding()    # 自动检测字符串编码
    
    # 分类
    - categorize()         # 分类: urls, paths, errors, protocols, versions, emails, chinese, other
```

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

**LLM 功能架构**

```python
class LLMAnalyzer:
    """LLM 辅助分析引擎"""
    
    # 函数分析
    - summarize_function(asm_code, context) -> str
      # 生成函数摘要
    
    # 协议检测
    - detect_protocol(strings, code_patterns) -> str
      # 检测通信协议
    
    # 漏洞扫描
    - scan_vulnerabilities(asm_code, context) -> str
      # 扫描潜在漏洞
    
    # 报告生成
    - generate_report(analysis_results) -> str
      # 生成综合分析报告
    
    # 交互式问答
    - ask_question(asm_code, question, use_history=True) -> str
      # 问答模式
    
    # C 代码重构
    - reconstruct_c(asm_code, strings) -> str
      # 将汇编重构为 C 伪代码
    
    # 二进制补丁建议
    - suggest_patch(target_addr, original_bytes, description) -> str
    
    # 批量分析
    - analyze_batch(functions) -> Dict[str, str]
```

**支持的 LLM 提供商**

| 提供商 | 类名 | 推荐场景 |
|--------|------|----------|
| OpenAI | `OpenAIProvider` | GPT-4 强大的代码理解 |
| Anthropic Claude | `ClaudeProvider` | 精确的模式识别 |
| 本地模型 (Ollama) | `OllamaProvider` | 隐私保护 |
| 通用 API | `GenericAPIProvider` | DeepSeek、智谱 AI、通义千问、Moonshot 等 |

**LLM 提示词模板**

```python
class PromptTemplates:
    """提示词模板库"""
    
    # 函数摘要
    - function_summary(asm_code, context) -> str
    
    # 协议检测
    - protocol_detection(strings, code_patterns) -> str
    
    # 漏洞扫描
    - vulnerability_scan(asm_code, context) -> str
    
    # 报告生成
    - generate_report(analysis_results) -> str
    
    # 代码解释
    - code_explanation(asm_code, question) -> str
    
    # 函数重构
    - function_reconstruction(asm_code, strings, hardware_info) -> str
    
    # 二进制补丁
    - binary_patching(target_addr, original_bytes, description) -> str
    
    # 字符串过滤（关键）
    - _build_english_filter_prompt(strings_text) -> str
      # 英文字符串过滤（过滤随机字符、键盘乱码等）
    
    - _build_chinese_filter_prompt(strings_text) -> str
      # 中文字符串过滤（过滤生僻字、乱码、随机汉字）
```

---

### 交互和可视化

**命令行界面 (CLI)**

| 工具 | 用途 |
|-----|------|
| `Click` | 命令行框架 |
| `Rich` | 终端美化、进度条 |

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
- [x] 支持 ELF/Bin/Intel Hex 格式
- [x] 检测 ARM/Thumb 指令集
- [x] 识别 STM32 系列型号
- [x] 提取段信息（代码段、数据段）
- [x] 生成基础报告

**工具链**：
```python
pyelftools + capstone
```

---

### 阶段 2：静态分析

```
固件二进制
   ↓
反汇编 (Capstone)
   ↓
控制流分析 (networkx)
   ↓
字符串/资源提取
   ↓
生成分析报告
```

**功能**：
- [x] 反汇编核心代码段
- [x] 生成控制流图 (CFG)
- [x] 字符串提取和分类（支持中文 UTF-8/GBK）
- [x] 函数边界识别
- [x] 外设寄存器访问检测
- [x] 中断向量表解析
- [x] 导出分析结果（JSON/Markdown/GraphViz）

**工具链**：
```python
capstone + networkx + regex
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
- [x] 基于字符串的符号恢复
- [x] 常用函数模式识别（memcpy, printf, HAL_Init）
- [x] 外设初始化序列识别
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
- [x] LLM API 集成（OpenAI/Claude/Ollama/Generic）
- [x] 代码片段智能摘要
- [x] 自动生成分析报告
- [x] 协议识别
- [x] 潜在漏洞检测
- [x] 交互式问答系统
- [x] LLM 字符串过滤（英文/中文）

**字符串过滤详细设计**：

**目标**：过滤固件中提取的字符串，保留有意义的内容

**架构**：
```
字符串提取 → 编码检测 → 分类 → 预过滤 → LLM 分析 → 置信度过滤 → 输出
```

**预过滤规则**（`_prefilter_strings`）：
- 过滤纯数字字符串
- 过滤没有字母的 ASCII 字符串
- 过滤单个无意义字符（保留 x, y, n, s 等常用坐标变量）
- 过滤重复模式（如 "aaaa"）
- 过滤特殊字符比例过高的字符串

**英文 LLM 过滤规则**：
- 必须包含至少一个完整英文单词
- 避免随机键盘序列（如 "qwer", "asdf"）
- 必须有意义（技术术语、产品名、文件路径等）
- 最低 3 个字符
- 置信度阈值：默认 0.7

**中文 LLM 过滤规则**：
- 必须是常见的中文字符（过滤生僻字、扩展 B-F）
- 必须能组成有意义的词组或句子
- 至少 2 个中文字符
- 避免重复模式和乱码
- 置信度阈值：默认 0.7

**中文基础验证规则**（`_is_valid_chinese_string`）：
- 只接受 CJK 统一汉字范围（0x4E00-0x9FFF）
- 拒绝扩展 B-F 的生僻字
- 检查字符多样性和连续性
- 验证常见中文标点符号
- 拒绝重复模式和低多样性字符串

**工具链**：
```python
openai + anthropic + ollama + generic API providers
```

---

### 阶段 5：反编译与生成

```
反汇编代码 + 字符串 + 硬件配置
   ↓
LLM 逆向生成 C 代码
   ↓
代码后处理
   ↓
生成完整固件
```

**功能**：
- [x] 反编译单个函数为 C 代码
- [x] 批量反编译
- [x] 基于硬件配置生成固件模板
- [x] 生成函数存根
- [x] 生成外设驱动代码
- [x] LLM 智能生成（结合反汇编代码）

**反编译架构**：
```
汇编文件 + 字符串
   ↓
AssemblyReader (解析汇编)
   ↓
DecompilerContextBuilder (构建上下文)
   ↓
LLM Analyzer (生成 C 代码)
   ↓
CCodeGenerator (后处理)
   ↓
输出 C 文件
```

**固件生成架构**：
```
配置文件 (硬件信息)
   ↓
HardwareMapper (映射硬件)
   ↓
TemplateBuilder / LLM (构建/生成)
   ↓
CodeGenerator (整合)
   ↓
输出 C 代码
```

**工具链**：
```python
LLM + 字符串分析 + C 代码生成
```

---

## 项目结构

```
stm32_reveng/
├── stm32_reveng/
│   ├── __init__.py
│   ├── cli.py                # 命令行接口 (44KB)
│   ├── config.py             # 配置管理 (6.88KB)
│   ├── core/                 # 核心引擎
│   │   ├── __init__.py
│   │   └── firmware.py       # 固件基类 (122行)
│   ├── parser/               # 固件解析
│   │   ├── __init__.py
│   │   ├── elf_parser.py     # ELF 解析 (111行)
│   │   ├── bin_parser.py     # Binary 解析 (~80行)
│   │   └── hex_parser.py     # Intel Hex 解析 (~60行)
│   ├── disasm/               # 反汇编
│   │   ├── __init__.py
│   │   └── capstone_engine.py    # Capstone 反汇编引擎 (153行)
│   ├── analysis/             # 静态分析
│   │   ├── __init__.py
│   │   ├── cfg.py            # 控制流图 (263行)
│   │   ├── strings.py        # 字符串提取和过滤 (819行)
│   │   ├── symbols.py        # 符号恢复 (244行)
│   │   └── peripherals.py    # 外设检测 (280行)
│   ├── llm/                  # LLM 辅助分析（核心）
│   │   ├── __init__.py
│   │   ├── analyzer.py       # LLM 分析引擎 (189行)
│   │   ├── prompts.py        # 提示词模板 (473行)
│   │   └── providers.py      # LLM 提供商适配 (284行)
│   ├── decompile/            # 反编译功能
│   │   ├── __init__.py
│   │   ├── assembly_reader.py    # 汇编文件读取 (~250行)
│   │   ├── context_builder.py    # 上下文构建 (326行)
│   │   ├── decompiler.py         # 主反编译器 (333行)
│   │   └── c_generator.py        # C 代码生成 (222行)
│   ├── generate/             # 固件生成功能
│   │   ├── __init__.py
│   │   ├── code_generator.py     # 代码生成器 (451行)
│   │   ├── hardware_mapper.py    # 硬件映射 (~350行)
│   │   └── template_builder.py   # 模板构建 (~400行)
│   ├── reporters/            # 报告生成
│   │   ├── __init__.py
│   │   ├── json_report.py    # JSON 报告 (~80行)
│   │   ├── md_report.py      # Markdown 报告 (~250行)
│   │   └── dot_report.py     # GraphViz 报告 (~170行)
│   ├── utils/                # 工具函数
│   │   ├── __init__.py
│   │   └── stm32_detect.py   # STM32 系列识别
│   └── advanced/             # 高级功能（实验性）
│       └── __init__.py
├── tests/                    # 测试
├── samples/                  # 示例文件
├── DESIGN.md                 # 设计文档
├── USAGE.md                  # 使用说明
├── README.md                 # 项目介绍
└── requirements.txt          # 依赖列表
```

---

## 关键依赖

```txt
# 固件解析
pyelftools>=0.29
IntelHex>=2.3

# 反汇编
capstone>=5.0

# 静态分析
networkx>=3.0

# LLM 集成
openai>=1.0      # OpenAI GPT
anthropic>=0.18   # Claude
requests>=2.28    # Generic API 支持

# 可视化
graphviz>=0.20
rich>=13.0

# 命令行
click>=8.1
```

---

## 核心模块设计

### 1. 字符串提取和过滤模块

**StringExtractor** (`analysis/strings.py`, 819行)

**关键方法**：

```python
class StringExtractor:
    # 编码检测
    def detect_encoding(offset, length) -> str
        # 自动检测字符串编码（ascii, utf16, utf-8-cn, gbk）
    
    # 字符串提取
    def extract_ascii(min_len=4) -> List[Dict]
    def extract_utf16(min_len=4) -> List[Dict]
    def extract_utf8_chinese(min_len=2) -> List[Dict]
    def extract_gbk_chinese(min_len=2) -> List[Dict]
    def extract_all(min_len=4, enable_chinese=True) -> List[Dict]
    
    # 分类
    def categorize(strings) -> Dict[str, List]
        # 分类: urls, paths, errors, protocols, versions, emails, chinese, other
    
    # LLM 过滤（核心功能）
    def filter_with_llm(strings, llm_analyzer, min_confidence=0.7) -> List[Dict]
        # 使用 LLM 过滤字符串
        # 分离中文和 ASCII 字符串
        # 中文使用中文提示词
        # ASCII 使用英文提示词
        # 应用置信度阈值
    
    # 预过滤
    def _prefilter_strings(strings) -> List[Dict]
        # 移除明显的垃圾数据
        # 过滤纯数字、无字母、重复模式等
    
    # 中文验证
    def _is_valid_chinese_string(string, threshold=0.6) -> bool
        # 检查 CJK 字符范围
        # 过滤扩展 B-F 的生僻字
        # 检查字符多样性
    
    # LLM 提示词构建
    def _build_english_filter_prompt(strings_text) -> str
    def _build_chinese_filter_prompt(strings_text) -> str
```

**编码支持**：
```python
ASCII_PATTERN = rb"[\x20-\x7e]{min_len,}"
UTF16_PATTERN = rb"(?:[\x20-\x7e]\x00){min_len,}"
UTF8_CN_PATTERN = rb"[\xE4-\xE9][\x80-\xBF]{2}"
GBK_CN_PATTERN = rb"[\x81-\xFE][\x40-\xFE]"
```

---

### 2. 反编译模块

**Decompiler** (`decompile/decompiler.py`, 333行)

**关键方法**：

```python
class Decompiler:
    # 从文件反编译
    def decompile_from_files(asm_file, strings_file=None, output_file=None) -> str
        # 反编译整个固件
    
    # 单函数反编译
    def decompile_function(asm_file, function_addr, strings_file=None, output_file=None) -> str
        # 反编译指定函数
    
    # 批量反编译
    def decompile_batch(asm_file, function_addresses, strings_file=None, output_file=None) -> Dict[int, str]
    
    # 工厂方法
    def from_config(config, llm_analyzer, verbose=False) -> 'Decompiler'
```

**DecompilerContextBuilder** (`decompile/context_builder.py`, 326行)

```python
class DecompilerContextBuilder:
    # 构建函数上下文
    def build_for_function(instructions, strings, function_addr) -> str
        # 硬件信息
        # 字符串引用
        # 外设访问信息
        # 内存映射
```

**CCodeGenerator** (`decompile/c_generator.py`, 222行)

```python
class CCodeGenerator:
    # 解析 LLM 输出
    def parse_llm_output(llm_response) -> str
    
    # 清理代码
    def clean_c_code(code) -> str
    
    # 合并代码块
    def merge_c_blocks(blocks, function_names=None) -> str
    
    # 后处理
    def post_process_c_code(code) -> str
    
    # 提取函数名
    def extract_function_name(code) -> str
```

**AssemblyReader** (`decompile/assembly_reader.py`, ~250行)

```python
class AssemblyReader:
    # 解析汇编文件
    def parse() -> None
    
    # 获取指令
    def get_all_instructions() -> List[Instruction]
    def get_instructions_at_address(address) -> List[Instruction]
    def get_sections() -> List[Section]
```

---

### 3. 固件生成模块

**CodeGenerator** (`generate/code_generator.py`, 451行)

```python
class CodeGenerator:
    # 生成完整固件
    def generate_firmware(strings_file=None, output_file=None, verbose=False) -> str
        # 系统初始化
        # 中断处理
        # 主函数
        # 字符串引用函数
    
    # 仅生成函数存根
    def generate_stubs_only(strings_file=None, output_file=None) -> str
        # 每个字符串一个待实现函数
    
    # 生成外设驱动
    def generate_peripheral_functions(peripherals=None, output_file=None) -> str
        # GPIO、USART、TIM 等
    
    # 使用 LLM 生成
    def generate_with_llm(llm_analyzer, strings_file=None, asm_file=None, output_file=None, verbose=False) -> str
        # 分析字符串
        # 分析反汇编代码（如果有）
        # 智能生成代码
```

**LLM 模式的优势**：
- 根据字符串内容智能推断函数功能
- 生成更完整的函数实现（而非 TODO 占位符）
- 自动生成与硬件配置匹配的初始化代码
- 输出风格更接近反编译输出
- **结合反汇编代码时**：
  - 分析函数结构和调用约定
  - 匹配寄存器使用模式
  - 复制外设访问模式
  - 遵循相同的控制流逻辑
  - 匹配内存布局和变量组织

---

### 4. LLM 提供商适配

**providers.py** (284行)

```python
# 抽象基类
class LLMProvider(ABC):
    @abstractmethod
    def generate(prompt, **kwargs) -> str: pass
    
    @abstractmethod
    def chat(messages, **kwargs) -> str: pass

# OpenAI GPT
class OpenAIProvider(LLMProvider):
    - __init__(api_key, model='gpt-4', base_url=None)
    - generate(prompt, temperature=0.3, max_tokens=2000) -> str
    - chat(messages, temperature=0.3) -> str

# Anthropic Claude
class ClaudeProvider(LLMProvider):
    - __init__(api_key, model='claude-3-opus-20240229')
    - generate(prompt, temperature=0.3, max_tokens=2000) -> str
    - chat(messages, temperature=0.3) -> str

# Ollama 本地模型
class OllamaProvider(LLMProvider):
    - __init__(base_url='http://localhost:11434', model='llama2:13b')
    - generate(prompt, **kwargs) -> str
    - chat(messages, **kwargs) -> str

# 通用 OpenAI 兼容 API
class GenericAPIProvider(LLMProvider):
    # 支持: DeepSeek, 智谱 AI, 通义千问, Moonshot 等
    - __init__(api_url, api_key, model)
    - generate(prompt, **kwargs) -> str
    - chat(messages, **kwargs) -> str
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

## MVP 功能清单

- [x] 项目初始化和依赖规划
- [x] 固件格式检测 (ELF/Bin/Intel Hex)
- [x] STM32 系列识别
- [x] 反汇编核心代码段
- [x] 字符串提取（支持中文 UTF-8/GBK）
- [x] 基础报告生成（JSON/Markdown）
- [x] CLI 命令行接口（11个命令）
- [x] LLM 集成（4种提供商）
- [x] 反编译功能（单函数/批量）
- [x] 固件生成功能（模板/存根/外设）
- [x] LLM 字符串过滤（英文/中文，带置信度）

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

### 符号文件导出

```python
# 生成 GDB/IDA 符号文件
export_symbols(analysis_result, output='symbols.sym')
```

### 动态分析支持

```python
# 可选的 Unicorn Engine 集成
from unicorn import Uc
```

---

## 配置文件设计

`config.ini` 结构：

```ini
[default]
# LLM Provider
provider = generic
generic_api_url = https://api.example.com/v1/chat/completions
generic_api_key = your_api_key_here
generic_model = your_model_name

# Hardware Information
processor_model = STM32F103C8T6
hardware_description = STM32F103C8T6 microcontroller with 64KB Flash, 20KB RAM, 72MHz clock, Cortex-M3 core

# Memory Map (optional)
[memory_map]
FLASH = 0x08000000, 65536, r-x
SRAM = 0x20000000, 20480, rw-

# Peripherals (optional)
[peripherals]
GPIOA = 0x40010800
USART1 = 0x40013800
TIM2 = 0x40000000

# LLM Settings
temperature = 0.3
max_tokens = 2000
timeout = 60
```

**配置文件优先级**：
1. 命令行参数
2. 环境变量
3. `~/.config/stm32_reveng/config.ini`（用户级）
4. `./stm32_reveng.ini`（项目级）
5. `./.stm32_reveng.ini`（项目级隐藏）

---

## 安全考虑

1. **API Key 保护**：使用环境变量而非硬编码
2. **输入验证**：验证固件文件格式和大小
3. **沙箱执行**：可选的 QEMU 沙箱环境
4. **敏感数据处理**：本地 LLM 模式保护隐私
5. **输出审查**：生成代码需人工审核后使用

---

## 许可证

MIT License
