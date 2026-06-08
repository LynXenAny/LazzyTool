"""
包管理集成模块
"""

from typing import List, Optional, Dict
from enum import Enum
from rich.console import Console

from src.logger import get_logger

console = Console()
logger = get_logger("package_manager")


class PackageManagerType(str, Enum):
    """包管理器类型"""
    APT = "apt"
    PACMAN = "pacman"
    APK = "apk"
    UNKNOWN = "unknown"


class PackageManager:
    """包管理器适配器"""
    
    def __init__(self, distro: str, proot_env_path: str):
        """
        初始化包管理器
        
        Args:
            distro: 发行版名称
            proot_env_path: proot 环境路径
        """
        self.distro = distro
        self.proot_env_path = proot_env_path
        self.type = self._detect_package_manager()
    
    def _detect_package_manager(self) -> PackageManagerType:
        """检测包管理器类型"""
        distro_name = self.distro.lower()
        
        if 'ubuntu' in distro_name or 'debian' in distro_name:
            return PackageManagerType.APT
        elif 'arch' in distro_name:
            return PackageManagerType.PACMAN
        elif 'alpine' in distro_name:
            return PackageManagerType.APK
        else:
            return PackageManagerType.UNKNOWN
    
    def _run_command(self, command: List[str]) -> bool:
        """
        在 proot 环境中运行命令
        
        Args:
            command: 命令列表
            
        Returns:
            执行是否成功
        """
        import subprocess
        
        cmd = [
            "proot",
            "-r", self.proot_env_path,
            "-w", "/root",
            "-0",
            "--bind", "/dev:/dev",
            "--bind", "/proc:/proc",
            "--bind", "/sys:/sys"
        ] + command
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode != 0:
                logger.error(f"命令执行失败：{result.stderr}")
                return False
            
            return True
            
        except subprocess.TimeoutExpired:
            logger.error("命令执行超时")
            return False
        except Exception as e:
            logger.error(f"命令执行错误：{e}")
            return False
    
    def install(self, packages: List[str], update_first: bool = True) -> bool:
        """
        安装包
        
        Args:
            packages: 包列表
            update_first: 是否先更新包列表
            
        Returns:
            安装是否成功
        """
        logger.info(f"安装包：{packages}")
        
        if self.type == PackageManagerType.UNKNOWN:
            logger.error("未知的包管理器类型")
            return False
        
        try:
            if update_first:
                console.print("[blue]更新包列表...[/blue]")
                if self.type == PackageManagerType.APT:
                    if not self._run_command(["apt-get", "update"]):
                        return False
                elif self.type == PackageManagerType.PACMAN:
                    if not self._run_command(["pacman", "-Sy"]):
                        return False
                elif self.type == PackageManagerType.APK:
                    if not self._run_command(["apk", "update"]):
                        return False
            
            console.print(f"[blue]安装 {', '.join(packages)}...[/blue]")
            
            if self.type == PackageManagerType.APT:
                cmd = ["apt-get", "install", "-y"] + packages
            elif self.type == PackageManagerType.PACMAN:
                cmd = ["pacman", "-S", "--noconfirm"] + packages
            elif self.type == PackageManagerType.APK:
                cmd = ["apk", "add"] + packages
            
            return self._run_command(cmd)
            
        except Exception as e:
            logger.error(f"安装失败：{e}")
            return False
    
    def remove(self, packages: List[str]) -> bool:
        """
        删除包
        
        Args:
            packages: 包列表
            
        Returns:
            删除是否成功
        """
        logger.info(f"删除包：{packages}")
        
        if self.type == PackageManagerType.UNKNOWN:
            return False
        
        if self.type == PackageManagerType.APT:
            cmd = ["apt-get", "remove", "-y"] + packages
        elif self.type == PackageManagerType.PACMAN:
            cmd = ["pacman", "-R", "--noconfirm"] + packages
        elif self.type == PackageManagerType.APK:
            cmd = ["apk", "del"] + packages
        else:
            return False
        
        return self._run_command(cmd)
    
    def list_installed(self) -> List[str]:
        """
        列出已安装的包
        
        Returns:
            已安装包列表
        """
        import subprocess
        
        if self.type == PackageManagerType.UNKNOWN:
            return []
        
        if self.type == PackageManagerType.APT:
            cmd = ["dpkg", "--get-selections"]
        elif self.type == PackageManagerType.PACMAN:
            cmd = ["pacman", "-Q"]
        elif self.type == PackageManagerType.APK:
            cmd = ["apk", "info", "--installed"]
        else:
            return []
        
        try:
            proc_cmd = [
                "proot",
                "-r", self.proot_env_path,
                "-w", "/root",
                "-0"
            ] + cmd
            
            result = subprocess.run(
                proc_cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                packages = []
                for line in result.stdout.strip().split('\n'):
                    if line:
                        pkg_name = line.split()[0]
                        packages.append(pkg_name)
                return packages
        except Exception as e:
            logger.error(f"列出包失败：{e}")
        
        return []
    
    def search(self, keyword: str) -> List[Dict[str, str]]:
        """
        搜索包
        
        Args:
            keyword: 搜索关键词
            
        Returns:
            包信息列表
        """
        # TODO: 实现包搜索功能
        logger.info(f"搜索包：{keyword}")
        return []
    
    def update(self) -> bool:
        """
        更新系统
        
        Returns:
            更新是否成功
        """
        logger.info("更新系统")
        
        if self.type == PackageManagerType.UNKNOWN:
            return False
        
        if self.type == PackageManagerType.APT:
            cmd = ["apt-get", "upgrade", "-y"]
        elif self.type == PackageManagerType.PACMAN:
            cmd = ["pacman", "-Syu", "--noconfirm"]
        elif self.type == PackageManagerType.APK:
            cmd = ["apk", "upgrade"]
        else:
            return False
        
        return self._run_command(cmd)


def get_package_manager(distro: str, proot_env_path: str) -> PackageManager:
    """
    获取包管理器实例
    
    Args:
        distro: 发行版名称
        proot_env_path: proot 环境路径
        
    Returns:
        PackageManager 实例
    """
    return PackageManager(distro, proot_env_path)
