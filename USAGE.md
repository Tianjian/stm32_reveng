# STM32 固件逆向分析工具 - 使用说明

基于 Python 的 STM32 微控制器固件分析和逆向工具链。

---

## 快速开始

### 1. 环境配置

#### 创建虚拟环境

```bash
# 创建虚拟环境
python3 -m venv /home/toby/Code/venv_reveng

# 激活虚拟环境
source /home/toby/Code/venv_reveng/bin/activate  # Linux/Mac
# 或
/home/toby/Code/venv_reveng/bin/Scripts/activate  # Windows
```

#### 安装依赖

```bash
# 安装核心依赖
pip install -r requirements.txt

# 或使用虚拟环境的 pip
/home/toby/Code/venv_reveng/bin/pip install -r requirements.txt
```

#### 安装系统工具（可选）

```bash
# graphviz - CFG 可视化
sudo apt install graphviz    # Ubuntu/Debian
brew install graphviz        # macOS
```

---

### 2. LLM API 配置（可选）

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
# 支持的服务：
# - DeepSeek: https://api.deepseek.com/v1
# - 智谱 AI: https://open.bigmodel.cn/api/paas/v4
# - Moonshot (Kimi): https://api.moonshot.cn/v1
# - 通义千问: https://dashscope.aliyuncs.com/compatible-mode/v1
# - 其他兼容 OpenAI API 的服务
```

---

## CLI 命令概览

| 命令 | 功能 | LLM |
|------|------|-----|
| `analyze` | 综合分析固件 | 可选 |
| `strings` | 提取字符串 | 可选 |
| `dasm` | 反汇编固件 | 否 |
| `cfg` | 生成控制流图 | 否 |
| `llm` | LLM 辅助分析 | 是 |
| `chat` | 交互式问答 | 是 |
| `decompile` | 反编译为 C 代码 | 是 |
| `generate` | 生成固件代码 | 可选 |
| `init-config` | 生成配置文件 | 否 |
| `version` | 显示版本信息 | 否 |

---

## 基础分析命令

### 固件解析

```bash
# Binary 格式
python -m stm32_reveng analyze firmware.bin

# 指定输出格式
python -m stm32_reveng analyze firmware.elf --output report.json
python -m stm32_reveng analyze firmware.hex --output report.md

# 使用 LLM 生成报告
python -m stm32_reveng analyze firmware.bin \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key YOUR_KEY \
    --output report.md
```

### 字符串提取

```bash
# 基础字符串提取（ASCII + 中文）
python -m stm32_reveng strings firmware.bin -o strings.txt

# 设置最小长度
python -m stm32_reveng strings firmware.bin --min-len 4 -o strings.txt

# 仅提取 ASCII 字符串
python -m stm32_reveng strings firmware.bin --no-chinese -o ascii_strings.txt

# 优先使用 UTF-8 解码中文（默认为 GBK）
python -m stm32_reveng strings firmware.bin --prefer-utf8 -o strings.txt
```

### 反汇编

```bash
# 反汇编整个固件
python -m stm32_reveng dasm firmware.bin -o firmware.asm

# 反汇编指定地址范围
python -m stm32_reveng dasm firmware.bin \
    --address 0x08000100 \
    --size 512 \
    -o section.asm

# 反汇编指定段
python -m stm32_reveng dasm firmware.bin --section .text -o text.asm

# 指定反汇编模式（thumb/arm）
python -m stm32_reveng dasm firmware.bin --mode thumb -o firmware.asm
```

### 生成控制流图

```bash
# 生成 CFG
python -m stm32_reveng cfg firmware.bin \
    --address 0x08000100 \
    -o cfg.dot

# 转换为图片（需要 graphviz）
dot -Tpng cfg.dot -o cfg.png
dot -Tsvg cfg.dot -o cfg.svg
```

---

## LLM 辅助分析

### 配置文件使用

创建配置文件 `config.ini`：

```ini
[default]
# LLM Provider
provider = generic
generic_api_url = https://api.deepseek.com/v1/chat/completions
generic_api_key = sk-your_api_key_here
generic_model = deepseek-chat

# Hardware Information
processor_model = STM32F103C8T6
hardware_description = STM32F103C8T6 microcontroller with 64KB Flash, 20KB RAM, 72MHz clock, Cortex-M3 core

# LLM Settings
temperature = 0.3
max_tokens = 2000
timeout = 60
```

使用配置文件后，命令可以简化：

```bash
# 无需重复指定 LLM 配置
python -m stm32_reveng decompile firmware.bin --address 0x08000100 -o func.c
```

### 函数摘要

```bash
# 使用 OpenAI
python -m stm32_reveng llm firmware.bin \
    --llm openai \
    --llm-model gpt-4 \
    --address 0x08000100

# 使用 Claude
python -m stm32_reveng llm firmware.bin \
    --llm claude \
    --llm-model claude-3-sonnet \
    --address 0x08000100

# 使用 Generic API（如 DeepSeek）
python -m stm32_reveng llm firmware.bin \
    --llm generic \
    --api-url https://api.deepseek.com/v1 \
    --api-key YOUR_KEY \
    --llm-model deepseek-chat \
    --address 0x08000100

# 使用 Ollama（本地）
python -m stm32_reveng llm firmware.bin \
    --llm ollama \
    --llm-model llama2:13b \
    --address 0x08000100
```

### 交互式问答

```bash
python -m stm32_reveng chat firmware.bin --llm openai

# 交互示例：
> 这个函数在做什么？
> 有哪些安全风险？
> 能否生成 C 代码？
```

### LLM 字符串过滤

**英文过滤**

```bash
python -m stm32_reveng strings firmware.bin \
    --llm-filter \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key YOUR_KEY \
    -o filtered_en.txt
```

**过滤规则**：
- 必须包含至少一个完整英文单词
- 过滤随机键盘序列（如 "qwer", "asdf"）
- 过滤纯数字、单个无意义字符
- 置信度阈值：默认 0.7

**中文过滤**

中文字符串会自动使用中文提示词进行过滤：
- 过滤生僻字和异体字
- 过滤随机汉字组合
- 保留常用中文词汇和短语
- 过滤乱码和错误编码
- 过滤重复模式

```bash
python -m stm32_reveng strings firmware.bin \
    --llm-filter \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key YOUR_KEY \
    -o filtered_cn.txt
```

**中文验证规则**（预过滤）：
- 只接受 CJK 统一汉字范围（0x4E00-0x9FFF）
- 拒绝扩展 B-F 的生僻字
- 检查字符多样性（>30% 为不常见字符则拒绝）
- 验证常见中文标点符号

---

## 反编译功能

### 单函数反编译

**最简单的方式：**

```bash
python -m stm32_reveng decompile firmware.bin \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key your_api_key \
    --address 0x08000100 \
    --output func.c
```

**工作流程：**
1. 使用 Capstone 反汇编指定函数
2. 提取固件中的字符串
3. 调用 LLM 将汇编代码转换为 C 代码
4. 保存结果到 `func.c`

### 使用 LLM 过滤字符串

```bash
python -m stm32_reveng decompile firmware.bin \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key your_api_key \
    --address 0x08000100 \
    --use-llm-filter \
    --output func.c
```

### 复用中间文件

如果已经提取了汇编代码和字符串，可以复用它们：

```bash
# 步骤 1: 提取汇编代码
python -m stm32_reveng dasm firmware.bin -o firmware.asm

# 步骤 2: 提取并过滤字符串
python -m stm32_reveng strings firmware.bin \
    --llm-filter \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key your_api_key \
    -o strings.txt

# 步骤 3: 使用现有文件反编译
python -m stm32_reveng decompile firmware.bin \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key your_api_key \
    --asm-file firmware.asm \
    --strings-file strings.txt \
    --address 0x08000100 \
    --output func.c
```

### 批量反编译

```bash
# 反编译多个函数（使用逗号分隔地址）
python -m stm32_reveng decompile firmware.bin \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key your_api_key \
    --address 0x08000100,0x08000200,0x08000300 \
    --output batch.c
```

### 反编译模式

```bash
# single 模式（默认）：反编译单个函数
python -m stm32_reveng decompile firmware.bin \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key your_api_key \
    --mode single \
    --address 0x08000100 \
    --output func.c

# all 模式：反编译所有函数
python -m stm32_reveng decompile firmware.bin \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key your_api_key \
    --mode all \
    --output all_funcs.c
```

---

## 固件代码生成功能

### 函数存根生成

基于提取的字符串生成函数存根：

```bash
python -m stm32_reveng generate --type stubs \
    --strings-file strings.txt \
    -o firmware_stubs.c
```

**用途：**
- 快速识别固件中的功能模块
- 基于字符串推断函数功能
- 作为反编译分析的参考

### 外设函数生成

生成常用外设的控制函数：

```bash
python -m stm32_reveng generate --type peripherals -o firmware_peripherals.c
```

### 完整固件模板（普通模式）

```bash
python -m stm32_reveng generate --type complete -o firmware_template.c
```

### 完整固件模板（LLM 模式）

**基于字符串：**

```bash
python -m stm32_reveng generate --type complete \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key your_api_key \
    --strings-file strings.txt \
    --output firmware_template.c
```

**结合反汇编代码（更准确的生成）：**

```bash
python -m stm32_reveng generate --type complete \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key your_api_key \
    --strings-file strings.txt \
    --asm-file output.asm \
    --output firmware_template.c
```

**LLM 模式的优势：**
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

## 配置文件使用

### 生成配置文件

```bash
# 生成示例配置文件
python -m stm32_reveng init-config -o config.ini
```

### 配置文件结构

```ini
[default]
# LLM Provider
provider = generic
generic_api_url = https://api.deepseek.com/v1/chat/completions
generic_api_key = your_api_key_here
generic_model = deepseek-chat

# OpenAI 配置（如果使用）
openai_api_key = sk-...
openai_model = gpt-4
openai_base_url = https://api.openai.com/v1

# Claude 配置（如果使用）
claude_api_key = sk-ant-...
claude_model = claude-3-sonnet

# Ollama 配置（如果使用）
ollama_base_url = http://localhost:11434
ollama_model = llama2:13b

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

### 配置文件优先级

1. 命令行参数（最高）
2. 环境变量
3. `~/.config/stm32_reveng/config.ini`（用户级）
4. `./stm32_reveng.ini`（项目级）
5. `./.stm32_reveng.ini`（项目级隐藏）

### 常用 OpenAI 兼容 API 配置

| 服务商 | API URL | 模型示例 |
|--------|---------|----------|
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat`, `deepseek-coder` |
| 智谱 AI (GLM) | `https://open.bigmodel.cn/api/paas/v4/` | `glm-4`, `glm-3-turbo` |
| Moonshot (Kimi) | `https://api.moonshot.cn/v1` | `moonshot-v1-8k`, `moonshot-v1-32k` |
| 通义千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-turbo`, `qwen-plus` |

---

## 典型使用场景

### 场景 1: 快速了解固件

```bash
# 步骤 1: 提取字符串
python -m stm32_reveng strings firmware.bin -o strings.txt

# 步骤 2: 生成函数存根
python -m stm32_reveng generate --type stubs \
    --strings-file strings.txt \
    -o firmware_stubs.c

# 步骤 3: 查看生成的存根，了解固件功能
cat firmware_stubs.c
```

### 场景 2: 完整逆向流程

```bash
# 步骤 1: 分析固件基本信息
python -m stm32_reveng analyze firmware.bin --output report.md

# 步骤 2: 反汇编固件
python -m stm32_reveng dasm firmware.bin -o firmware.asm

# 步骤 3: 提取并过滤字符串
python -m stm32_reveng strings firmware.bin \
    --llm-filter \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key YOUR_KEY \
    -o strings.txt

# 步骤 4: 反编译关键函数
python -m stm32_reveng decompile firmware.bin \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key YOUR_KEY \
    --asm-file firmware.asm \
    --strings-file strings.txt \
    --address 0x08000100 \
    -o key_func.c

# 步骤 5: LLM 辅助理解
python -m stm32_reveng llm firmware.bin \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key YOUR_KEY \
    --address 0x08000100
```

### 场景 3: 基于原固件开发新固件

```bash
# 步骤 1: 反汇编现有固件
python -m stm32_reveng dasm original.bin -o output.asm

# 步骤 2: 提取字符串
python -m stm32_reveng strings original.bin -o strings.txt

# 步骤 3: 使用 LLM 生成新的固件（结合反汇编代码）
python -m stm32_reveng generate --type complete \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key YOUR_KEY \
    --strings-file strings.txt \
    --asm-file output.asm \
    --output new_firmware.c

# 步骤 4: 审核并完善生成的代码
```

### 场景 4: 协议分析

```bash
# 步骤 1: 提取所有字符串
python -m stm32_reveng strings firmware.bin -o all_strings.txt

# 步骤 2: LLM 过滤字符串
python -m stm32_reveng strings firmware.bin \
    --llm-filter \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key YOUR_KEY \
    -o filtered_strings.txt

# 步骤 3: 分析字符串内容，识别协议特征
grep -i "uart\|usart\|baud\|parity\|stop" filtered_strings.txt

# 步骤 4: 查看相关函数的反汇编
python -m stm32_reveng dasm firmware.bin | grep -A 20 "0x08001000"

# 步骤 5: LLM 辅助分析
python -m stm32_reveng llm firmware.bin \
    --llm generic \
    --api-url https://api.example.com/v1 \
    --api-key YOUR_KEY \
    --address 0x08001000
```

---

## 输出文件说明

### 反汇编输出 (.asm)

格式：
```
08000100:  48 B5 10 B0     push    {r3, lr}
08000104:  01 20         movs    r0, #1
08000106:  70 47         bx      lr
```

### 字符串输出 (.txt)

格式：
```
0x08001000: Initialize system
0x08001020: Error: Invalid parameter
0x08001040: Data received
```

### C 代码输出 (.c)

反编译输出示例：
```c
/**
 * Decompiled from STM32 firmware
 * Auto-generated by stm32_reveng
 */

#include <stdint.h>
#include <stdbool.h>

// Hardware register access macros
#define REG32(addr) (*(volatile uint32_t*)(addr))

/* func_08000100 */
void func_08000100(uint32_t arg0, uint32_t arg1) {
    uint32_t local_var;
    
    local_var = arg0 + arg1;
    
    if (local_var > 100) {
        REG32(0x4001080C) = local_var;  // GPIOA->ODR
    }
    
    return;
}
```

生成输出示例：
```c
/**
 * STM32 Firmware C Code
 * Generated based on hardware configuration
 *
 * Processor: STM32F103C8T6
 * Description: STM32F103C8T6 microcontroller with 64KB Flash, 20KB RAM
 */

#include <stdint.h>
#include <stdbool.h>
#include <string.h>

/* System initialization */
void SystemInit(void) {
    /* Reset RCC clock configuration */
    RCC->CR |= RCC_CR_HSEON;
    while (!(RCC->CR & RCC_CR_HSERDY));
}

/* USART1 interrupt handler */
void USART1_IRQHandler(void) {
    /* USART1 interrupt handler */
    if (USART1->SR & USART_FLAG_RXNE) {
        uint8_t data = USART1->DR;
        // TODO: Process received data
    }
}

/* Main function */
int main(void) {
    /* System initialization */
    // TODO: Add initialization code

    while (1) {
        /* Main loop */
        // TODO: Add main application logic
    }

    return 0;
}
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

---

## 故障排除

### 常见问题

**问题 1**: `ModuleNotFoundError: No module named 'stm32_reveng.cli'`

**解决**: 确保使用 `-m` 方式运行：
```bash
python -m stm32_reveng analyze firmware.bin
```

**问题 2**: LLM 过滤 JSON 解析错误

**解决**: 已修复 JSON 格式问题，确保使用最新代码

**问题 3**: 反编译结果不理想

**解决**:
- 尝试使用 `--use-llm-filter` 获取更准确的字符串引用
- 检查配置文件中的硬件描述是否准确
- 尝试不同的 LLM 模型

**问题 4**: API 调用超时

**解决**:
- 检查网络连接
- 在配置文件中增加 `timeout` 值
- 尝试减少批处理大小

**问题 5**: 生成代码中显示 "Unknown" 处理器

**解决**: 在配置文件中设置正确的 `processor_model`
```ini
[default]
processor_model = STM32F103C8T6
```

**问题 6**: LLM 生成失败

**解决**:
1. 检查配置文件中的 LLM 设置
2. 验证 API Key 是否正确
3. 检查网络连接
4. 查看 LLM 提供者服务状态

**问题 7**: 需要其他外设支持

**解决**: 在配置文件中添加自定义外设定义，或扩展 `STM32F1_PERIPHERALS` 字典

**问题 8**: 字符串过滤过于严格或过于宽松

**解决**:
- 调整 `min_confidence` 参数（默认 0.7）
- 修改 `_prefilter_strings` 或提示词模板
- 检查字符串编码检测结果

---

## 性能优化建议

### 大型固件处理

```bash
# 分批处理字符串提取
python -m stm32_reveng strings large_firmware.bin | split -l 1000 - strings_part_

# 分批反编译函数
python -m stm32_reveng decompile firmware.bin \
    --address 0x08000100 \
    -o func1.c

python -m stm32_reveng decompile firmware.bin \
    --address 0x08000200 \
    -o func2.c
```

### LLM API 优化

1. **使用本地模型**（Ollama）避免网络延迟
2. **调整 `max_tokens`** 根据代码复杂度
3. **批量处理** 减少API调用次数
4. **复用中间文件** 避免重复分析

### 字符串过滤优化

1. **使用预过滤** 减少发送到 LLM 的数据量
2. **分批处理** 大型字符串列表（默认批次 50/40）
3. **调整置信度阈值** 平衡准确率和召回率

---

## 高级功能

### 环境变量配置

```bash
export STM32_REVENG_LLM_PROVIDER="openai"
export STM32_REVENG_LLM_MODEL="gpt-4"
export STM32_REVENG_API_TIMEOUT=60
```

### 详细输出模式

```bash
python -m stm32_reveng decompile firmware.bin \
    --llm generic \
    --api-url https://api.deepseek.com \
    --api-key YOUR_API_KEY \
    --llm-model deepseek-chat \
    --verbose
```

---

## 版本信息

```bash
python -m stm32_reveng version
```

---

## 许可证

MIT License
