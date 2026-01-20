#!/usr/bin/env python3
"""
STM32 固件逆向分析工具 - 命令行接口
"""

import os
import json
from pathlib import Path
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress

from stm32_reveng.core.firmware import Firmware
from stm32_reveng.disasm.capstone_engine import CapstoneEngine
from stm32_reveng.analysis.strings import StringExtractor
from stm32_reveng.analysis.cfg import CFGAnalyzer
from stm32_reveng.analysis.peripherals import PeripheralDetector
from stm32_reveng.reporters.json_report import JSONReporter
from stm32_reveng.reporters.md_report import MarkdownReporter
from stm32_reveng.reporters.dot_report import DOTReporter
from stm32_reveng.config import Config

console = Console()


def _load_llm_config(provider_type: str = 'generic') -> dict:
    """Load LLM configuration from config file.

    Args:
        provider_type: Provider type (generic, openai, claude, ollama)

    Returns:
        Dictionary with api_key, model, base_url (if applicable)
    """
    # Use global _config which may have been initialized with a specific config file
    global _config

    if provider_type == 'generic':
        return _config.get_generic_config()
    elif provider_type == 'openai':
        return _config.get_openai_config()
    elif provider_type == 'claude':
        return _config.get_claude_config()
    elif provider_type == 'ollama':
        return _config.get_ollama_config()
    else:
        return {}


@click.group()
@click.option('--config', '-c', help='配置文件路径')
def cli(config):
    """STM32 固件逆向分析工具（静态分析 + LLM 辅助）"""
    global _config
    if config:
        # Load specified config file
        _config = Config(config_file=config)
    else:
        # Auto-detect config file
        _config = Config()


_config = Config()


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

    # Load firmware
    with Progress() as progress:
        task = progress.add_task("[cyan]加载固件...", total=100)
        fw = Firmware.create(firmware)
        fw.load()
        progress.update(task, advance=50)

        # Basic info
        fw_info = fw.analyze()
        progress.update(task, advance=50)

    # Display firmware info
    _display_firmware_info(fw_info)

    # Extract strings
    console.print("\n[bold cyan]提取字符串...[/bold cyan]")
    str_extractor = StringExtractor(fw)
    strings = str_extractor.extract_all(min_len=4, enable_chinese=True)
    console.print(f"  找到 {len(strings)} 个字符串")

    # Disassemble first function
    console.print("\n[bold cyan]反汇编代码...[/bold cyan]")
    try:
        capstone = CapstoneEngine(fw, mode='thumb')
        if fw.sections:
            first_section = fw.sections[0]
            instructions = capstone.disasm_range(
                first_section['addr'],
                min(1024, first_section['size'])
            )
            console.print(f"  反汇编了 {len(instructions)} 条指令")

            # CFG analysis
            cfg_analyzer = CFGAnalyzer(fw)
            func_analysis = cfg_analyzer.analyze_function(instructions)
            _display_function_analysis(func_analysis)
    except Exception as e:
        console.print(f"[yellow]  反汇编失败: {e}[/yellow]")

    # Generate report
    if report:
        analysis_results = {
            'strings': strings[:100],
            'functions': [func_analysis] if 'func_analysis' in locals() else [],
        }

        _generate_report(fw_info, analysis_results, report, output)


def _display_firmware_info(info):
    """Display firmware information."""
    table = Table(title="固件信息", show_header=True, header_style="bold magenta")
    table.add_column("属性", style="cyan")
    table.add_column("值", style="green")

    table.add_row("文件", info['filepath'])
    table.add_row("格式", info['format'])
    table.add_row("架构", info['architecture'])
    table.add_row("大小", f"{info['size']:,} bytes")
    if info['entry_point']:
        table.add_row("入口点", f"0x{info['entry_point']:08X}")
    table.add_row("段数量", str(info['sections']))
    table.add_row("符号数量", str(info['symbols']))

    console.print(table)


def _display_function_analysis(analysis):
    """Display function analysis."""
    table = Table(title="函数分析", show_header=True, header_style="bold magenta")
    table.add_column("属性", style="cyan")
    table.add_column("值", style="green")

    table.add_row("总指令数", str(analysis['total_instructions']))
    table.add_row("基本块数", str(analysis['basic_blocks']))
    table.add_row("边数", str(analysis['edges']))
    table.add_row("圈复杂度", str(analysis['cyclomatic_complexity']))
    table.add_row("模式", ", ".join(analysis['patterns']) if analysis['patterns'] else "无")
    table.add_row("入口点", f"0x{analysis['entry_point']:08X}")

    console.print(table)


def _generate_report(fw_info, analysis_results, report_type, output):
    """Generate report."""
    if not output:
        output = f"report.{report_type}" if report_type == "dot" else f"report.{report_type}"

    if report_type == 'json':
        reporter = JSONReporter(fw_info, analysis_results)
        reporter.save(output)
    elif report_type == 'markdown':
        reporter = MarkdownReporter(fw_info, analysis_results)
        reporter.save(output)
    elif report_type == 'dot':
        reporter = DOTReporter(fw_info, analysis_results)
        if analysis_results.get('functions'):
            func = analysis_results['functions'][0]
            capstone = CapstoneEngine(Firmware(output), mode='thumb')
            dot_content = reporter.generate_function_cfg("main_function", [])
            reporter.save(dot_content, output)
        else:
            console.print("[yellow]没有足够的数据生成CFG[/yellow]")
            return

    console.print(f"[bold green]报告已保存:[/bold green] {output}")


@cli.command()
@click.argument('firmware', type=click.Path(exists=True))
@click.option('--min-len', default=4, help='最小字符串长度')
@click.option('--output', '-o', help='输出文件路径')
@click.option('--no-chinese', is_flag=True, help='禁用中文字符串提取')
@click.option('--prefer-utf8', is_flag=True, help='UTF-8 优先于 GBK（默认 GBK 优先）')
@click.option('--llm-filter', is_flag=True, help='使用 LLM 过滤非单词/短语字符串')
@click.option('--llm', help='LLM 提供者（openai/claude/ollama/generic）')
@click.option('--llm-model', help='LLM 模型名称')
@click.option('--api-url', help='LLM API URL（仅用于 generic provider）')
@click.option('--api-key', help='LLM API Key（优先级高于配置文件）')
def strings(firmware, min_len, output, no_chinese, prefer_utf8, llm_filter, llm, llm_model, api_url, api_key):
    """提取固件中的字符串"""
    console.print(f"[bold green]提取字符串:[/bold green] {firmware}")
    console.print(f"[yellow]最小长度:[/yellow] {min_len}")
    if not no_chinese:
        console.print(f"[cyan]中文支持:[/cyan] 启用")
        console.print(f"[cyan]编码优先级:[/cyan] {'UTF-8' if prefer_utf8 else 'GBK'}")

    fw = Firmware.create(firmware)
    fw.load()

    prefer_gbk = not prefer_utf8
    str_extractor = StringExtractor(fw, prefer_gbk=prefer_gbk)
    strings = str_extractor.extract_all(min_len=min_len, enable_chinese=not no_chinese)

    console.print(f"[green]找到 {len(strings)} 个字符串[/green]")

    # Apply LLM filter if requested
    if llm_filter:
        if not llm:
            console.print("[bold red]错误:[/bold red] --llm-filter 需要 --llm 参数")
            return

        console.print("\n[bold cyan]使用 LLM 过滤字符串...[/bold cyan]")

        # Load LLM config
        provider_config = _load_llm_config(llm)
        llm_settings = _config.get_llm_settings()

        # Merge config with command line options
        if llm == 'generic':
            api_url = api_url or provider_config.get('api_url')
            api_key = api_key or provider_config.get('api_key')
            model = llm_model or provider_config.get('model')
        elif llm == 'openai':
            api_key = api_key or provider_config.get('api_key')
            model = llm_model or provider_config.get('model')
            api_url = provider_config.get('base_url')
        elif llm == 'claude':
            api_key = api_key or provider_config.get('api_key')
            model = llm_model or provider_config.get('model')
            api_url = None
        elif llm == 'ollama':
            api_url = provider_config.get('base_url')
            model = llm_model or provider_config.get('model')
            api_key = None
        else:
            console.print(f"[bold red]错误:[/bold red] 不支持的 LLM 提供者: {llm}")
            return

        # Validate required parameters
        if not api_key and llm in ['openai', 'claude', 'generic']:
            console.print("[bold red]错误:[/bold red] 请提供 API Key（通过 --api-key、环境变量或配置文件）")
            return

        if llm == 'generic' and not api_url:
            console.print("[bold red]错误:[/bold red] generic provider 需要 --api-url 参数")
            return

        # Initialize LLM analyzer
        try:
            from stm32_reveng.llm import LLMAnalyzer

            llm_kwargs = {}
            if model:
                llm_kwargs['model'] = model
            if api_key and llm in ['openai', 'claude', 'generic']:
                llm_kwargs['api_key'] = api_key
            if api_url and llm in ['generic', 'openai', 'ollama']:
                llm_kwargs['api_url'] = api_url

            llm_kwargs['max_tokens'] = llm_settings['max_tokens']
            llm_kwargs['temperature'] = llm_settings['temperature']

            analyzer = LLMAnalyzer(provider=llm, **llm_kwargs)

            # Filter strings with LLM
            original_count = len(strings)
            strings = str_extractor.filter_with_llm(strings, analyzer, min_confidence=0.6)
            filtered_count = len(strings)

            console.print(f"[green]LLM 过滤完成: {original_count} → {filtered_count} 条字符串[/green]")
        except Exception as e:
            console.print(f"[yellow]LLM 过滤失败: {e}[/yellow]")
            console.print("[dim]继续使用原始字符串列表...[/dim]")

    # Categorize strings
    categorized = str_extractor.categorize(strings)
    _display_string_categories(categorized, strings)

    # Save to file
    if output:
        with open(output, 'w', encoding='utf-8') as f:
            for s in strings:
                f.write(f"0x{s['address']:08X}: {s['value']}\n")
        console.print(f"[bold green]字符串列表已保存:[/bold green] {output}")


def _display_string_categories(categorized, strings):
    """Display categorized strings."""
    table = Table(title="字符串分类", show_header=True, header_style="bold magenta")
    table.add_column("类别", style="cyan")
    table.add_column("数量", style="green")

    for category, items in categorized.items():
        table.add_row(category, str(len(items)))

    console.print(table)

    # Display some sample strings
    console.print("\n[bold cyan]示例字符串:[/bold cyan]")
    
    # Show Chinese strings first if available
    if categorized['chinese']:
        console.print("[yellow]中文字符串:[/yellow]")
        for s in categorized['chinese'][:5]:
            encoding = s.get('encoding', 'unknown')
            console.print(f"  0x{s['address']:08X} [{encoding}]: {s['value'][:80]}")
    
    # Show other strings
    if categorized['other']:
        console.print("[yellow]其他字符串:[/yellow]")
        for s in categorized['other'][:10]:
            console.print(f"  0x{s['address']:08X}: {s['value'][:80]}")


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

    fw = Firmware.create(firmware)
    fw.load()

    capstone = CapstoneEngine(fw, mode='thumb')
    addr = int(address, 16)

    instructions = capstone.disasm_function(addr, max_size=4096)

    if not instructions:
        console.print("[yellow]无法反汇编该地址[/yellow]")
        return

    console.print(f"[green]反汇编了 {len(instructions)} 条指令[/green]")

    # Generate CFG
    cfg_analyzer = CFGAnalyzer(fw)
    cfg = cfg_analyzer.build_function_cfg(instructions)

    # Generate DOT
    dot_content = cfg_analyzer.export_dot(cfg, f"func_{address}")

    output = output or f"cfg_{address}.dot"
    with open(output, 'w', encoding='utf-8') as f:
        f.write(dot_content)

    console.print(f"[bold green]CFG 已保存:[/bold green] {output}")
    console.print("[dim]提示: 使用 'dot -Tpng output.dot -o output.png' 生成图片[/dim]")


@cli.command()
@click.argument('firmware', type=click.Path(exists=True))
@click.option('--llm', help='LLM 提供者（openai/claude/ollama/generic）')
@click.option('--llm-model', help='LLM 模型名称')
@click.option('--api-url', help='LLM API URL（仅用于 generic provider）')
@click.option('--api-key', help='LLM API Key（优先级高于配置文件）')
@click.option('--address', '-a', help='分析指定函数地址（十六进制）')
def llm(firmware, llm, llm_model, api_url, api_key, address):
    """LLM 辅助分析"""
    console.print(f"[bold green]LLM 分析:[/bold green] {firmware}")

    if not llm:
        console.print("[bold red]错误:[/bold red] 请指定 --llm 参数")
        return

    # Load config from file (priority: cmdline > env > config)
    provider_config = _load_llm_config(llm)

    # Load LLM settings from config
    llm_settings = _config.get_llm_settings()
    hardware_info = _config.get_hardware_info()

    # Merge config with command line options (command line has highest priority)
    if llm == 'generic':
        api_url = api_url or provider_config.get('api_url')
        api_key = api_key or provider_config.get('api_key')
        model = llm_model or provider_config.get('model')
    elif llm == 'openai':
        api_key = api_key or provider_config.get('api_key')
        model = llm_model or provider_config.get('model')
        api_url = provider_config.get('base_url')
    elif llm == 'claude':
        api_key = api_key or provider_config.get('api_key')
        model = llm_model or provider_config.get('model')
        api_url = None
    elif llm == 'ollama':
        api_url = provider_config.get('base_url')
        model = llm_model or provider_config.get('model')
        api_key = None
    else:
        console.print(f"[bold red]错误:[/bold red] 不支持的 LLM 提供者: {llm}")
        return

    if llm:
        console.print(f"[cyan]LLM 提供者:[/cyan] {llm}")
    if llm_model or model:
        console.print(f"[cyan]LLM 模型:[/cyan] {llm_model or model}")
    if api_url:
        console.print(f"[cyan]API URL:[/cyan] {api_url}")

    # Validate required parameters
    if not api_key and llm in ['openai', 'claude', 'generic']:
        console.print("[bold red]错误:[/bold red] 请提供 API Key（通过 --api-key、环境变量或配置文件）")
        return

    if llm == 'generic' and not api_url:
        console.print("[bold red]错误:[/bold red] generic provider 需要 --api-url 参数")
        return

    # Load firmware
    fw = Firmware.create(firmware)
    fw.load()

    # Extract strings for context
    str_extractor = StringExtractor(fw)
    strings = str_extractor.extract_all(min_len=4)[:50]

    capstone = CapstoneEngine(fw, mode='thumb')

    # Analyze specific function or entry point
    if address:
        addr = int(address, 16)
        instructions = capstone.disasm_function(addr)
    elif fw.entry_point:
        addr = fw.entry_point
        instructions = capstone.disasm_function(addr)
    else:
        console.print("[yellow]未找到函数入口[/yellow]")
        return

    if not instructions:
        console.print("[yellow]无法反汇编[/yellow]")
        return

    # Format assembly code
    asm_code = "\n".join(
        f"0x{i['address']:08X}:  {i['mnemonic']:8s} {i['op_str']}"
        for i in instructions[:100]
    )

    # Prepare context
    context = {
        'strings': [s['value'] for s in strings[:20]],
        'registers': 'r0-r12, sp, lr, pc',
        'calls': 'Unknown',
        'peripherals': 'GPIO, UART, SPI (detected)',
    }

    console.print(f"\n[bold cyan]分析函数 @ 0x{addr:08X}[/bold cyan]")

    # Initialize LLM analyzer
    try:
        from stm32_reveng.llm import LLMAnalyzer

        llm_kwargs = {}
        if model:
            llm_kwargs['model'] = model
        if api_key and llm in ['openai', 'claude', 'generic']:
            llm_kwargs['api_key'] = api_key
        if api_url and llm in ['generic', 'openai', 'ollama']:
            llm_kwargs['api_url'] = api_url

        # Add LLM settings from config
        llm_kwargs['max_tokens'] = llm_settings['max_tokens']
        llm_kwargs['temperature'] = llm_settings['temperature']

        # Add hardware information
        llm_kwargs['processor_model'] = hardware_info['processor_model']
        llm_kwargs['hardware_description'] = hardware_info['hardware_description']

        analyzer = LLMAnalyzer(provider=llm, **llm_kwargs)

        with console.status("[bold green]调用 LLM..."):
            summary = analyzer.summarize_function(asm_code, context)

        console.print(Panel(summary, title="函数分析结果", border_style="green"))
    except ImportError as e:
        console.print(f"[bold red]错误:[/bold red] LLM 模块未安装: {e}")
        console.print("[yellow]请安装相应的包: pip install openai 或 pip install anthropic[/yellow]")
    except Exception as e:
        console.print(f"[bold red]错误:[/bold red] {e}")


@cli.command()
@click.argument('firmware', type=click.Path(exists=True))
@click.option('--address', '-a', help='起始地址（十六进制）')
@click.option('--size', '-s', default=4096, help='反汇编大小（字节）')
@click.option('--section', help='反汇编指定段（如 .text）')
@click.option('--output', '-o', help='输出汇编文件路径')
@click.option('--mode', type=click.Choice(['thumb', 'arm']), default='thumb', help='指令模式')
def dasm(firmware, address, size, section, output, mode):
    """反汇编固件并保存汇编代码"""
    console.print(f"[bold green]反汇编固件:[/bold green] {firmware}")
    console.print(f"[yellow]指令模式:[/yellow] {mode}")

    if section:
        console.print(f"[cyan]指定段:[/cyan] {section}")
    elif address:
        console.print(f"[cyan]起始地址:[/cyan] 0x{int(address, 16):08X}")
        console.print(f"[cyan]大小:[/cyan] {size} bytes")

    # Load firmware
    fw = Firmware.create(firmware)
    fw.load()

    # Initialize disassembler
    capstone = CapstoneEngine(fw, mode=mode)

    # Disassemble based on options
    if section:
        try:
            instructions = capstone.disasm_section(section)
            console.print(f"[green]段 '{section}' 反汇编完成[/green]")
        except ValueError as e:
            console.print(f"[bold red]错误:[/bold red] {e}")
            return
    elif address:
        try:
            addr = int(address, 16)
            instructions = capstone.disasm_range(addr, size)
            console.print(f"[green]地址范围 0x{addr:08X}-0x{addr+size:08X} 反汇编完成[/green]")
        except ValueError as e:
            console.print(f"[bold red]错误:[/bold red] {e}")
            return
    else:
        # Disassemble entire firmware
        console.print("[cyan]反汇编整个固件...[/cyan]")
        instructions = []
        for sec in fw.sections:
            if sec['size'] > 0:
                try:
                    sec_instructions = capstone.disasm_range(sec['addr'], sec['size'])
                    instructions.extend(sec_instructions)
                    console.print(f"  段 {sec['name']}: {len(sec_instructions)} 条指令")
                except Exception as e:
                    console.print(f"  [yellow]段 {sec['name']} 反汇编失败: {e}[/yellow]")

    if not instructions:
        console.print("[yellow]未找到任何指令[/yellow]")
        return

    console.print(f"[green]总共反汇编了 {len(instructions)} 条指令[/green]")

    # Format assembly output
    asm_lines = []
    asm_lines.append("; STM32 固件反汇编输出")
    asm_lines.append(f"; 源文件: {firmware}")
    asm_lines.append(f"; 指令模式: {mode}")
    asm_lines.append(f"; 指令总数: {len(instructions)}")
    asm_lines.append("; " + "=" * 70)
    asm_lines.append("")

    # Group by section if possible
    current_section = None
    for insn in instructions:
        # Detect section change
        for sec in fw.sections:
            if sec['addr'] <= insn['address'] < sec['addr'] + sec['size']:
                if current_section != sec['name']:
                    current_section = sec['name']
                    asm_lines.append(f"; 段: {sec['name']} (0x{sec['addr']:08X} - 0x{sec['addr'] + sec['size']:08X})")
                    asm_lines.append("")
                break

        # Format instruction
        bytes_hex = " ".join(f"{b:02X}" for b in insn['bytes'])
        asm_lines.append(f"{insn['address']:08X}:  {bytes_hex:12s}  {insn['mnemonic']:8s} {insn['op_str']}")

    asm_content = "\n".join(asm_lines)

    # Determine output file
    if output:
        output_path = output
    else:
        base_name = firmware.rsplit('.', 1)[0]
        if section:
            output_path = f"{base_name}_{section}.asm"
        elif address:
            addr_suffix = f"_0x{int(address, 16):08X}"
            output_path = f"{base_name}{addr_suffix}.asm"
        else:
            output_path = f"{base_name}.asm"

    # Save to file
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(asm_content)

    console.print(f"[bold green]汇编代码已保存:[/bold green] {output_path}")


@cli.command()
@click.argument('firmware', type=click.Path(exists=True))
@click.option('--llm', help='LLM 提供者（openai/claude/ollama/generic）')
@click.option('--llm-model', help='LLM 模型名称')
@click.option('--api-url', help='LLM API URL（仅用于 generic provider）')
@click.option('--api-key', help='LLM API Key（优先级高于配置文件）')
@click.option('--address', '-a', help='函数地址（十六进制，用于单函数反编译）')
@click.option('--output', '-o', help='输出 C 代码文件路径')
@click.option('--asm-file', help='预先提取的汇编文件（.asm），跳过 DASM 步骤')
@click.option('--strings-file', help='预先提取的字符串文件，跳过字符串提取步骤')
@click.option('--use-llm-filter', is_flag=True, help='对字符串使用 LLM 过滤')
@click.option('--mode', type=click.Choice(['single', 'all']), default='single', help='反编译模式：single=单函数, all=整个固件')
def decompile(firmware, llm, llm_model, api_url, api_key, address, output, asm_file, strings_file, use_llm_filter, mode):
    """将汇编代码反编译为 C 语言伪代码"""
    console.print(f"[bold green]反编译为 C 代码:[/bold green] {firmware}")
    console.print(f"[yellow]模式:[/yellow] {mode}")

    if not llm:
        console.print("[bold red]错误:[/bold red] 请指定 --llm 参数")
        return

    if mode == 'single' and not address:
        console.print("[bold red]错误:[/bold red] 单函数模式需要 --address 参数")
        return

    # Determine workflow based on provided files
    if asm_file:
        # Use existing ASM file
        console.print(f"[cyan]使用现有汇编文件:[/cyan] {asm_file}")
    else:
        # Need to run DASM first
        console.print("[cyan]步骤 1: 提取汇编代码 (DASM)[/cyan]")

    if strings_file:
        # Use existing strings file
        console.print(f"[cyan]使用现有字符串文件:[/cyan] {strings_file}")
    elif use_llm_filter:
        # Need to extract and filter strings
        console.print("[cyan]步骤 2: 提取并过滤字符串 (LLM)[/cyan]")
    else:
        console.print("[cyan]步骤 2: 提取字符串[/cyan]")

    # Load config
    provider_config = _load_llm_config(llm)
    llm_settings = _config.get_llm_settings()
    hardware_config = _config.get_hardware_info()

    # Prepare LLM settings
    if llm == 'generic':
        api_url = api_url or provider_config.get('api_url')
        api_key = api_key or provider_config.get('api_key')
        model = llm_model or provider_config.get('model')
    elif llm == 'openai':
        api_key = api_key or provider_config.get('api_key')
        model = llm_model or provider_config.get('model')
        api_url = provider_config.get('base_url')
    elif llm == 'claude':
        api_key = api_key or provider_config.get('api_key')
        model = llm_model or provider_config.get('model')
        api_url = None
    elif llm == 'ollama':
        api_url = provider_config.get('base_url')
        model = llm_model or provider_config.get('model')
        api_key = None
    else:
        console.print(f"[bold red]错误:[/bold red] 不支持的 LLM 提供者: {llm}")
        return

    # Validate
    if not api_key and llm in ['openai', 'claude', 'generic']:
        console.print("[bold red]错误:[/bold red] 请提供 API Key")
        return

    if llm == 'generic' and not api_url:
        console.print("[bold red]错误:[/bold red] generic provider 需要 --api-url")
        return

    # Determine output file name
    if not output:
        base_name = firmware.rsplit('.', 1)[0]
        if mode == 'single':
            addr_suffix = f"_0x{int(address, 16):08X}" if address else ''
            output = f"{base_name}{addr_suffix}.c"
        else:
            output = f"{base_name}_decompiled.c"

    # Load firmware
    fw = Firmware.create(firmware)
    fw.load()

    # Step 1: DASM (if needed)
    temp_asm_file = asm_file
    if not asm_file:
        console.print(f"    正在反汇编...")
        capstone = CapstoneEngine(fw, mode='thumb')

        if mode == 'single' and address:
            addr = int(address, 16)
            instructions = capstone.disasm_function(addr, max_size=4096)
            temp_asm_file = f"{output}.temp.asm"

            # Write temporary ASM file
            with open(temp_asm_file, 'w', encoding='utf-8') as f:
                f.write("; Single function disassembly\n")
                f.write(f"; Function @ 0x{addr:08X}\n\n")
                for ins in instructions:
                    bytes_hex = " ".join(f"{b:02X}" for b in ins['bytes'])
                    f.write(f"{ins['address']:08X}:  {bytes_hex:12s}  {ins['mnemonic']:8s} {ins['op_str']}\n")

            console.print(f"    [green]反汇编了 {len(instructions)} 条指令[/green]")
        else:
            # Disassemble entire firmware
            temp_asm_file = f"{output}.temp.asm"
            with Progress() as progress:
                task = progress.add_task("[cyan]反汇编固件...", total=len(fw.sections))
                with open(temp_asm_file, 'w', encoding='utf-8') as f:
                    f.write("; STM32 Firmware Disassembly\n")
                    f.write(f"; Source: {firmware}\n")
                    f.write(f"; Mode: thumb\n\n")

                    for sec in fw.sections:
                        if sec['size'] > 0:
                            try:
                                sec_instructions = capstone.disasm_range(sec['addr'], sec['size'])
                                f.write(f"; Section: {sec['name']} (0x{sec['addr']:08X} - 0x{sec['addr'] + sec['size']:08X})\n\n")
                                for ins in sec_instructions:
                                    bytes_hex = " ".join(f"{b:02X}" for b in ins['bytes'])
                                    f.write(f"{ins['address']:08X}:  {bytes_hex:12s}  {ins['mnemonic']:8s} {ins['op_str']}\n")
                                f.write("\n")
                                progress.update(task, advance=1)
                                console.print(f"    段 {sec['name']}: {len(sec_instructions)} 条指令")
                            except Exception as e:
                                console.print(f"    [yellow]段 {sec['name']} 失败: {e}[/yellow]")

    # Step 2: Extract/Load strings
    temp_strings_file = strings_file
    if not strings_file:
        console.print(f"    正在提取字符串...")
        str_extractor = StringExtractor(fw)
        strings = str_extractor.extract_all(min_len=4, enable_chinese=True)
        console.print(f"    [green]找到 {len(strings)} 个字符串[/green]")

        # Apply LLM filter if requested
        if use_llm_filter:
            console.print(f"    正在使用 LLM 过滤字符串...")

            try:
                from stm32_reveng.llm import LLMAnalyzer

                llm_kwargs = {}
                if model:
                    llm_kwargs['model'] = model
                if api_key:
                    llm_kwargs['api_key'] = api_key
                if api_url:
                    llm_kwargs['api_url'] = api_url
                llm_kwargs['max_tokens'] = llm_settings['max_tokens']
                llm_kwargs['temperature'] = llm_settings['temperature']
                llm_kwargs['processor_model'] = hardware_config['processor_model']
                llm_kwargs['hardware_description'] = hardware_config['hardware_description']

                analyzer = LLMAnalyzer(provider=llm, **llm_kwargs)

                original_count = len(strings)
                strings = str_extractor.filter_with_llm(strings, analyzer, min_confidence=0.6)
                console.print(f"    [green]LLM 过滤: {original_count} → {len(strings)} 条[/green]")
            except Exception as e:
                console.print(f"    [yellow]LLM 过滤失败: {e}，使用原始字符串[/yellow]")

        # Write temporary strings file
        temp_strings_file = f"{output}.temp.strings"
        with open(temp_strings_file, 'w', encoding='utf-8') as f:
            for s in strings:
                f.write(f"0x{s['address']:08X}: {s['value']}\n")
        console.print(f"    [green]字符串已保存到临时文件[/green]")

    # Step 3: Decompile
    console.print("\n[cyan]步骤 3: 反编译为 C 代码 (LLM)[/cyan]")

    try:
        from stm32_reveng.llm import LLMAnalyzer
        from stm32_reveng.decompile import Decompiler, create_hardware_info_from_config

        # Prepare LLM kwargs
        llm_kwargs = {}
        if model:
            llm_kwargs['model'] = model
        if api_key:
            llm_kwargs['api_key'] = api_key
        if api_url:
            llm_kwargs['api_url'] = api_url
        llm_kwargs['max_tokens'] = llm_settings['max_tokens']
        llm_kwargs['temperature'] = llm_settings['temperature']
        llm_kwargs['processor_model'] = hardware_config['processor_model']
        llm_kwargs['hardware_description'] = hardware_config['hardware_description']

        analyzer = LLMAnalyzer(provider=llm, **llm_kwargs)

        # Build hardware config
        hw_config_dict = {
            'processor_model': hardware_config['processor_model'],
            'hardware_description': hardware_config['hardware_description'],
            'architecture': 'ARM Cortex-M',
            'instruction_set': 'Thumb-2',
            'memory_map': [],
            'peripherals': [],
        }

        decompiler = Decompiler.from_config(hw_config_dict, analyzer, verbose=True)

        # Perform decompilation
        if mode == 'single' and address:
            addr = int(address, 16)
            console.print(f"\n[bold cyan]反编译函数 @ 0x{addr:08X}[/bold cyan]")

            with console.status("[bold green]调用 LLM 生成 C 代码..."):
                c_code = decompiler.decompile_function(
                    temp_asm_file,
                    addr,
                    temp_strings_file,
                    None  # Don't save yet
                )
        else:
            console.print(f"\n[bold cyan]反编译整个固件[/bold cyan]")

            with console.status("[bold green]调用 LLM 生成 C 代码..."):
                c_code = decompiler.decompile_from_files(
                    temp_asm_file,
                    temp_strings_file,
                    None  # Don't save yet
                )

        # Display C code
        console.print(Panel(c_code, title="生成的 C 代码", border_style="green"))

        # Save to file
        with open(output, 'w', encoding='utf-8') as f:
            f.write(c_code)
        console.print(f"\n[bold green]C 代码已保存:[/bold green] {output}")

        # Clean up temporary files
        if not asm_file and Path(temp_asm_file).exists():
            Path(temp_asm_file).unlink()
        if not strings_file and Path(temp_strings_file).exists():
            Path(temp_strings_file).unlink()

    except ImportError as e:
        console.print(f"[bold red]错误:[/bold red] LLM 模块未安装: {e}")
    except Exception as e:
        console.print(f"[bold red]错误:[/bold red] {e}")
        import traceback
        console.print(f"[dim]{traceback.format_exc()}[/dim]")


@cli.command()
@click.argument('firmware', type=click.Path(exists=True))
@click.option('--llm', help='LLM 提供者（openai/claude/ollama/generic）')
@click.option('--llm-model', help='LLM 模型名称')
@click.option('--api-url', help='LLM API URL（仅用于 generic provider）')
@click.option('--api-key', help='LLM API Key（优先级高于配置文件）')
def chat(firmware, llm, llm_model, api_url, api_key):
    """交互式问答模式"""
    console.print(f"[bold green]交互模式:[/bold green] {firmware}")
    if llm:
        console.print(f"[cyan]LLM 提供者:[/cyan] {llm}")
    else:
        console.print("[bold red]请指定 --llm 参数[/bold red]")
        return

    console.print("[dim]输入 'exit' 退出交互模式[/dim]")

    # Load firmware
    fw = Firmware.create(firmware)
    fw.load()
    capstone = CapstoneEngine(fw, mode='thumb')

    # Load config from file (priority: cmdline > env > config)
    provider_config = _load_llm_config(llm)

    # Load LLM settings from config
    llm_settings = _config.get_llm_settings()
    hardware_info = _config.get_hardware_info()

    # Merge config with command line options
    if llm == 'generic':
        api_url = api_url or provider_config.get('api_url')
        api_key = api_key or provider_config.get('api_key')
        model = llm_model or provider_config.get('model')
    elif llm == 'openai':
        api_key = api_key or provider_config.get('api_key')
        model = llm_model or provider_config.get('model')
        api_url = provider_config.get('base_url')
    elif llm == 'claude':
        api_key = api_key or provider_config.get('api_key')
        model = llm_model or provider_config.get('model')
        api_url = None
    elif llm == 'ollama':
        api_url = provider_config.get('base_url')
        model = llm_model or provider_config.get('model')
        api_key = None
    else:
        console.print(f"[bold red]错误:[/bold red] 不支持的 LLM 提供者: {llm}")
        return

    # Initialize LLM
    try:
        from stm32_reveng.llm import LLMAnalyzer

        llm_kwargs = {}
        if model:
            llm_kwargs['model'] = model
        if api_key:
            llm_kwargs['api_key'] = api_key
        if api_url:
            llm_kwargs['api_url'] = api_url

        # Add LLM settings from config
        llm_kwargs['max_tokens'] = llm_settings['max_tokens']
        llm_kwargs['temperature'] = llm_settings['temperature']

        # Add hardware information
        llm_kwargs['processor_model'] = hardware_info['processor_model']
        llm_kwargs['hardware_description'] = hardware_info['hardware_description']

        analyzer = LLMAnalyzer(provider=llm, **llm_kwargs)

        while True:
            question = console.input("\n[bold cyan]请输入问题:[/bold cyan] ")

            if question.lower() in ['exit', 'quit']:
                break

            if not question:
                continue

            try:
                # Get context around question
                if fw.entry_point:
                    instructions = capstone.disasm_function(fw.entry_point, max_size=500)
                else:
                    instructions = []

                asm_code = "\n".join(
                    f"0x{i['address']:08X}:  {i['mnemonic']:8s} {i['op_str']}"
                    for i in instructions[:50]
                )

                with console.status("[bold green]思考中..."):
                    answer = analyzer.ask_question(asm_code, question, use_history=True)

                console.print(Panel(answer, border_style="cyan"))
            except Exception as e:
                console.print(f"[bold red]错误:[/bold red] {e}")

        console.print("[green]再见![/green]")
    except ImportError as e:
        console.print(f"[bold red]错误:[/bold red] LLM 模块未安装: {e}")


@cli.command()
@click.option('--output', '-o', help='输出文件路径')
def init_config(output):
    """生成示例配置文件"""
    config = Config()
    if output:
        output_path = config.save_example_config(output)
    else:
        output_path = config.save_example_config()
    console.print(f"[bold green]✓ 示例配置文件已生成:[/bold green] {output_path}")
    console.print("[dim]提示: 编辑配置文件后，可以放到以下位置之一:[/dim]")
    console.print("  • ~/.config/stm32_reveng/config.ini  (推荐，用户级配置)")
    console.print("  • ./stm32_reveng.ini                (项目级配置)")
    console.print("  • ./.stm32_reveng.ini               (项目级配置)")


@cli.command()
@click.option('--strings-file', help='字符串文件路径')
@click.option('--asm-file', help='反汇编文件路径（仅用于 LLM 模式）')
@click.option('--output', '-o', help='输出 C 代码文件路径')
@click.option('--type', type=click.Choice(['complete', 'stubs', 'peripherals']), default='complete',
              help='生成类型：complete=完整固件模板, stubs=函数存根, peripherals=外设函数')
@click.option('--llm', help='LLM 提供者（openai/claude/ollama/generic），使用 LLM 生成代码')
@click.option('--llm-model', help='LLM 模型名称')
@click.option('--api-url', help='LLM API URL（仅用于 generic provider）')
@click.option('--api-key', help='LLM API Key（优先级高于配置文件）')
def generate(strings_file, asm_file, output, type, llm, llm_model, api_url, api_key):
    """根据配置生成符合反编译输出格式的固件 C 代码"""
    console.print("[bold green]生成固件 C 代码:[/bold green]")
    console.print(f"[yellow]生成类型:[/yellow] {type}")

    # Load hardware configuration
    hardware_config = _config.get_hardware_info()
    console.print(f"[cyan]处理器型号:[/cyan] {hardware_config['processor_model']}")
    console.print(f"[cyan]硬件描述:[/cyan] {hardware_config['hardware_description']}")

    # Load full config for additional settings
    config_dict = {
        'processor_model': hardware_config['processor_model'],
        'hardware_description': hardware_config['hardware_description'],
        'architecture': 'ARM Cortex-M',
        'instruction_set': 'Thumb-2',
        'memory_map': [],
        'peripherals': [],
    }

    # Determine output file
    if not output:
        output = f"firmware_{type}.c"

    try:
        from stm32_reveng.generate import CodeGenerator

        generator = CodeGenerator.from_config(config_dict)

        # Check if LLM should be used
        use_llm = llm is not None

        if use_llm:
            console.print(f"[cyan]LLM 提供者:[/cyan] {llm}")

            # Load LLM config from file (priority: cmdline > env > config)
            provider_config = _load_llm_config(llm)

            # Load LLM settings from config
            llm_settings = _config.get_llm_settings()

            # Merge config with command line options
            if llm == 'generic':
                api_url = api_url or provider_config.get('api_url')
                api_key = api_key or provider_config.get('api_key')
                model = llm_model or provider_config.get('model')
            elif llm == 'openai':
                api_key = api_key or provider_config.get('api_key')
                model = llm_model or provider_config.get('model')
                api_url = provider_config.get('base_url')
            elif llm == 'claude':
                api_key = api_key or provider_config.get('api_key')
                model = llm_model or provider_config.get('model')
                api_url = None
            elif llm == 'ollama':
                api_url = provider_config.get('base_url')
                model = llm_model or provider_config.get('model')
                api_key = None
            else:
                console.print(f"[bold red]错误:[/bold red] 不支持的 LLM 提供者: {llm}")
                return

            # Initialize LLM
            from stm32_reveng.llm import LLMAnalyzer

            llm_kwargs = {}
            if model:
                llm_kwargs['model'] = model
            if api_key:
                llm_kwargs['api_key'] = api_key
            if api_url:
                llm_kwargs['api_url'] = api_url

            # Add LLM settings from config
            llm_kwargs['max_tokens'] = llm_settings['max_tokens']
            llm_kwargs['temperature'] = llm_settings['temperature']

            # Add hardware information
            llm_kwargs['processor_model'] = hardware_config['processor_model']
            llm_kwargs['hardware_description'] = hardware_config['hardware_description']

            analyzer = LLMAnalyzer(provider=llm, **llm_kwargs)

            console.print(f"\n[cyan]正在使用 LLM 生成 C 代码...[/cyan]")

            # Generate with LLM
            c_code = generator.generate_with_llm(
                llm_analyzer=analyzer,
                strings_file=strings_file,
                asm_file=asm_file,
                output_file=output,
                verbose=True
            )

        else:
            console.print(f"\n[cyan]正在生成 C 代码...[/cyan]")

            # Generate based on type
            if type == 'complete':
                c_code = generator.generate_complete_template(
                    strings_file=strings_file,
                    output_file=output
                )
            elif type == 'stubs':
                c_code = generator.generate_stubs_only(
                    strings_file=strings_file,
                    output_file=output
                )
            elif type == 'peripherals':
                c_code = generator.generate_peripheral_functions(
                    output_file=output
                )

        # Display summary
        console.print(Panel.fit(
            f"✓ C 代码已生成\n\n"
            f"文件: {output}\n"
            f"类型: {type}\n"
            f"处理器: {hardware_config['processor_model']}",
            title="生成完成",
            border_style="green"
        ))

        console.print(f"\n[dim]提示: 生成的代码与反编译输出格式一致，可以作为固件开发的基础框架[/dim]")

    except ImportError as e:
        console.print(f"[bold red]错误:[/bold red] 生成模块未安装: {e}")
    except Exception as e:
        console.print(f"[bold red]错误:[/bold red] {e}")
        import traceback
        console.print(f"[dim]{traceback.format_exc()}[/dim]")


@cli.command()
def version():
    """显示版本信息"""
    console.print(Panel.fit(
        "[bold]STM32 固件逆向分析工具[/bold]\n\n"
        "版本: 0.1.0\n"
        "[dim]静态分析 + LLM 辅助（无动态模拟依赖）[/dim]\n"
        "许可: MIT License",
        title="版本信息",
        border_style="magenta"
    ))


if __name__ == '__main__':
    cli()
