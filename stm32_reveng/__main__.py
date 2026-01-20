#!/usr/bin/env python3
"""
STM32 固件逆向分析工具 - 包入口点
允许通过 `python -m stm32_reveng` 运行
"""

from stm32_reveng.cli import cli

if __name__ == '__main__':
    cli()
