"""
命令行界面模块
"""

import argparse
import sys
from typing import List, Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from src.environment import EnvironmentManager
from src.backup import BackupManager
from src.downloader import DownloadManager
from src.logger import get_logger, ErrorCodes, get_error_message, LazzyToolError
from src.models import Environment, EnvironmentStatus

console = Console()
logger = get_logger("cli")


class CLI:
    """命令行界面"""
    
    def __init__(self):
        self.env_mgr = EnvironmentManager()
    
    def run(self, args: Optional[List[str]] = None):
        """运行 CLI"""
        parser = self._create_parser()
        parsed_args = parser.parse_args(args)
        
        try:
            if hasattr(parsed_args, 'func'):
                parsed_args.func(parsed_args)
            else:
                self.cmd_list(parsed_args)
        except LazzyToolError as e:
            console.print(f"\n[red][ERROR][/red] {e}")
            sys.exit(e.code)
        except KeyboardInterrupt:
            console.print("\n[yellow]操作已取消[/yellow]")
            sys.exit(130)
        except Exception as e:
            logger.exception(f"未处理的错误: {e}")
            console.print(f"\n[red][ERROR][/red] 发生未知错误：{str(e)}")
            sys.exit(1)
    
    def _create_parser(self) -> argparse.ArgumentParser:
        """创建参数解析器"""
        parser = argparse.ArgumentParser(
            prog='lazzytool',
            description='LazzyTool - Proot 环境管理器',
            epilog='使用 %(prog)s <command> --help 查看具体命令的帮助'
        )
        
        subparsers = parser.add_subparsers(
            dest='command',
            title='commands',
            description='可用命令'
        )
        
        # create 命令
        create_parser = subparsers.add_parser(
            'create',
            help='创建新的 proot 环境',
            description='下载指定的 Linux 发行版并创建新的 proot 环境'
        )
        create_parser.add_argument(
            '-n', '--name',
            required=True,
            help='环境名称'
        )
        create_parser.add_argument(
            '-d', '--distro',
            required=True,
            help='发行版名称 (如：ubuntu-22.04, debian-12, archlinux, alpine-3.19)'
        )
        create_parser.add_argument(
            '-f', '--force',
            action='store_true',
            help='强制覆盖已存在的环境'
        )
        create_parser.set_defaults(func=self.cmd_create)
        
        # start 命令
        start_parser = subparsers.add_parser(
            'start',
            help='启动 proot 环境',
            description='启动指定的 proot 环境'
        )
        start_parser.add_argument(
            '-n', '--name',
            required=True,
            help='环境名称'
        )
        start_parser.set_defaults(func=self.cmd_start)
        
        # stop 命令
        stop_parser = subparsers.add_parser(
            'stop',
            help='停止 proot 环境',
            description='停止指定的 proot 环境'
        )
        stop_parser.add_argument(
            '-n', '--name',
            required=True,
            help='环境名称'
        )
        stop_parser.set_defaults(func=self.cmd_stop)
        
        # delete 命令
        delete_parser = subparsers.add_parser(
            'delete',
            help='删除 proot 环境',
            description='删除指定的 proot 环境'
        )
        delete_parser.add_argument(
            '-n', '--name',
            required=True,
            help='环境名称'
        )
        delete_parser.add_argument(
            '-f', '--force',
            action='store_true',
            help='强制删除，不确认'
        )
        delete_parser.set_defaults(func=self.cmd_delete)
        
        # list 命令
        list_parser = subparsers.add_parser(
            'list',
            help='列出所有环境',
            description='显示所有已创建的 proot 环境'
        )
        list_parser.add_argument(
            '--format',
            choices=['table', 'json', 'simple'],
            default='table',
            help='输出格式'
        )
        list_parser.set_defaults(func=self.cmd_list)
        
        # export 命令
        export_parser = subparsers.add_parser(
            'export',
            help='导出环境',
            description='将 proot 环境导出为压缩包'
        )
        export_parser.add_argument(
            '-n', '--name',
            required=True,
            help='环境名称'
        )
        export_parser.add_argument(
            '-o', '--output',
            required=True,
            help='输出文件路径'
        )
        export_parser.add_argument(
            '--no-compress',
            action='store_true',
            help='不压缩，仅打包为 tar'
        )
        export_parser.set_defaults(func=self.cmd_export)
        
        # import 命令
        import_parser = subparsers.add_parser(
            'import',
            help='导入环境',
            description='从压缩包导入 proot 环境'
        )
        import_parser.add_argument(
            '-f', '--file',
            required=True,
            help='压缩包路径'
        )
        import_parser.add_argument(
            '-n', '--name',
            help='环境名称（默认使用压缩包文件名）'
        )
        import_parser.add_argument(
            '--force',
            action='store_true',
            help='覆盖已存在的环境'
        )
        import_parser.set_defaults(func=self.cmd_import)
        
        # list-distros 命令
        distros_parser = subparsers.add_parser(
            'list-distros',
            help='列出支持的发行版',
            description='显示所有支持的 Linux 发行版'
        )
        distros_parser.set_defaults(func=self.cmd_list_distros)
        
        # version 命令
        version_parser = subparsers.add_parser(
            'version',
            help='显示版本信息'
        )
        version_parser.set_defaults(func=self.cmd_version)
        
        return parser
    
    def cmd_create(self, args):
        """创建环境"""
        console.print(f"\n[bold blue]创建环境：{args.name}[/bold blue]")
        console.print(f"发行版：{args.distro}\n")
        
        self.env_mgr.create(
            name=args.name,
            distro_name=args.distro,
            force=args.force
        )
    
    def cmd_start(self, args):
        """启动环境"""
        console.print(f"\n[bold blue]启动环境：{args.name}[/bold blue]\n")
        pid = self.env_mgr.start(args.name)
        
        console.print(f"\n[yellow]提示：环境已在后台运行 (PID: {pid})[/yellow]")
        console.print("[yellow]要进入环境，请使用：proot -r <环境路径> -w /root -0 /bin/bash[/yellow]")
    
    def cmd_stop(self, args):
        """停止环境"""
        console.print(f"\n[bold blue]停止环境：{args.name}[/bold blue]\n")
        self.env_mgr.stop(args.name)
    
    def cmd_delete(self, args):
        """删除环境"""
        if not args.force:
            # 请求确认
            response = console.input(
                f"[red]确定要删除环境 '{args.name}' 吗？此操作不可恢复！(yes/no): [/red]"
            )
            if response.lower() != 'yes':
                console.print("\n[yellow]操作已取消[/yellow]")
                return
        
        console.print(f"\n[bold blue]删除环境：{args.name}[/bold blue]\n")
        self.env_mgr.delete(args.name, force=args.force)
    
    def cmd_list(self, args):
        """列出环境"""
        environments = self.env_mgr.list()
        
        if not environments:
            console.print("\n[yellow]暂无环境，使用 'lazzytool create' 创建第一个环境[/yellow]")
            return
        
        if args.format == 'json':
            import json
            envs = [env.to_dict() for env in environments]
            console.print(json.dumps(envs, indent=2))
        elif args.format == 'simple':
            for env in environments:
                status_color = "green" if env.status == "running" else "white"
                console.print(f"{env.name} [{status_color}]({env.status})[/{status_color}] - {env.distro}")
        else:
            # 表格格式
            table = Table(
                title="LazzyTool 环境列表",
                box=box.ROUNDED,
                header_style="bold blue",
                show_lines=True
            )
            
            table.add_column("名称", style="cyan")
            table.add_column("发行版", style="magenta")
            table.add_column("状态", justify="center")
            table.add_column("大小 (MB)", justify="right")
            table.add_column("创建时间", style="yellow")
            
            for env in environments:
                status_style = "green" if env.status == "running" else "white"
                table.add_row(
                    env.name,
                    env.distro,
                    f"[{status_style}]{env.status}[/{status_style}]",
                    str(env.size_mb),
                    env.created_at[:19].replace('T', ' ')
                )
            
            console.print()
            console.print(table)
    
    def cmd_export(self, args):
        """导出环境"""
        console.print(f"\n[bold blue]导出环境：{args.name}[/bold blue]")
        console.print(f"输出文件：{args.output}\n")
        
        backup_mgr = BackupManager()
        backup_mgr.export(
            name=args.name,
            output_path=args.output,
            compress=not args.no_compress
        )
    
    def cmd_import(self, args):
        """导入环境"""
        console.print(f"\n[bold blue]导入环境[/bold blue]")
        console.print(f"压缩文件：{args.file}")
        if args.name:
            console.print(f"环境名称：{args.name}\n")
        
        backup_mgr = BackupManager()
        backup_mgr.import_env(
            archive_path=args.file,
            name=args.name,
            force=args.force
        )
    
    def cmd_list_distros(self, args):
        """列出支持的发行版"""
        downloader = DownloadManager()
        distros = downloader.get_supported_distros()
        
        table = Table(
            title="支持的 Linux 发行版",
            box=box.ROUNDED,
            header_style="bold blue"
        )
        
        table.add_column("名称", style="cyan")
        table.add_column("版本", style="magenta")
        table.add_column("架构", justify="center")
        table.add_column("描述")
        
        for distro_id, info in distros.items():
            table.add_row(
                distro_id,
                info['version'],
                info['architecture'],
                info['description']
            )
        
        console.print()
        console.print(table)
    
    def cmd_version(self, args):
        """显示版本"""
        from src import __version__
        
        console.print(Panel(
            f"[bold]LazzyTool[/bold] v{__version__}\n\n"
            "Proot 环境管理器 - 在 Android Termux 上管理 Linux 发行版",
            title=":rocket: LazzyTool",
            border_style="blue"
        ))


def main():
    """主入口点"""
    cli = CLI()
    cli.run()


if __name__ == '__main__':
    main()
