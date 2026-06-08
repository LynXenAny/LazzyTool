"""
数据模型模块
"""

import hashlib
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from dataclasses import dataclass, field, asdict


class EnvironmentStatus(str, Enum):
    """环境状态枚举"""
    STOPPED = "stopped"
    RUNNING = "running"
    CREATING = "creating"
    ERROR = "error"


class DownloadStatus(str, Enum):
    """下载状态枚举"""
    PENDING = "pending"
    DOWNLOADING = "downloading"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    ERROR = "error"
    CANCELLED = "cancelled"


@dataclass
class Environment:
    """环境实例数据模型"""
    
    name: str
    distro: str
    path: str
    status: str = EnvironmentStatus.STOPPED.value
    size_mb: int = 0
    created_at: str = ""
    updated_at: str = ""
    packages: List[str] = field(default_factory=list)
    settings: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.updated_at:
            self.updated_at = self.created_at
        if not self.settings:
            self.settings = {
                "username": "user",
                "home": "/home/user"
            }
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Environment':
        """从字典创建"""
        return cls(**data)
    
    def update_status(self, status: EnvironmentStatus):
        """更新状态"""
        self.status = status.value
        self.updated_at = datetime.now().isoformat()
    
    def calculate_size(self) -> int:
        """计算环境大小（MB）"""
        path = Path(self.path)
        if path.exists():
            total = sum(f.stat().st_size for f in path.rglob('*') if f.is_file())
            self.size_mb = total // (1024 * 1024)
        return self.size_mb


@dataclass
class Distro:
    """发行版数据模型"""
    
    name: str
    version: str
    architecture: str = "aarch64"
    description: str = ""
    image_url: str = ""
    checksum: str = ""
    checksum_type: str = "sha256"
    packages_default: List[str] = field(default_factory=list)
    
    @property
    def full_name(self) -> str:
        """获取完整名称"""
        return f"{self.name}"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Distro':
        """从字典创建"""
        return cls(**data)


@dataclass
class Progress:
    """下载进度数据模型"""
    
    downloaded: int = 0
    total: int = 0
    speed: float = 0.0  # bytes/s
    eta: int = 0  # seconds
    status: str = DownloadStatus.PENDING.value
    percent: float = 0.0
    
    def update(self, downloaded: int, total: int, speed: float = 0.0):
        """更新进度"""
        self.downloaded = downloaded
        self.total = total
        self.speed = speed
        self.percent = (downloaded / total * 100) if total > 0 else 0
        self.eta = int((total - downloaded) / speed) if speed > 0 else 0
    
    @property
    def downloaded_mb(self) -> float:
        """已下载大小（MB）"""
        return self.downloaded / (1024 * 1024)
    
    @property
    def total_mb(self) -> float:
        """总大小（MB）"""
        return self.total / (1024 * 1024)
    
    @property
    def speed_mb(self) -> float:
        """下载速度（MB/s）"""
        return self.speed / (1024 * 1024)


@dataclass
class DownloadTask:
    """下载任务数据模型"""
    
    url: str
    destination: str
    checksum: str = ""
    checksum_type: str = "sha256"
    progress: Progress = field(default_factory=Progress)
    retries: int = 0
    max_retries: int = 3
    error_message: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        data = asdict(self)
        data['progress_status'] = self.progress.status
        data['progress_percent'] = self.progress.percent
        return data


def verify_checksum(file_path: str, expected_checksum: str, checksum_type: str = "sha256") -> bool:
    """
    验证文件校验和
    
    Args:
        file_path: 文件路径
        expected_checksum: 预期校验和
        checksum_type: 校验和类型（md5, sha1, sha256, sha512）
        
    Returns:
        验证是否通过
    """
    hash_func = getattr(hashlib, checksum_type, None)
    if not hash_func:
        raise ValueError(f"不支持的校验和类型：{checksum_type}")
    
    hasher = hash_func()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            hasher.update(chunk)
    
    actual_checksum = hasher.hexdigest()
    return actual_checksum.lower() == expected_checksum.lower()


def check_disk_space(required_mb: int, path: str = "/") -> bool:
    """
    检查磁盘空间是否充足
    
    Args:
        required_mb: 需要的空间（MB）
        path: 要检查的路径
        
    Returns:
        空间是否充足
    """
    try:
        usage = shutil.disk_usage(path)
        available_mb = usage.free // (1024 * 1024)
        # 需要 2 倍空间（下载 + 解压）
        return available_mb >= required_mb * 2
    except Exception:
        return True  # 无法检查时假设空间充足


def get_available_disk_space(path: str = "/") -> int:
    """获取可用磁盘空间（MB）"""
    try:
        usage = shutil.disk_usage(path)
        return usage.free // (1024 * 1024)
    except Exception:
        return 0
