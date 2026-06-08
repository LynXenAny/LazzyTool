"""
导入导出模块
"""

import tarfile
import subprocess
from pathlib import Path
from typing import Optional
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeRemainingColumn

from src.config import get_config
from src.logger import get_logger, ErrorCodes, LazzyToolError
from src.models import Environment

console = Console()
logger = get_logger("backup")


class BackupManager:
    """备份管理器"""
    
    def __init__(self):
        self.config = get_config()
    
    def export(
        self,
        name: str,
        output_path: str,
        compress: bool = True
    ) -> bool:
        """
        导出环境
        
        Args:
            name: 环境名称
            output_path: 输出文件路径
            compress: 是否压缩
            
        Returns:
            导出是否成功
        """
        from src.environment import EnvironmentManager
        
        # 获取环境
        env_mgr = EnvironmentManager()
        env = env_mgr.get(name)
        
        env_path = Path(env.path)
        output = Path(output_path)
        
        if not env_path.exists():
            raise LazzyToolError(
                f"环境目录不存在：{env_path}",
                ErrorCodes.FILE_NOT_FOUND
            )
        
        logger.info(f"开始导出环境：{name} -> {output}")
        
        try:
            # 创建输出目录
            output.parent.mkdir(parents=True, exist_ok=True)
            
            # 压缩模式
            if compress:
                mode = 'w:gz'
                suffix = '.tar.gz'
            else:
                mode = 'w'
                suffix = '.tar'
            
            if not output.name.endswith(suffix):
                output = output.with_suffix(output.suffix + suffix)
            
            # 计算要导出的文件总大小
            total_size = sum(
                f.stat().st_size 
                for f in env_path.rglob('*') 
                if f.is_file()
            )
            
            with console.status(f"[blue]正在导出 {name}...") as status:
                with tarfile.open(output, mode) as tar:
                    # 添加环境目录中所有文件
                    files = list(env_path.rglob('*'))
                    total_files = len([f for f in files if f.is_file()])
                    
                    for i, file_path in enumerate(files):
                        if file_path.is_file():
                            arcname = file_path.relative_to(env_path.parent)
                            tar.add(file_path, arcname=arcname)
                            status.update(
                                f"[blue]正在导出 {name}... ({i+1}/{total_files})"
                            )
            
            # 保存环境元数据
            self._export_metadata(env, output.with_suffix('.json'))
            
            logger.info(f"环境导出完成：{output}")
            console.print(f"[green]✓ 环境 '{name}' 导出成功：{output}[/green]")
            
            return True
            
        except Exception as e:
            if isinstance(e, LazzyToolError):
                raise
            raise LazzyToolError(f"导出失败：{str(e)}", ErrorCodes.EXPORT_FAILED)
    
    def import_env(
        self,
        archive_path: str,
        name: Optional[str] = None,
        force: bool = False
    ) -> Environment:
        """
        导入环境
        
        Args:
            archive_path: 压缩包路径
            name: 新环境名称（可选，使用压缩包中的名称）
            force: 是否覆盖已存在的环境
            
        Returns:
            导入的 Environment 实例
        """
        from src.environment import EnvironmentManager
        
        archive = Path(archive_path)
        
        if not archive.exists():
            raise LazzyToolError(
                f"压缩文件不存在：{archive_path}",
                ErrorCodes.FILE_NOT_FOUND
            )
        
        # 尝试读取元数据
        metadata_path = archive.with_suffix('.json')
        metadata = None
        
        if metadata_path.exists():
            import json
            with open(metadata_path, 'r') as f:
                metadata = json.load(f)
            name = metadata.get('name', name)
        
        if not name:
            # 使用压缩包文件名
            name = archive.stem
            if name.endswith('.tar'):
                name = name[:-4]
            elif name.endswith('.root'):
                name = name[:-5]
        
        env_mgr = EnvironmentManager()
        env_dir = self.config.get_environments_dir()
        env_path = env_dir / name
        
        # 检查是否已存在
        if env_path.exists() and not force:
            raise LazzyToolError(
                f"环境 '{name}' 已存在，请使用 force 选项覆盖",
                ErrorCodes.NAME_CONFLICT
            )
        
        logger.info(f"开始导入环境：{name}")
        
        try:
            # 创建环境目录
            env_path.mkdir(parents=True, exist_ok=True)
            
            # 解压文件
            logger.info(f"解压到：{env_path}")
            
            if archive.name.endswith('.gz'):
                mode = 'r:gz'
            elif archive.name.endswith('.xz'):
                mode = 'r:xz'
            else:
                mode = 'r'
            
            with console.status("[blue]正在导入...") as status:
                with tarfile.open(archive, mode) as tar:
                    members = tar.getmembers()
                    total = len(members)
                    
                    for i, member in enumerate(members):
                        tar.extract(member, env_path)
                        status.update(
                            f"[blue]正在导入 {name}... ({i+1}/{total})"
                        )
            
            # 恢复环境配置
            if metadata:
                env = Environment.from_dict(metadata)
                env.name = name
                env.path = str(env_path)
            else:
                env = Environment(
                    name=name,
                    distro="unknown",
                    path=str(env_path)
                )
            
            # 保存配置
            env_mgr._save_env_config(env)
            
            logger.info(f"环境导入成功：{name}")
            console.print(f"[green]✓ 环境 '{name}' 导入成功![/green]")
            
            return env
            
        except Exception as e:
            # 清理失败导入
            import shutil
            if env_path.exists():
                shutil.rmtree(env_path)
            
            if isinstance(e, LazzyToolError):
                raise
            raise LazzyToolError(f"导入失败：{str(e)}", ErrorCodes.IMPORT_FAILED)
    
    def _export_metadata(self, env: Environment, output_path: Path):
        """导出环境元数据"""
        import json
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(env.to_dict(), f, indent=2, ensure_ascii=False)
