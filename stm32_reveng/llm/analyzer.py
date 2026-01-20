"""
LLM-assisted analysis engine.
"""

from typing import Dict, List, Optional
import json

from .providers import LLMProvider, OpenAIProvider, ClaudeProvider, OllamaProvider, GenericAPIProvider
from .prompts import PromptTemplates


class LLMAnalyzer:
    """LLM-assisted firmware analyzer."""

    def __init__(self, provider: str = "openai", **kwargs):
        """Initialize LLM analyzer.

        Args:
            provider: Provider name ('openai', 'claude', 'ollama', 'generic')
            **kwargs: Provider-specific arguments (api_key, model, api_url, etc.)
        """
        self.provider_name = provider.lower()

        # Extract LLM settings from kwargs with defaults
        self.max_tokens = kwargs.pop('max_tokens', 4000)
        self.temperature = kwargs.pop('temperature', 0.3)

        # Extract hardware information from kwargs
        self.hardware_info = {
            'processor_model': kwargs.pop('processor_model', 'Unknown'),
            'hardware_description': kwargs.pop('hardware_description', ''),
        }

        if self.provider_name == "openai":
            self.llm = OpenAIProvider(**kwargs)
        elif self.provider_name == "claude":
            self.llm = ClaudeProvider(**kwargs)
        elif self.provider_name == "ollama":
            self.llm = OllamaProvider(**kwargs)
        elif self.provider_name == "generic":
            self.llm = GenericAPIProvider(**kwargs)
        else:
            raise ValueError(f"Unsupported provider: {provider}")

        self.prompts = PromptTemplates()
        self.conversation_history: List[Dict[str, str]] = []

    def summarize_function(self, asm_code: str, context: Dict) -> str:
        """Generate function summary.

        Args:
            asm_code: Assembly code
            context: Context information

        Returns:
            Function summary
        """
        # Add hardware information to context
        context_with_hardware = {**context, **self.hardware_info}
        prompt = self.prompts.function_summary(asm_code, context_with_hardware)
        return self.llm.generate(prompt)

    def detect_protocol(self, strings: List[str], code_patterns: List[str]) -> str:
        """Detect communication protocols.

        Args:
            strings: Extracted strings
            code_patterns: Code patterns

        Returns:
            Protocol analysis
        """
        prompt = self.prompts.protocol_detection(strings, code_patterns)
        return self.llm.generate(prompt)

    def scan_vulnerabilities(self, asm_code: str, context: Dict) -> str:
        """Scan for vulnerabilities.

        Args:
            asm_code: Assembly code
            context: Context information

        Returns:
            Vulnerability report
        """
        prompt = self.prompts.vulnerability_scan(asm_code, context)
        return self.llm.generate(prompt)

    def generate_report(self, analysis_results: Dict) -> str:
        """Generate comprehensive analysis report.

        Args:
            analysis_results: Analysis results from all modules

        Returns:
            Markdown report
        """
        prompt = self.prompts.generate_report(analysis_results)
        return self.llm.generate(prompt)

    def ask_question(self, asm_code: str, question: str, use_history: bool = True) -> str:
        """Ask a question about code.

        Args:
            asm_code: Assembly code
            question: User question
            use_history: Whether to use conversation history

        Returns:
            Answer
        """
        prompt = self.prompts.code_explanation(asm_code, question)

        if use_history and self.conversation_history:
            messages = self.conversation_history + [{"role": "user", "content": prompt}]
            response = self.llm.chat(messages)
        else:
            response = self.llm.generate(prompt)

        # Update history
        self.conversation_history.append({"role": "user", "content": prompt})
        self.conversation_history.append({"role": "assistant", "content": response})

        return response

    def reconstruct_c(self, asm_code: str, strings: List[str]) -> str:
        """Reconstruct assembly to C-like pseudocode.

        Args:
            asm_code: Assembly code
            strings: String references

        Returns:
            C-like pseudocode
        """
        prompt = self.prompts.function_reconstruction(asm_code, strings, self.hardware_info)
        return self.llm.generate(prompt, max_tokens=self.max_tokens)

    def suggest_patch(self, target_addr: int, original_bytes: bytes, description: str) -> str:
        """Suggest binary patch.

        Args:
            target_addr: Target address
            original_bytes: Original bytes
            description: What needs to be changed

        Returns:
            Patch suggestion
        """
        prompt = self.prompts.binary_patching(target_addr, original_bytes, description)
        return self.llm.generate(prompt)

    def analyze_batch(self, functions: List[Dict]) -> Dict[str, str]:
        """Analyze multiple functions in batch.

        Args:
            functions: List of function dictionaries with 'asm' and 'context'

        Returns:
            Dictionary mapping function name to summary
        """
        results = {}

        for func in functions:
            try:
                name = func.get('name', hex(func.get('address', 0)))
                asm = func.get('asm', '')
                context = func.get('context', {})

                summary = self.summarize_function(asm, context)
                results[name] = summary
            except Exception as e:
                func_name = func.get('name', 'unknown')
                results[func_name] = f"Error: {str(e)}"

        return results

    def clear_history(self) -> None:
        """Clear conversation history."""
        self.conversation_history = []

    def get_history(self) -> List[Dict[str, str]]:
        """Get conversation history.

        Returns:
            List of message dictionaries
        """
        return self.conversation_history.copy()
