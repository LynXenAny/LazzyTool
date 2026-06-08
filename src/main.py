#!/usr/bin/env python3
"""
LazzyTool - 主入口

Proot 环境管理器 - 在 Android Termux 上管理 Linux 发行版

用法:
    python src/main.py          # 运行 TUI 界面
    python src/main.py --help   # 查看 CLI 帮助
    python src/main.py create   # 使用 CLI 创建环境
"""

import sys
import os

# 添加 src 目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src import __version__
from rich.console import Console

console = Console()


def main():
    """主入口"""
    # 检查是否在 Termux 环境中
    if not os.environ.get('PREFIX'):
        console.print(
            "[yellow]警告：[/yellow] 似乎不在 Termux 环境中运行。\n"
            "LazzyTool 专为 Android Termux 设计。"
        )
    
    # 无参数时运行 TUI，否则使用 CLI
    if len(sys.argv) == 1:
        from src.tui import run_tui
        run_tui()
    else:
        from src.cli import main as cli_main
        cli_main()


if __name__ == '__main__':
    main()
