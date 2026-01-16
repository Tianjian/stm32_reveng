"""
高级分析模块（实验性）

包含动态模拟等高级功能，仅供特定场景使用。
"""

from .emulation import UnicornWrapper, EmulationWarning, warn_emulation_usage

__all__ = ['UnicornWrapper', 'EmulationWarning', 'warn_emulation_usage']
