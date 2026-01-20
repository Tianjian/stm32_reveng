"""
Configuration management for STM32 RevEng.
"""

import os
import configparser
from pathlib import Path
from typing import Dict, Optional


class Config:
    """Configuration manager."""

    # Default config file locations
    CONFIG_FILENAMES = [
        Path.home() / '.config' / 'stm32_reveng' / 'config.ini',
        Path.cwd() / 'stm32_reveng.ini',
        Path.cwd() / '.stm32_reveng.ini',
    ]

    def __init__(self, config_file: Optional[str] = None):
        """Initialize config manager.

        Args:
            config_file: Path to config file (or None to auto-detect)
        """
        self.config = configparser.ConfigParser()

        if config_file:
            self.load_file(config_file)
        else:
            self._auto_load()

    def _auto_load(self):
        """Auto-detect and load config file."""
        for config_path in self.CONFIG_FILENAMES:
            if config_path.exists():
                self.load_file(config_path)
                return

    def load_file(self, config_file: str):
        """Load config from file.

        Args:
            config_file: Path to config file
        """
        self.config.read(config_file)

    def get(self, key: str, fallback: Optional[str] = None, section: str = 'default') -> Optional[str]:
        """Get configuration value.

        Args:
            key: Configuration key
            fallback: Fallback value if key not found
            section: Config section (default: 'default')

        Returns:
            Configuration value or fallback
        """
        return self.config.get(section, key, fallback=fallback)

    def get_int(self, key: str, fallback: int = 0, section: str = 'default') -> int:
        """Get integer configuration value.

        Args:
            key: Configuration key
            fallback: Fallback value
            section: Config section

        Returns:
            Integer value
        """
        return self.config.getint(section, key, fallback=fallback)

    def get_float(self, key: str, fallback: float = 0.0, section: str = 'default') -> float:
        """Get float configuration value.

        Args:
            key: Configuration key
            fallback: Fallback value
            section: Config section

        Returns:
            Float value
        """
        return self.config.getfloat(section, key, fallback=fallback)

    def get_bool(self, key: str, fallback: bool = False, section: str = 'default') -> bool:
        """Get boolean configuration value.

        Args:
            key: Configuration key
            fallback: Fallback value
            section: Config section

        Returns:
            Boolean value
        """
        return self.config.getboolean(section, key, fallback=fallback)

    def get_generic_config(self) -> Dict[str, Optional[str]]:
        """Get Generic API provider configuration.

        Returns:
            Dictionary with api_url, api_key, model
        """
        return {
            'api_url': self.get('generic_api_url') or os.environ.get('GENERIC_API_URL'),
            'api_key': self.get('generic_api_key') or os.environ.get('GENERIC_API_KEY'),
            'model': self.get('generic_model') or os.environ.get('GENERIC_MODEL'),
        }

    def get_openai_config(self) -> Dict[str, Optional[str]]:
        """Get OpenAI provider configuration.

        Returns:
            Dictionary with api_key, model, base_url
        """
        return {
            'api_key': self.get('openai_api_key') or os.environ.get('OPENAI_API_KEY'),
            'model': self.get('openai_model', fallback='gpt-4'),
            'base_url': self.get('openai_base_url') or os.environ.get('OPENAI_BASE_URL'),
        }

    def get_claude_config(self) -> Dict[str, Optional[str]]:
        """Get Claude provider configuration.

        Returns:
            Dictionary with api_key, model
        """
        return {
            'api_key': self.get('claude_api_key') or os.environ.get('ANTHROPIC_API_KEY'),
            'model': self.get('claude_model', fallback='claude-3-opus-20240229'),
        }

    def get_ollama_config(self) -> Dict[str, Optional[str]]:
        """Get Ollama provider configuration.

        Returns:
            Dictionary with base_url, model
        """
        return {
            'base_url': self.get('ollama_base_url', fallback='http://localhost:11434'),
            'model': self.get('ollama_model', fallback='llama2:13b'),
        }

    def get_llm_settings(self) -> Dict[str, any]:
        """Get common LLM settings.

        Returns:
            Dictionary with temperature, max_tokens, timeout
        """
        return {
            'temperature': self.get_float('temperature', fallback=0.3),
            'max_tokens': self.get_int('max_tokens', fallback=2000),
            'timeout': self.get_int('timeout', fallback=60),
        }

    def get_hardware_info(self) -> Dict[str, str]:
        """Get hardware information.

        Returns:
            Dictionary with processor_model and hardware_description
        """
        return {
            'processor_model': self.get('processor_model', fallback='Unknown'),
            'hardware_description': self.get('hardware_description', fallback=''),
        }

    def save_example_config(self, output_path: str = None):
        """Save example config file.

        Args:
            output_path: Output path (default: config.example.ini in current dir)
        """
        if output_path is None:
            output_path = Path.cwd() / 'config.example.ini'

        example_content = """# Generic LLM API Provider Configuration File
# Copy this file to ~/.config/stm32_reveng/config.ini or use --config to specify

[default]
# Default API provider to use
# Options: generic, openai, claude, ollama
provider = generic

# For Generic API Provider (OpenAI-compatible APIs)
generic_api_url = https://api.example.com/v1/chat/completions
generic_api_key = your_api_key_here
generic_model = your_model_name

# For OpenAI Provider
# openai_api_key = sk-...
# openai_model = gpt-4
# openai_base_url = https://api.openai.com/v1

# For Claude Provider
# claude_api_key = sk-ant-...
# claude_model = claude-3-opus-20240229

# For Ollama Provider
# ollama_base_url = http://localhost:11434
# ollama_model = llama2:13b

# Hardware Information
# Processor model (e.g., STM32F103C8T6, STM32H743VIT6)
# This helps LLM understand hardware constraints and capabilities
processor_model = STM32F103C8T6

# Hardware/functionality description
# Describe the hardware features and firmware purpose to help LLM understand the context
# Example: "STM32F103C8T6 microcontroller, 64KB Flash, 20KB RAM, 72MHz clock"
# Or: "Motor control firmware for STM32, handling PWM, ADC, and encoder inputs"
hardware_description = STM32F103C8T6 microcontroller with 64KB Flash, 20KB RAM, 72MHz clock, Cortex-M3 core

# Advanced settings
temperature = 0.3
max_tokens = 2000
timeout = 60
"""
        with open(output_path, 'w') as f:
            f.write(example_content)

        return str(output_path)
