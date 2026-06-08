"""
镜像管理器模块
"""

import tarfile
import lzma
from pathlib import Path
from typing import List, Optional
from rich.console import Console

from src.config import get_config
from src.logger import get_logger, ErrorCodes, LazzyToolError
from src.models import Distro, verify_checksum, check_disk_space

console = Console()
logger = get_logger("image")


class ImageManager:
    """镜像管理器"""
    
    def __init__(self):
        self.config = get_config()
        self._distros: List[Distro] = []
        self._load_builtin_distros()
    
    def _load_builtin_distros(self):
        """加载内置发行版列表"""
        mirrors = self.config.get("mirrors", {})
        
        self._distros = [
            Distro(
                name="ubuntu-22.04",
                version="22.04",
                architecture="aarch64",
                description="Ubuntu 22.04 LTS (Jammy Jellyfish)",
                image_url=f"{mirrors.get('ubuntu', '')}/dists/jammy/main/installer-ubuntu/arm64/current/images/netboot/minirootfs.tar.gz",
                checksum="",  # TODO: 添加官方校验和
                packages_default=["python3", "git", "vim", "curl"]
            ),
            Distro(
                name="debian-12",
                version="12",
                architecture="aarch64",
                description="Debian 12 (Bookworm)",
                image_url=f"{mirrors.get('debian', '')}/dists/bookworm/main/installer-arm64/current/images/netboot/minirootfs.tar.gz",
                checksum="",
                packages_default=["python3", "git", "vim", "curl"]
            ),
            Distro(
                name="archlinux",
                version="latest",
                architecture="aarch64",
                description="Arch Linux (rolling release)",
                image_url=f"{mirrors.get('arch', '')}/iso/latest/archlinuxarm-aarch64.tar.gz",
                checksum="",
                packages_default=["base", "base-devel"]
            ),
            Distro(
                name="alpine-3.19",
                version="3.19",
                architecture="aarch64",
                description="Alpine Linux 3.19",
                image_url=f"{mirrors.get('alpine', '')}/latest-releases/aarch64/netboot/rootfs.tar.gz",
                checksum="",
                packages_default=["python3", "git", "vim", "curl"]
            )
        ]
    
    def get_supported_distros(self) -> List[Distro]:
        """获取支持的发行版列表"""
        return self._distros.copy()
    
    def get_distro(self, name: str) -> Optional[Distro]:
        """
        获取指定发行版信息
        
        Args:
            name: 发行版名称
            
        Returns:
            Distro 实例或 None
        """
        for distro in self._distros:
            if distro.name == name or distro.full_name == name:
                return distro
        return None
    
    def add_custom_image(
        self,
        name: str,
        url: str,
        version: str = "custom",
        architecture: str = "aarch64",
        description: str = "",
        checksum: str = "",
        checksum_type: str = "sha256"
    ) -> Distro:
        """
        添加自定义发行版镜像
        
        Args:
            name: 发行版名称
            url: 镜像 URL
            version: 版本号
            architecture: 架构
            description: 描述
            checksum: 校验和
            checksum_type: 校验和类型
            
        Returns:
            添加的 Distro 实例
        """
        distro = Distro(
            name=name,
            version=version,
            architecture=architecture,
            description=description,
            image_url=url,
            checksum=checksum,
            checksum_type=checksum_type
        )
        
        self._distros.append(distro)
        logger.info(f"添加自定义发行版：{name}")
        
        return distro
    
    def verify_image(self, path: str, checksum: str, checksum_type: str = "sha256") -> bool:
        """
        验证镜像文件
        
        Args:
            path: 镜像文件路径
            checksum: 预期校验和
            checksum_type: 校验和类型
            
        Returns:
            验证是否通过
        """
        if not Path(path).exists():
            raise LazzyToolError(
                f"镜像文件不存在：{path}",
                ErrorCodes.IMAGE_NOT_FOUND
            )
        
        try:
            is_valid = verify_checksum(path, checksum, checksum_type)
            if not is_valid:
                raise LazzyToolError(
                    "镜像文件校验和验证失败",
                    ErrorCodes.IMAGE_CORRUPTED
                )
            return True
        except Exception as e:
            if isinstance(e, LazzyToolError):
                raise
            raise LazzyToolError(f"镜像验证失败：{str(e)}", ErrorCodes.IMAGE_CORRUPTED)
    
    def extract(self, archive: str, dest: str, progress_callback=None) -> bool:
        """
        解压镜像文件
        
        Args:
            archive: 压缩包路径
            dest: 解压目标路径
            progress_callback: 进度回调函数
            
        Returns:
            解压是否成功
        """
        archive_path = Path(archive)
        dest_path = Path(dest)
        
        if not archive_path.exists():
            raise LazzyToolError(
                f"压缩文件不存在：{archive}",
                ErrorCodes.FILE_NOT_FOUND
            )
        
        # 检查磁盘空间
        required_mb = archive_path.stat().st_size // (1024 * 1024) * 3
        if not check_disk_space(required_mb, str(dest_path.parent)):
            raise LazzyToolError(
                "磁盘空间不足，无法解压镜像",
                ErrorCodes.DISK_FULL
            )
        
        try:
            logger.info(f"开始解压镜像：{archive} -> {dest}")
            
            # 创建目标目录
            dest_path.mkdir(parents=True, exist_ok=True)
            
            # 根据压缩类型选择解压方式
            if archive.endswith('.xz'):
                self._extract_xz(archive, dest)
            elif archive.endswith('.gz'):
                self._extract_gz(archive, dest)
            elif archive.endswith('.tar'):
                self._extract_tar(archive, dest)
            else:
                raise LazzyToolError(
                    f"不支持的压缩格式：{archive_path.suffix}",
                    ErrorCodes.UNKNOWN_ERROR
                )
            
            logger.info(f"镜像解压完成：{dest}")
            return True
            
        except Exception as e:
            if isinstance(e, LazzyToolError):
                raise
            raise LazzyToolError(f"镜像解压失败：{str(e)}", ErrorCodes.UNKNOWN_ERROR)
    
    def _extract_tar(self, archive: str, dest: str):
        """解压 tar 文件"""
        with tarfile.open(archive, 'r') as tar:
            tar.extractall(dest)
    
    def _extract_gz(self, archive: str, dest: str):
        """解压 tar.gz 文件"""
        with tarfile.open(archive, 'r:gz') as tar:
            tar.extractall(dest)
    
    def _extract_xz(self, archive: str, dest: str):
        """解压 tar.xz 文件"""
        with tarfile.open(archive, 'r:xz') as tar:
            tar.extractall(dest)
