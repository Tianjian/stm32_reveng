"""
LLM 提供商适配

支持多种大语言模型提供者，包括 OpenAI、Claude 和本地模型 (Ollama)。
"""

from abc import ABC, abstractmethod
from typing import Optional


class LLMProvider(ABC):
    """LLM 提供商基类"""

    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> str:
        """生成文本"""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """检查提供者是否可用"""
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI GPT 提供者"""

    def __init__(self, api_key: str, model: str = "gpt-4"):
        self.api_key = api_key
        self.model = model
        self._client = None

    @property
    def client(self):
        """懒加载 OpenAI 客户端"""
        if self._client is None:
            try:
                import openai
                self._client = openai.OpenAI(api_key=self.api_key)
            except ImportError:
                raise RuntimeError("请安装 openai: pip install openai")
        return self._client

    def generate(self, prompt: str, **kwargs) -> str:
        """使用 OpenAI 生成文本"""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            **kwargs
        )
        return response.choices[0].message.content

    def is_available(self) -> bool:
        """检查 OpenAI 是否可用"""
        try:
            import openai
            return True
        except ImportError:
            return False


class ClaudeProvider(LLMProvider):
    """Anthropic Claude 提供者"""

    def __init__(self, api_key: str, model: str = "claude-3-opus-20240229"):
        self.api_key = api_key
        self.model = model
        self._client = None

    @property
    def client(self):
        """懒加载 Anthropic 客户端"""
        if self._client is None:
            try:
                import anthropic
                self._client = anthropic.Anthropic(api_key=self.api_key)
            except ImportError:
                raise RuntimeError("请安装 anthropic: pip install anthropic")
        return self._client

    def generate(self, prompt: str, **kwargs) -> str:
        """使用 Claude 生成文本"""
        response = self._client.messages.create(
            model=self.model,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
            **kwargs
        )
        return response.content[0].text

    def is_available(self) -> bool:
        """检查 Claude 是否可用"""
        try:
            import anthropic
            return True
        except ImportError:
            return False


class OllamaProvider(LLMProvider):
    """Ollama 本地模型提供者"""

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama2"):
        self.base_url = base_url
        self.model = model
        self._client = None

    @property
    def client(self):
        """懒加载 Ollama 客户端"""
        if self._client is None:
            try:
                import requests
                self._client = requests
            except ImportError:
                raise RuntimeError("请安装 requests: pip install requests")
        return self._client

    def generate(self, prompt: str, **kwargs) -> str:
        """使用 Ollama 生成本地文本"""
        response = self.client.post(
            f"{self.base_url}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                **kwargs
            }
        )
        response.raise_for_status()
        return response.json()["response"]

    def is_available(self) -> bool:
        """检查 Ollama 是否可用"""
        try:
            import requests
            response = requests.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except Exception:
            return False
