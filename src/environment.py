"""
环境管理器模块
"""

import os
import json
import subprocess
import signal
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime
from rich.console import Console

from src.config import get_config
from src.logger import get_logger, ErrorCodes, LazzyToolError
from src.models import Environment, EnvironmentStatus, Distro
from src.downloader import DownloadManager
from src.image import ImageManager

console = Console()
logger = get_logger("environment")


class EnvironmentManager:
    """环境管理器"""
    
    def __init__(self):
        self.config = get_config()
        self._running_processes: Dict[str, int] = {}
    
    def create(
        self,
        name: str,
        distro_name: str,
        force: bool = False
    ) -> Environment:
        """
        创建新的 proot 环境
        
        Args:
            name: 环境名称
            distro_name: 发行版名称
            force: 是否强制覆盖已存在的环境
            
        Returns:
            创建的 Environment 实例
        """
        env_dir = self.config.get_environments_dir()
        env_path = env_dir / name
        
        # 检查环境是否已存在
        if env_path.exists() and not force:
            raise LazzyToolError(
                f"环境 '{name}' 已存在，请使用 force 选项覆盖",
                ErrorCodes.ENV_EXISTS
            )
        
        logger.info(f"开始创建环境：{name} ({distro_name})")
        
        try:
            # 获取发行版信息
            image_mgr = ImageManager()
            distro = image_mgr.get_distro(distro_name)
            
            if not distro:
                downloader = DownloadManager()
                distros = downloader.get_supported_distros()
                if distro_name not in distros:
                    raise LazzyToolError(
                        f"不支持的发行版：{distro_name}. 支持的发行版：{list(distros.keys())}",
                        ErrorCodes.DISTRO_UNSUPPORTED
                    )
                image_url = downloader.get_image_url(distro_name)
                distro = Distro(
                    name=distro_name,
                    version=distro_name.split('-')[1] if '-' in distro_name else "latest",
                    architecture="aarch64",
                    image_url=image_url
                )
            
            # 创建下载管理器
            downloader = DownloadManager()
            
            # 下载镜像
            temp_dir = self.config.get_temp_dir()
            archive_path = temp_dir / f"{name}-root.tar.xz"
            
            console.print(f"[blue]下载 {distro_name} 镜像...[/blue]")
            download_task = downloader.download(
                url=distro.image_url,
                destination=str(archive_path),
                checksum=distro.checksum,
                checksum_type=distro.checksum_type
            )
            
            # 解压镜像
            console.print(f"[blue]解压镜像到 {env_path}...[/blue]")
            image_mgr.extract(str(archive_path), str(env_path))
            
            # 清理临时文件
            if archive_path.exists():
                archive_path.unlink()
            
            # 创建环境配置
            env = Environment(
                name=name,
                distro=distro.name,
                path=str(env_path),
                status=EnvironmentStatus.STOPPED.value,
                packages=distro.packages_default,
                settings={
                    "username": "user",
                    "home": "/home/user"
                }
            )
            
            # 保存环境配置
            self._save_env_config(env)
            
            logger.info(f"环境创建完成：{name}")
            console.print(f"[green]✓ 环境 '{name}' 创建成功![/green]")
            
            return env
            
        except Exception as e:
            if isinstance(e, LazzyToolError):
                raise
            # 清理失败的环境
            if env_path.exists():
                import shutil
                shutil.rmtree(env_path)
            raise LazzyToolError(f"创建环境失败：{str(e)}", ErrorCodes.ENV_CREATE_FAILED)
    
    def start(self, name: str) -> int:
        """
        启动 proot 环境
        
        Args:
            name: 环境名称
            
        Returns:
            proot 进程 PID
        """
        env = self.get(name)
        
        if env.status == EnvironmentStatus.RUNNING.value:
            raise LazzyToolError(
                f"环境 '{name}' 已在运行中",
                ErrorCodes.ENV_RUNNING
            )
        
        logger.info(f"启动环境：{name}")
        
        try:
            # 构建 proot 命令
            cmd = self._build_proot_command(env)
            
            # 启动 proot 进程
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            # 记录 PID
            self._running_processes[name] = process.pid
            env.update_status(EnvironmentStatus.RUNNING)
            self._save_env_config(env)
            
            logger.info(f"环境启动成功，PID: {process.pid}")
            console.print(f"[green]✓ 环境 '{name}' 已启动 (PID: {process.pid})[/green]")
            
            return process.pid
            
        except Exception as e:
            if isinstance(e, LazzyToolError):
                raise
            raise LazzyToolError(f"启动环境失败：{str(e)}", ErrorCodes.ENV_START_FAILED)
    
    def stop(self, name: str) -> bool:
        """
        停止 proot 环境
        
        Args:
            name: 环境名称
            
        Returns:
            是否成功停止
        """
        env = self.get(name)
        
        if env.status != EnvironmentStatus.RUNNING.value:
            logger.warning(f"环境 '{name}' 未在运行中")
            return False
        
        logger.info(f"停止环境：{name}")
        
        try:
            pid = self._running_processes.get(name)
            
            if pid:
                os.kill(pid, signal.SIGTERM)
                del self._running_processes[name]
            else:
                # 尝试通过其他方式找到并终止进程
                self._kill_proot_processes(name)
            
            env.update_status(EnvironmentStatus.STOPPED)
            self._save_env_config(env)
            
            logger.info(f"环境已停止：{name}")
            console.print(f"[green]✓ 环境 '{name}' 已停止[/green]")
            
            return True
            
        except Exception as e:
            if isinstance(e, LazzyToolError):
                raise
            raise LazzyToolError(f"停止环境失败：{str(e)}", ErrorCodes.ENV_STOP_FAILED)
    
    def delete(self, name: str, force: bool = False) -> bool:
        """
        删除 proot 环境
        
        Args:
            name: 环境名称
            force: 是否强制删除（不确认）
            
        Returns:
            是否成功删除
        """
        env = self.get(name)
        
        # 如果环境在运行，先停止
        if env.status == EnvironmentStatus.RUNNING.value:
            if not force:
                raise LazzyToolError(
                    f"环境 '{name}' 正在运行，请先停止",
                    ErrorCodes.ENV_RUNNING
                )
            self.stop(name)
        
        logger.info(f"删除环境：{name}")
        
        import shutil
        
        try:
            env_path = Path(env.path)
            
            # 删除环境目录
            if env_path.exists():
                shutil.rmtree(env_path)
            
            # 删除配置文件
            config_path = self._get_env_config_path(name)
            if config_path.exists():
                config_path.unlink()
            
            logger.info(f"环境已删除：{name}")
            console.print(f"[green]✓ 环境 '{name}' 已删除[/green]")
            
            return True
            
        except Exception as e:
            if isinstance(e, LazzyToolError):
                raise
            raise LazzyToolError(f"删除环境失败：{str(e)}", ErrorCodes.ENV_DELETE_FAILED)
    
    def list(self) -> List[Environment]:
        """
        列出所有环境
        
        Returns:
            Environment 列表
        """
        env_dir = self.config.get_environments_dir()
        environments = []
        
        if not env_dir.exists():
            return environments
        
        # 扫描所有环境配置
        for env_config in env_dir.glob("*/config.json"):
            try:
                env = self._load_env_config(env_config.parent.name)
                env.calculate_size()
                
                # 检查运行状态
                if env.status == EnvironmentStatus.RUNNING.value:
                    if not self._is_process_running(env.name):
                        env.update_status(EnvironmentStatus.STOPPED)
                        self._save_env_config(env)
                
                environments.append(env)
            except Exception as e:
                logger.warning(f"加载环境配置失败：{env_config}: {e}")
        
        return environments
    
    def get(self, name: str) -> Environment:
        """
        获取环境信息
        
        Args:
            name: 环境名称
            
        Returns:
            Environment 实例
        """
        env_config_path = self._get_env_config_path(name)
        
        if not env_config_path.exists():
            raise LazzyToolError(
                f"环境 '{name}' 不存在",
                ErrorCodes.ENV_NOT_FOUND
            )
        
        return self._load_env_config(name)
    
    def _build_proot_command(self, env: Environment) -> List[str]:
        """构建 proot 命令"""
        rootfs = env.path
        
        cmd = [
            "proot",
            "-r", rootfs,
            "-w", "/root",
            "-b", "/sdcard:/sdcard",
            "-b", "/storage:/storage",
            "--link2symlink",
            "-0",  # 以 root 身份运行
            "/bin/bash",
            "--login"
        ]
        
        return cmd
    
    def _is_process_running(self, name: str) -> bool:
        """检查进程是否运行"""
        pid = self._running_processes.get(name)
        
        if not pid:
            return False
        
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
    
    def _kill_proot_processes(self, name: str):
        """终止 proot 进程"""
        try:
            # 使用 pgrep 查找 proot 进程
            result = subprocess.run(
                ["pgrep", "-f", f"proot.*{name}"],
                capture_output=True,
                text=True
            )
            
            if result.stdout:
                pids = result.stdout.strip().split('\n')
                for pid in pids:
                    if pid:
                        os.kill(int(pid), signal.SIGTERM)
        except Exception:
            pass
    
    def _get_env_config_path(self, name: str) -> Path:
        """获取环境配置文件路径"""
        env_dir = self.config.get_environments_dir()
        return env_dir / name / "config.json"
    
    def _load_env_config(self, name: str) -> Environment:
        """加载环境配置"""
        config_path = self._get_env_config_path(name)
        
        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return Environment.from_dict(data)
    
    def _save_env_config(self, env: Environment):
        """保存环境配置"""
        env_path = Path(env.path)
        env_path.mkdir(parents=True, exist_ok=True)
        
        config_path = env_path / "config.json"
        
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(env.to_dict(), f, indent=2, ensure_ascii=False)
