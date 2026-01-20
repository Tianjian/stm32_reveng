#!/usr/bin/env python3
"""
Generic LLM API Provider 测试脚本

使用方法:
1. 基本测试 (从配置文件读取):
   python test_generic_llm.py

2. 从环境变量读取配置:
   export GENERIC_API_URL="https://api.deepseek.com"
   export GENERIC_API_KEY="your_api_key"
   export GENERIC_MODEL="deepseek-chat"
   python test_generic_llm.py

3. 命令行参数配置:
   python test_generic_llm.py --api-url https://api.deepseek.com --api-key your_key --model deepseek-chat

4. 交互式配置:
   python test_generic_llm.py --interactive

5. 显示帮助:
   python test_generic_llm.py --help

配置文件位置 (优先级从高到低):
- --config 指定的文件
- ~/.config/stm32_reveng/config.ini
- ./stm32_reveng.ini
- ./.stm32_reveng.ini
"""

import os
import sys
from typing import Optional

def test_generic_api(
    api_url: str,
    api_key: str,
    model: str,
    test_prompt: str = "Hello, please respond with 'API connection successful!'",
    verbose: bool = False
) -> bool:
    """
    测试 Generic API 连接和响应
    
    Args:
        api_url: API 端点 URL
        api_key: API 密钥
        model: 模型名称
        test_prompt: 测试提示词
        verbose: 是否显示详细信息
    
    Returns:
        bool: 测试是否成功
    """
    try:
        from stm32_reveng.llm.providers import GenericAPIProvider
        from rich.console import Console
        from rich.panel import Panel
        from rich.syntax import Syntax
        
        console = Console()
        
        # 显示测试配置
        console.print("\n[bold cyan]Generic LLM API Provider 测试[/bold cyan]")
        console.print(Panel.fit(
            f"[bold]API URL:[/bold] {api_url}\n"
            f"[bold]API Key:[/bold] {api_key[:8]}{'*' * (len(api_key) - 8) if api_key else 'N/A'}\n"
            f"[bold]Model:[/bold] {model}\n"
            f"[bold]Test Prompt:[/bold] {test_prompt}",
            title="[yellow]测试配置[/yellow]",
            border_style="blue"
        ))
        
        console.print("\n[green]→[/green] 正在创建 GenericAPIProvider...")
        provider = GenericAPIProvider(api_url=api_url, api_key=api_key, model=model)
        console.print("[green]✓[/green] Provider 创建成功")
        
        if verbose:
            console.print(f"\n[dim]Provider 信息:[/dim]")
            console.print(f"  API URL: {provider.client.base_url}")
            console.print(f"  Model: {provider.model}")
        
        console.print("\n[green]→[/green] 正在发送测试请求...")
        console.print(f"[dim]提示词: {test_prompt}[/dim]")

        response = provider.generate(
            prompt=test_prompt,
            temperature=0.3,
            max_tokens=1000
        )
        
        console.print("\n[green]✓[/green] 请求成功!")
        
        # 显示响应
        console.print(Panel.fit(
            response,
            title="[yellow]API 响应[/yellow]",
            border_style="green"
        ))
        
        # 验证响应内容
        if "successful" in response.lower() or response.strip():
            console.print("\n[bold green]✓ 测试通过! Generic API Provider 配置正确。[bold green]")
            return True
        else:
            console.print("\n[yellow]⚠ 响应为空或不符合预期，请检查配置[/yellow]")
            return False
            
    except ImportError as e:
        print(f"\n[red]✗ 导入错误: {e}[/red]")
        print("[yellow]请确保已安装依赖: pip install -r requirements.txt[/yellow]")
        return False
    except Exception as e:
        from rich.traceback import install
        install()
        from rich.console import Console
        console = Console()
        
        console.print(f"\n[red]✗ 测试失败:[/red] {type(e).__name__}")
        console.print_exception()
        
        print("\n[yellow]常见问题排查:[/yellow]")
        print("1. 检查 API URL 格式是否正确 (应包含协议, 如 https://)")
        print("2. 检查 API Key 是否有效")
        print("3. 检查模型名称是否正确")
        print("4. 检查网络连接是否正常")
        print("5. 某些 API 可能需要额外的请求头或参数")
        
        return False


def interactive_mode() -> tuple:
    """交互式输入配置"""
    print("\n[bold cyan]Generic LLM API 配置向导[/bold cyan]")
    print("=" * 50)
    
    # 显示常见 API 供应商示例
    print("\n[yellow]常见 API 供应商示例:[/yellow]")
    examples = [
        ("DeepSeek", "https://api.deepseek.com", "deepseek-chat"),
        ("智谱 AI (GLM)", "https://open.bigmodel.cn/api/paas/v4/", "glm-4"),
        ("Moonshot (Kimi)", "https://api.moonshot.cn/v1", "moonshot-v1-8k"),
        ("通义千问", "https://dashscope.aliyuncs.com/compatible-mode/v1", "qwen-turbo"),
    ]
    
    for name, url, model in examples:
        print(f"  • {name}: URL={url}, Model={model}")
    
    print("\n" + "=" * 50)
    
    # 获取用户输入
    api_url = input("\n请输入 API URL (例: https://api.deepseek.com): ").strip()
    if not api_url:
        print("[red]API URL 不能为空[/red]")
        sys.exit(1)
    
    # 确保 URL 有协议前缀
    if not api_url.startswith(("http://", "https://")):
        api_url = "https://" + api_url
    
    api_key = input("请输入 API Key: ").strip()
    model = input("请输入模型名称 (例: deepseek-chat): ").strip()
    
    use_default_prompt = input("\n使用默认测试提示词? (Y/n): ").strip().lower()
    if use_default_prompt != 'n':
        test_prompt = "Hello, please respond with 'API connection successful!'"
    else:
        test_prompt = input("请输入自定义测试提示词: ").strip()
    
    verbose = input("\n显示详细信息? (y/N): ").strip().lower() == 'y'
    
    return api_url, api_key, model, test_prompt, verbose


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Generic LLM API Provider 测试工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 从配置文件读取配置 (自动检测)
  python test_generic_llm.py

  # 指定配置文件
  python test_generic_llm.py --config /path/to/config.ini

  # 从环境变量读取配置
  export GENERIC_API_URL="https://api.deepseek.com"
  export GENERIC_API_KEY="your_api_key"
  export GENERIC_MODEL="deepseek-chat"
  python test_generic_llm.py

  # 命令行指定配置
  python test_generic_llm.py --api-url https://api.deepseek.com --api-key your_key --model deepseek-chat

  # 交互式配置
  python test_generic_llm.py --interactive

  # 详细输出模式
  python test_generic_llm.py --api-url https://api.deepseek.com --api-key your_key --model deepseek-chat --verbose

  # 生成示例配置文件
  python test_generic_llm.py --generate-config
        """
    )

    parser.add_argument("--api-url", help="API 端点 URL (优先级最高)")
    parser.add_argument("--api-key", help="API 密钥 (优先级最高)")
    parser.add_argument("--model", help="模型名称 (优先级最高)")
    parser.add_argument("--test-prompt", default="Hello, please respond with 'API connection successful!'",
                       help="测试提示词 (默认: 简单连接测试)")
    parser.add_argument("--config", "-c", help="配置文件路径 (默认: 自动检测)")
    parser.add_argument("--generate-config", action="store_true", help="生成示例配置文件")
    parser.add_argument("-i", "--interactive", action="store_true", help="交互式配置模式")
    parser.add_argument("-v", "--verbose", action="store_true", help="显示详细信息")

    args = parser.parse_args()

    # 生成示例配置文件
    if args.generate_config:
        from stm32_reveng.config import Config
        config = Config()
        output_path = config.save_example_config()
        print(f"[green]✓ 示例配置文件已生成: {output_path}[/green]")
        print("[yellow]提示: 复制并编辑此文件为 ~/.config/stm32_reveng/config.ini 或 ./stm32_reveng.ini[/yellow]")
        sys.exit(0)

    # 加载配置
    if args.config or not all([args.api_url, args.api_key, args.model]):
        from stm32_reveng.config import Config
        config = Config(config_file=args.config)
        generic_config = config.get_generic_config()
        llm_settings = config.get_llm_settings()
    else:
        generic_config = {}
        llm_settings = {}

    # 确定配置来源 (优先级: 命令行 > 环境变量 > 配置文件)
    api_url = args.api_url or os.environ.get("GENERIC_API_URL") or generic_config.get('api_url')
    api_key = args.api_key or os.environ.get("GENERIC_API_KEY") or generic_config.get('api_key')
    model = args.model or os.environ.get("GENERIC_MODEL") or generic_config.get('model')
    test_prompt = args.test_prompt
    verbose = args.verbose

    # 交互式模式
    if args.interactive:
        api_url, api_key, model, test_prompt, verbose = interactive_mode()
    else:
        # 验证必需参数
        if not all([api_url, api_key, model]):
            print("[red]✗ 缺少必需参数[/red]")
            print("\n请通过以下方式之一提供配置:")
            print("1. 使用命令行参数: --api-url --api-key --model")
            print("2. 设置环境变量: GENERIC_API_URL, GENERIC_API_KEY, GENERIC_MODEL")
            print("3. 使用配置文件: ~/.config/stm32_reveng/config.ini 或 ./stm32_reveng.ini")
            print("4. 使用交互式模式: --interactive")
            print("5. 生成示例配置文件: --generate-config")
            print("\n运行 'python test_generic_llm.py --help' 查看详细帮助")
            sys.exit(1)

    # 执行测试
    success = test_generic_api(
        api_url=api_url,
        api_key=api_key,
        model=model,
        test_prompt=test_prompt,
        verbose=verbose
    )

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
