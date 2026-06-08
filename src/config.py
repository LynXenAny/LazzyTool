"""
配置管理模块
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional


class Config:
    """全局配置管理器"""
    
    DEFAULT_CONFIG = {
        "default_distro": "ubuntu-22.04",
        "download_dir": str(Path.home() / "Downloads"),
        "environments_dir": str(Path.home() / ".lazzytool" / "environments"),
        "logs_dir": str(Path.home() / ".lazzytool" / "logs"),
        "temp_dir": str(Path.home() / ".lazzytool" / "tmp"),
        "mirrors": {
            "ubuntu": "https://mirrors.tuna.tsinghua.edu.cn/ubuntu-ports",
            "debian": "https://mirrors.tuna.tsinghua.edu.cn/debian",
            "arch": "https://mirrors.tuna.tsinghua.edu.cn/archlinux",
            "alpine": "https://mirrors.tuna.tsinghua.edu.cn/alpine"
        },
        "network": {
            "max_retries": 3,
            "timeout": 30,
            "parallel_downloads": 4
        },
        "security": {
            "blocked_paths": ["/system", "/vendor", "/acct", "/dev"],
            "allowed_termux_paths": ["/sdcard", "/storage"]
        }
    }
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置管理器
        
        Args:
            config_path: 配置文件路径，默认 ~/.lazzytool/config.json
        """
        if config_path is None:
            self.config_path = Path.home() / ".lazzytool" / "config.json"
        else:
            self.config_path = Path(config_path)
        
        self._config: Dict[str, Any] = {}
        self._ensure_base_dirs()
        self._load_or_create()
    
    def _ensure_base_dirs(self):
        """确保基础目录存在"""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 创建 environments 目录
        env_dir = Path(self.DEFAULT_CONFIG["environments_dir"])
        env_dir.mkdir(parents=True, exist_ok=True)
        
        # 创建 logs 目录
        logs_dir = Path(self.DEFAULT_CONFIG["logs_dir"])
        logs_dir.mkdir(parents=True, exist_ok=True)
        
        # 创建 temp 目录
        temp_dir = Path(self.DEFAULT_CONFIG["temp_dir"])
        temp_dir.mkdir(parents=True, exist_ok=True)
    
    def _load_or_create(self):
        """加载配置文件或创建默认配置"""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    self._config = json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"警告：配置文件加载失败 {e}，使用默认配置")
                self._config = self.DEFAULT_CONFIG.copy()
                self.save()
        else:
            self._config = self.DEFAULT_CONFIG.copy()
            self.save()
    
    def save(self):
        """保存配置到文件"""
        self._ensure_base_dirs()
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(self._config, f, indent=4, ensure_ascii=False)
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值
        
        Args:
            key: 配置键（支持点分隔，如 "network.timeout"）
            default: 默认值
            
        Returns:
            配置值
        """
        keys = key.split('.')
        value = self._config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any) -> None:
        """
        设置配置值
        
        Args:
            key: 配置键（支持点分隔）
            value: 配置值
        """
        keys = key.split('.')
        config = self._config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
        self.save()
    
    def reset(self) -> None:
        """重置为默认配置"""
        self._config = self.DEFAULT_CONFIG.copy()
        self.save()
    
    def get_environments_dir(self) -> Path:
        """获取环境存储目录"""
        return Path(self.get("environments_dir"))
    
    def get_logs_dir(self) -> Path:
        """获取日志目录"""
        return Path(self.get("logs_dir"))
    
    def get_download_dir(self) -> Path:
        """获取下载目录"""
        return Path(self.get("download_dir"))
    
    def get_temp_dir(self) -> Path:
        """获取临时目录"""
        return Path(self.get("temp_dir"))
    
    def get_mirror_url(self, distro: str) -> str:
        """
        获取发行版的镜像源 URL
        
        Args:
            distro: 发行版名称
            
        Returns:
            镜像源 URL
        """
        mirrors = self.get("mirrors", {})
        return mirrors.get(distro.split('-')[0], "")
    
    @property
    def all(self) -> Dict[str, Any]:
        """获取所有配置"""
        return self._config.copy()


# 全局配置实例
_config: Optional[Config] = None


def get_config() -> Config:
    """获取全局配置实例"""
    global _config
    if _config is None:
        _config = Config()
    return _config


def init_config(config_path: Optional[str] = None) -> Config:
    """
    初始化全局配置
    
    Args:
        config_path: 配置文件路径
        
    Returns:
        Config 实例
    """
    global _config
    _config = Config(config_path)
    return _config
