#!/usr/bin/env python3
"""
STM32 固件逆向分析工具 - 命令行接口
"""

import click
from rich.console import Console
from rich.table import Table

console = Console()


@click.group()
def cli():
    """STM32 固件逆向分析工具（静态分析 + LLM 辅助）"""
    pass


@cli.command()
@click.argument('firmware', type=click.Path(exists=True))
@click.option('--output', '-o', help='输出报告路径')
@click.option('--report', type=click.Choice(['json', 'markdown', 'dot']), help='报告格式')
@click.option('--llm', help='LLM 提供者（openai/claude/ollama）')
@click.option('--llm-model', help='LLM 模型名称')
def analyze(firmware, output, report, llm, llm_model):
    """分析固件文件"""
    console.print(f"[bold green]分析固件:[/bold green] {firmware}")
    console.print(f"[yellow]报告格式:[/yellow] {report or 'console'}")

    if llm:
        console.print(f"[cyan]LLM 提供者:[/cyan] {llm}")
        if llm_model:
            console.print(f"[cyan]LLM 模型:[/cyan] {llm_model}")

    # TODO: 实现固件分析逻辑
    # from stm32_reveng.parser import detect_format
    # fmt = detect_format(firmware)
    # console.print(f"检测到格式: {fmt}")


@cli.command()
@click.argument('firmware', type=click.Path(exists=True))
@click.option('--min-len', default=4, help='最小字符串长度')
@click.option('--output', '-o', help='输出文件路径')
def strings(firmware, min_len, output):
    """提取固件中的字符串"""
    console.print(f"[bold green]提取字符串:[/bold green] {firmware}")
    console.print(f"[yellow]最小长度:[/yellow] {min_len}")

    # TODO: 实现字符串提取逻辑
    # from stm32_reveng.analysis import extract_strings
    # strings = extract_strings(firmware, min_len)


@cli.command()
@click.argument('firmware', type=click.Path(exists=True))
@click.option('--address', '-a', help='函数地址（十六进制）')
@click.option('--output', '-o', help='输出 GraphViz DOT 文件')
def cfg(firmware, address, output):
    """生成控制流图"""
    if not address:
        console.print("[bold red]错误:[/bold red] 请指定函数地址")
        return

    console.print(f"[bold green]生成CFG:[/bold green] {firmware}")
    console.print(f"[yellow]函数地址:[/yellow] {address}")

    # TODO: 实现CFG生成逻辑
    # from stm32_reveng.analysis import generate_cfg
    # generate_cfg(firmware, address, output)


@cli.command()
@click.argument('firmware', type=click.Path(exists=True))
@click.option('--llm', help='LLM 提供者（openai/claude/ollama）')
@click.option('--llm-model', help='LLM 模型名称')
@click.option('--address', '-a', help='分析指定函数地址（十六进制）')
def llm(firmware, llm, llm_model, address):
    """LLM 辅助分析"""
    console.print(f"[bold green]LLM 分析:[/bold green] {firmware}")

    if llm:
        console.print(f"[cyan]LLM 提供者:[/cyan] {llm}")
    if llm_model:
        console.print(f"[cyan]LLM 模型:[/cyan] {llm_model}")
    if address:
        console.print(f"[yellow]函数地址:[/yellow] {address}")

    # TODO: 实现 LLM 分析逻辑
    # from stm32_reveng.llm import LLMAnalyzer
    # analyzer = LLMAnalyzer(provider=...)
    # summary = analyzer.summarize_function(asm_code, context)


@cli.command()
@click.argument('firmware', type=click.Path(exists=True))
@click.option('--llm', help='LLM 提供者（openai/claude/ollama）')
def chat(firmware, llm):
    """交互式问答模式"""
    console.print(f"[bold green]交互模式:[/bold green] {firmware}")
    if llm:
        console.print(f"[cyan]LLM 提供者:[/cyan] {llm}")

    console.print("[dim]输入 'exit' 退出交互模式[/dim]")

    # TODO: 实现交互式问答
    # from stm32_reveng.llm import LLMAnalyzer
    # analyzer = LLMAnalyzer(provider=...)
    # while True:
    #     question = input("请输入问题: ")
    #     if question.lower() == 'exit':
    #         break
    #     answer = analyzer.ask(question, context)


@cli.command()
def version():
    """显示版本信息"""
    console.print("[bold]STM32 固件逆向分析工具[/bold]")
    console.print("版本: 0.1.0")
    console.print("[dim]静态分析 + LLM 辅助（无动态模拟依赖）[/dim]")
    console.print("许可: MIT License")


if __name__ == '__main__':
    cli()
