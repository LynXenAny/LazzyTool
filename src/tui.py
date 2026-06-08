"""
文本用户界面模块
"""

import sys
from typing import List, Optional, Callable
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich import box

from src.environment import EnvironmentManager
from src.downloader import DownloadManager
from src.backup import BackupManager
from src.models import Environment, EnvironmentStatus
from src.logger import get_logger

console = Console()
logger = get_logger("tui")


class TUI:
    """文本用户界面"""
    
    def __init__(self):
        self.env_mgr = EnvironmentManager()
        self.running = True
    
    def run(self):
        """运行 TUI"""
        console.clear()
        self._show_welcome()
        
        while self.running:
            self._main_menu()
    
    def _show_welcome(self):
        """显示欢迎界面"""
        from src import __version__
        
        welcome = Panel(
            "[bold blue]LazzyTool[/bold blue] v{version}\n\n"
            "欢迎来到 LazzyTool - Proot 环境管理器\n\n"
            "在 Android Termux 上轻松管理您的 Linux 发行版\n\n"
            "[yellow]使用上下键导航，回车选择，ESC 返回[/yellow]".format(version=__version__),
            title=":rocket: LazzyTool",
            border_style="blue",
            padding=(1, 2)
        )
        
        console.print(welcome)
        console.input("\n按回车继续...")
    
    def _main_menu(self):
        """主菜单"""
        menu_items = [
            ("📋 环境列表", self.cmd_list),
            ("➕ 创建环境", self.cmd_create),
            ("🚀 启动环境", self.cmd_start),
            ("⏹️  停止环境", self.cmd_stop),
            ("🗑️  删除环境", self.cmd_delete),
            ("📦 导出环境", self.cmd_export),
            ("📥 导入环境", self.cmd_import),
            ("ℹ️  支持的发行版", self.cmd_list_distros),
            ("❌ 退出", self.cmd_exit)
        ]
        
        while True:
            console.clear()
            console.print("\n[bold blue]主菜单[/bold blue]\n")
            
            for i, (text, _) in enumerate(menu_items, 1):
                style = "cyan" if i % 2 == 1 else "white"
                console.print(f"  [bold {style}]{i}. {text}[/bold {style}]")
            
            try:
                choice = console.input("\n选择 [1-9]: ")
                
                if choice.isdigit() and 1 <= int(choice) <= len(menu_items):
                    _, func = menu_items[int(choice) - 1]
                    func()
                    break
            except KeyboardInterrupt:
                self.cmd_exit()
    
    def cmd_list(self):
        """列出环境"""
        console.clear()
        console.print("\n[bold blue]环境列表[/bold blue]\n")
        
        environments = self.env_mgr.list()
        
        if not environments:
            console.print("\n[yellow]暂无环境[/yellow]")
            console.print("\n提示：选择'创建环境'来创建第一个环境")
            console.input("\n按回车返回...")
            return
        
        table = Table(
            box=box.ROUNDED,
            header_style="bold blue"
        )
        
        table.add_column("名称", style="cyan")
        table.add_column("发行版", style="magenta")
        table.add_column("状态", justify="center")
        table.add_column("大小 (MB)", justify="right")
        table.add_column("创建时间")
        
        for env in environments:
            status_style = "green" if env.status == "running" else "white"
            table.add_row(
                env.name,
                env.distro,
                f"[{status_style}]{env.status}[/{status_style}]",
                str(env.size_mb),
                env.created_at[:19].replace('T', ' ')
            )
        
        console.print(table)
        console.input("\n按回车返回...")
    
    def cmd_create(self):
        """创建环境"""
        console.clear()
        console.print("\n[bold blue]创建新环境[/bold blue]\n")
        
        # 获取环境名称
        name = console.input("环境名称：")
        if not name:
            console.print("\n[yellow]已取消[/yellow]")
            console.input("按回车返回...")
            return
        
        # 选择发行版
        downloader = DownloadManager()
        distros = downloader.get_supported_distros()
        
        console.print("\n选择发行版：")
        distro_list = list(distros.keys())
        
        for i, distro_id in enumerate(distro_list, 1):
            info = distros[distro_id]
            console.print(f"  {i}. {distro_id} - {info['description']}")
        
        try:
            choice = console.input("\n选择 [1-{}]: ".format(len(distro_list)))
            if choice.isdigit() and 1 <= int(choice) <= len(distro_list):
                distro = distro_list[int(choice) - 1]
                
                # 确认创建
                if Confirm.ask(f"\n确定要创建环境 '{name}' ({distro}) 吗？"):
                    try:
                        self.env_mgr.create(name=name, distro_name=distro)
                        console.print("\n[green]创建成功![/green]")
                    except Exception as e:
                        console.print(f"\n[red]错误：{e}[/red]")
                else:
                    console.print("\n[yellow]已取消[/yellow]")
        except KeyboardInterrupt:
            pass
        
        console.input("按回车返回...")
    
    def cmd_start(self):
        """启动环境"""
        console.clear()
        console.print("\n[bold blue]启动环境[/bold blue]\n")
        
        environments = self.env_mgr.list()
        
        if not environments:
            console.print("\n[yellow]暂无环境[/yellow]")
            console.input("按回车返回...")
            return
        
        # 过滤已运行的环境
        stopped_envs = [e for e in environments if e.status != EnvironmentStatus.RUNNING.value]
        
        if not stopped_envs:
            console.print("\n[yellow]所有环境已在运行中[/yellow]")
            console.input("按回车返回...")
            return
        
        console.print("选择要启动的环境：")
        for i, env in enumerate(stopped_envs, 1):
            console.print(f"  {i}. {env.name} ({env.distro})")
        
        try:
            choice = console.input("\n选择 [1-{}]: ".format(len(stopped_envs)))
            if choice.isdigit() and 1 <= int(choice) <= len(stopped_envs):
                env = stopped_envs[int(choice) - 1]
                
                try:
                    pid = self.env_mgr.start(env.name)
                    console.print(f"\n[green]环境已启动 (PID: {pid})[/green]")
                except Exception as e:
                    console.print(f"\n[red]错误：{e}[/red]")
        except KeyboardInterrupt:
            pass
        
        console.input("按回车返回...")
    
    def cmd_stop(self):
        """停止环境"""
        console.clear()
        console.print("\n[bold blue]停止环境[/bold blue]\n")
        
        environments = self.env_mgr.list()
        
        if not environments:
            console.print("\n[yellow]暂无环境[/yellow]")
            console.input("按回车返回...")
            return
        
        # 过滤运行中的环境
        running_envs = [e for e in environments if e.status == EnvironmentStatus.RUNNING.value]
        
        if not running_envs:
            console.print("\n[yellow]没有运行中的环境[/yellow]")
            console.input("按回车返回...")
            return
        
        console.print("选择要停止的环境：")
        for i, env in enumerate(running_envs, 1):
            console.print(f"  {i}. {env.name} ({env.distro})")
        
        try:
            choice = console.input("\n选择 [1-{}]: ".format(len(running_envs)))
            if choice.isdigit() and 1 <= int(choice) <= len(running_envs):
                env = running_envs[int(choice) - 1]
                
                try:
                    self.env_mgr.stop(env.name)
                    console.print("\n[green]环境已停止[/green]")
                except Exception as e:
                    console.print(f"\n[red]错误：{e}[/red]")
        except KeyboardInterrupt:
            pass
        
        console.input("按回车返回...")
    
    def cmd_delete(self):
        """删除环境"""
        console.clear()
        console.print("\n[bold red]删除环境[/bold red]\n")
        
        environments = self.env_mgr.list()
        
        if not environments:
            console.print("\n[yellow]暂无环境[/yellow]")
            console.input("按回车返回...")
            return
        
        console.print("选择要删除的环境：")
        for i, env in enumerate(environments, 1):
            console.print(f"  {i}. {env.name} ({env.distro}) - {env.status}")
        
        try:
            choice = console.input("\n选择 [1-{}]: ".format(len(environments)))
            if choice.isdigit() and 1 <= int(choice) <= len(environments):
                env = environments[int(choice) - 1]
                
                if Confirm.ask(f"\n确定要删除 '{env.name}' 吗？此操作不可恢复!"):
                    try:
                        self.env_mgr.delete(env.name, force=True)
                        console.print("\n[green]环境已删除[/green]")
                    except Exception as e:
                        console.print(f"\n[red]错误：{e}[/red]")
                else:
                    console.print("\n[yellow]已取消[/yellow]")
        except KeyboardInterrupt:
            pass
        
        console.input("按回车返回...")
    
    def cmd_export(self):
        """导出环境"""
        console.clear()
        console.print("\n[bold blue]导出环境[/bold blue]\n")
        
        environments = self.env_mgr.list()
        
        if not environments:
            console.print("\n[yellow]暂无环境[/yellow]")
            console.input("按回车返回...")
            return
        
        console.print("选择要导出的环境：")
        for i, env in enumerate(environments, 1):
            console.print(f"  {i}. {env.name} ({env.distro})")
        
        try:
            choice = console.input("\n选择 [1-{}]: ".format(len(environments)))
            if choice.isdigit() and 1 <= int(choice) <= len(environments):
                env = environments[int(choice) - 1]
                
                output_path = console.input("输出文件路径：")
                if output_path:
                    backup_mgr = BackupManager()
                    try:
                        backup_mgr.export(name=env.name, output_path=output_path)
                    except Exception as e:
                        console.print(f"\n[red]错误：{e}[/red]")
        except KeyboardInterrupt:
            pass
        
        console.input("按回车返回...")
    
    def cmd_import(self):
        """导入环境"""
        console.clear()
        console.print("\n[bold blue]导入环境[/bold blue]\n")
        
        archive_path = console.input("压缩文件路径：")
        if not archive_path:
            console.print("\n[yellow]已取消[/yellow]")
            console.input("按回车返回...")
            return
        
        name = console.input("环境名称（可选，回车使用默认名称）：")
        
        backup_mgr = BackupManager()
        try:
            backup_mgr.import_env(
                archive_path=archive_path,
                name=name if name else None
            )
        except Exception as e:
            console.print(f"\n[red]错误：{e}[/red]")
        
        console.input("按回车返回...")
    
    def cmd_list_distros(self):
        """列出支持的发行版"""
        console.clear()
        console.print("\n[bold blue]支持的 Linux 发行版[/bold blue]\n")
        
        downloader = DownloadManager()
        distros = downloader.get_supported_distros()
        
        table = Table(box=box.ROUNDED, header_style="bold blue")
        table.add_column("名称", style="cyan")
        table.add_column("版本", style="magenta")
        table.add_column("架构")
        table.add_column("描述")
        
        for distro_id, info in distros.items():
            table.add_row(
                distro_id,
                info['version'],
                info['architecture'],
                info['description']
            )
        
        console.print(table)
        console.input("\n按回车返回...")
    
    def cmd_exit(self):
        """退出"""
        console.clear()
        console.print("\n[bold]感谢使用 LazzyTool![/bold]\n")
        self.running = False


def run_tui():
    """运行 TUI 的入口函数"""
    tu = TUI()
    tu.run()


if __name__ == '__main__':
    run_tui()
