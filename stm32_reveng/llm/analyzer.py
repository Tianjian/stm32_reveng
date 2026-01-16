"""
LLM 辅助分析引擎

使用大语言模型理解和分析固件代码。
"""

from typing import Dict, List, Optional
from .providers import LLMProvider, OpenAIProvider, ClaudeProvider, OllamaProvider


class LLMAnalyzer:
    """LLM 辅助分析器"""

    def __init__(self, provider: Optional[LLMProvider] = None):
        """
        初始化 LLM 分析器

        Args:
            provider: LLM 提供者实例，如果为 None 则尝试自动检测
        """
        if provider is None:
            self.provider = self._auto_detect_provider()
        else:
            self.provider = provider

    def _auto_detect_provider(self) -> LLMProvider:
        """自动检测可用的 LLM 提供者"""
        # 优先级：OpenAI > Claude > Ollama
        providers = [
            ('openai', lambda: OpenAIProvider(api_key="")),
            ('anthropic', lambda: ClaudeProvider(api_key="")),
            ('ollama', lambda: OllamaProvider())
        ]

        for name, provider_func in providers:
            try:
                provider = provider_func()
                if provider.is_available():
                    print(f"✓ 使用 LLM 提供者: {name}")
                    return provider
            except Exception:
                continue

        raise RuntimeError("未找到可用的 LLM 提供者，请配置 API 密钥或安装 Ollama")

    def summarize_function(self, asm_code: str, context: Dict) -> str:
        """
        生成函数摘要

        Args:
            asm_code: ARM 汇编代码
            context: 上下文信息（寄存器、外设等）

        Returns:
            函数摘要文本
        """
        prompt = f"""分析以下 ARM 汇编代码，生成详细摘要：

```asm
{asm_code}
```

上下文信息：
- 寄存器：{context.get('registers', 'N/A')}
- 外设访问：{context.get('peripherals', 'N/A')}
- 相关字符串：{context.get('strings', 'N/A')}

请识别：
1. 函数主要功能（1-2 句话）
2. 使用的寄存器和外设
3. 输入参数和返回值（如果有）
4. 潜在的安全问题（如缓冲区溢出、整数溢出等）
"""

        return self.provider.generate(prompt)

    def detect_protocol(self, strings: List[str], code_patterns: List[str]) -> str:
        """
        检测通信协议

        Args:
            strings: 提取的字符串列表
            code_patterns: 代码特征列表

        Returns:
            协议识别结果
        """
        prompt = f"""基于以下固件特征，识别使用的通信协议：

字符串示例：
{', '.join(strings[:20])}

代码特征：
{', '.join(code_patterns[:10])}

请识别：
1. 主要使用的通信协议（如 UART、SPI、I2C、CAN、USB、Modbus 等）
2. 协议特征和参数
3. 潜在的命令格式
"""

        return self.provider.generate(prompt)

    def generate_report(self, analysis_result: Dict) -> str:
        """
        生成结构化分析报告

        Args:
            analysis_result: 分析结果字典

        Returns:
            Markdown 格式的报告
        """
        prompt = f"""整合以下固件分析结果，生成专业的 Markdown 报告：

固件信息：
{analysis_result.get('firmware_info', 'N/A')}

函数列表：
{analysis_result.get('functions', 'N/A')}

字符串提取：
{analysis_result.get('strings', 'N/A')}

外设使用：
{analysis_result.get('peripherals', 'N/A')}

报告应包含：
1. 固件概述（架构、大小、功能）
2. 关键功能分析（重要函数和逻辑）
3. 安全风险评估（潜在漏洞点）
4. 建议和下一步行动
"""

        return self.provider.generate(prompt)

    def analyze_function_call_graph(self, call_graph: str) -> str:
        """
        分析函数调用图

        Args:
            call_graph: 调用图的文本表示

        Returns:
            调用关系分析
        """
        prompt = f"""分析以下函数调用图：

```
{call_graph}
```

请识别：
1. 关键函数（如 init、main、处理函数）
2. 潜在的执行流程
3. 异常路径或死循环风险
"""

        return self.provider.generate(prompt)

    def ask(self, question: str, context: Dict) -> str:
        """
        问答系统

        Args:
            question: 用户问题
            context: 固件上下文

        Returns:
            答案
        """
        prompt = f"""作为固件分析专家，回答以下问题：

问题：{question}

固件上下文：
{context}

请提供准确、详细的回答。"""

        return self.provider.generate(prompt)
