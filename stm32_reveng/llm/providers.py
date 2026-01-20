"""
LLM provider adapters.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional
import json


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> str:
        """Generate text from prompt.

        Args:
            prompt: Input prompt
            **kwargs: Additional parameters (temperature, max_tokens, etc.)

        Returns:
            Generated text
        """
        pass

    @abstractmethod
    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Chat with LLM using message history.

        Args:
            messages: List of message dicts with 'role' and 'content'
            **kwargs: Additional parameters

        Returns:
            Generated response
        """
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI GPT provider."""

    def __init__(self, api_key: str, model: str = "gpt-4", base_url: Optional[str] = None):
        """Initialize OpenAI provider.

        Args:
            api_key: OpenAI API key
            model: Model name (default: gpt-4)
            base_url: Optional custom base URL
        """
        try:
            import openai
            self.client = openai.OpenAI(api_key=api_key, base_url=base_url)
            self.model = model
        except ImportError:
            raise ImportError("OpenAI package not installed. Install with: pip install openai")

    def generate(self, prompt: str, temperature: float = 0.3, max_tokens: int = 2000, **kwargs) -> str:
        """Generate text from prompt.

        Args:
            prompt: Input prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters

        Returns:
            Generated text
        """
        # Default to non-streaming mode for compatibility
        if 'stream' not in kwargs:
            kwargs['stream'] = False

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
        return response.choices[0].message.content

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.3, **kwargs) -> str:
        """Chat with LLM.

        Args:
            messages: Message history
            temperature: Sampling temperature
            **kwargs: Additional parameters

        Returns:
            Generated response
        """
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            **kwargs
        )
        return response.choices[0].message.content


class ClaudeProvider(LLMProvider):
    """Anthropic Claude provider."""

    def __init__(self, api_key: str, model: str = "claude-3-opus-20240229"):
        """Initialize Claude provider.

        Args:
            api_key: Anthropic API key
            model: Model name (default: claude-3-opus-20240229)
        """
        try:
            import anthropic
            self.client = anthropic.Anthropic(api_key=api_key)
            self.model = model
        except ImportError:
            raise ImportError("Anthropic package not installed. Install with: pip install anthropic")

    def generate(self, prompt: str, max_tokens: int = 2000, **kwargs) -> str:
        """Generate text from prompt.

        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters

        Returns:
            Generated text
        """
        message = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
            **kwargs
        )
        return message.content[0].text

    def chat(self, messages: List[Dict[str, str]], max_tokens: int = 2000, **kwargs) -> str:
        """Chat with LLM.

        Args:
            messages: Message history
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters

        Returns:
            Generated response
        """
        # Convert messages to Claude format
        claude_messages = []
        for msg in messages:
            claude_messages.append({"role": msg["role"], "content": msg["content"]})

        message = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=claude_messages,
            **kwargs
        )
        return message.content[0].text


class OllamaProvider(LLMProvider):
    """Ollama local LLM provider."""

    def __init__(self, model: str = "llama2:13b", base_url: str = "http://localhost:11434"):
        """Initialize Ollama provider.

        Args:
            model: Model name (default: llama2:13b)
            base_url: Ollama server URL
        """
        try:
            import ollama
            self.client = ollama.Client(host=base_url)
            self.model = model
        except ImportError:
            raise ImportError("Ollama package not installed. Install with: pip install ollama")

    def generate(self, prompt: str, **kwargs) -> str:
        """Generate text from prompt.

        Args:
            prompt: Input prompt
            **kwargs: Additional parameters

        Returns:
            Generated text
        """
        response = self.client.generate(
            model=self.model,
            prompt=prompt,
            **kwargs
        )
        return response['response']

    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Chat with LLM.

        Args:
            messages: Message history
            **kwargs: Additional parameters

        Returns:
            Generated response
        """
        # Ollama chat API
        response = self.client.chat(
            model=self.model,
            messages=messages,
            **kwargs
        )
        return response['message']['content']


class GenericAPIProvider(LLMProvider):
    """Generic OpenAI-compatible API provider."""

    def __init__(self, api_url: str, api_key: str, model: str):
        """Initialize generic API provider.

        Args:
            api_url: API base URL (e.g., https://api.openai.com/v1)
            api_key: API key for authentication
            model: Model name
        """
        try:
            import openai
            # If URL contains /chat/completions, remove it to avoid duplicate path
            if '/chat/completions' in api_url:
                api_url = api_url.split('/chat/completions')[0]
            self.client = openai.OpenAI(
                api_key=api_key,
                base_url=api_url
            )
            self.model = model
        except ImportError:
            raise ImportError("OpenAI package not installed. Install with: pip install openai")

    def generate(self, prompt: str, temperature: float = 0.3, max_tokens: int = 2000, **kwargs) -> str:
        """Generate text from prompt.

        Args:
            prompt: Input prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters

        Returns:
            Generated text
        """
        # Default to non-streaming mode for compatibility
        if 'stream' not in kwargs:
            kwargs['stream'] = False

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
        return response.choices[0].message.content

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.3, **kwargs) -> str:
        """Chat with LLM.

        Args:
            messages: Message history
            temperature: Sampling temperature
            **kwargs: Additional parameters

        Returns:
            Generated response
        """
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            **kwargs
        )
        return response.choices[0].message.content
