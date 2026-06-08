"""
日志管理模块
"""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional
from rich.logging import RichHandler
from rich.console import Console


console = Console()


class Logger:
    """日志记录器"""
    
    def __init__(self, name: str = "lazzytool", log_file: Optional[str] = None):
        """
        初始化日志记录器
        
        Args:
            name: 日志记录器名称
            log_file: 日志文件路径
        """
        self.name = name
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        # 清除已有的 handlers
        self.logger.handlers.clear()
        
        # 添加 RichHandler 用于控制台输出
        rich_handler = RichHandler(
            console=console,
            rich_tracebacks=True,
            show_time=False,
            show_path=False
        )
        rich_handler.setLevel(logging.INFO)
        self.logger.addHandler(rich_handler)
        
        # 添加文件 handler
        if log_file:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = logging.FileHandler(log_path, encoding='utf-8')
            file_handler.setLevel(logging.DEBUG)
            
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)
    
    def debug(self, message: str, *args, **kwargs):
        """记录 DEBUG 级别日志"""
        self.logger.debug(message, *args, **kwargs)
    
    def info(self, message: str, *args, **kwargs):
        """记录 INFO 级别日志"""
        self.logger.info(message, *args, **kwargs)
    
    def warning(self, message: str, *args, **kwargs):
        """记录 WARNING 级别日志"""
        self.logger.warning(message, *args, **kwargs)
    
    def error(self, message: str, *args, **kwargs):
        """记录 ERROR 级别日志"""
        self.logger.error(message, *args, **kwargs)
    
    def critical(self, message: str, *args, **kwargs):
        """记录 CRITICAL 级别日志"""
        self.logger.critical(message, *args, **kwargs)
    
    def exception(self, message: str, *args, **kwargs):
        """记录异常信息"""
        self.logger.exception(message, *args, **kwargs)


class ErrorCodes:
    """错误代码定义"""
    
    # 通用错误 (E000-E099)
    SUCCESS = 0
    UNKNOWN_ERROR = 1
    
    # 环境错误 (E100-E199)
    ENV_EXISTS = 101
    ENV_NOT_FOUND = 102
    ENV_RUNNING = 103
    ENV_CREATE_FAILED = 104
    ENV_DELETE_FAILED = 105
    ENV_START_FAILED = 106
    ENV_STOP_FAILED = 107
    
    # 下载错误 (E200-E299)
    DOWNLOAD_FAILED = 201
    DOWNLOAD_TIMEOUT = 202
    CHECKSUM_MISMATCH = 203
    NETWORK_ERROR = 204
    MIRROR_UNAVAILABLE = 205
    
    # 存储错误 (E300-E399)
    DISK_FULL = 301
    PERMISSION_DENIED = 302
    PATH_INVALID = 303
    
    # 镜像错误 (E400-E499)
    IMAGE_NOT_FOUND = 401
    IMAGE_CORRUPTED = 402
    DISTRO_UNSUPPORTED = 403
    
    # 导入导出错误 (E500-E599)
    EXPORT_FAILED = 501
    IMPORT_FAILED = 502
    FILE_NOT_FOUND = 503
    NAME_CONFLICT = 504
    
    # 配置错误 (E600-E699)
    CONFIG_INVALID = 601
    CONFIG_MISSING = 602


ERROR_MESSAGES = {
    ErrorCodes.SUCCESS: "操作成功",
    ErrorCodes.UNKNOWN_ERROR: "未知错误",
    ErrorCodes.ENV_EXISTS: "环境已存在",
    ErrorCodes.ENV_NOT_FOUND: "环境不存在",
    ErrorCodes.ENV_RUNNING: "环境正在运行",
    ErrorCodes.ENV_CREATE_FAILED: "创建环境失败",
    ErrorCodes.ENV_DELETE_FAILED: "删除环境失败",
    ErrorCodes.ENV_START_FAILED: "启动环境失败",
    ErrorCodes.ENV_STOP_FAILED: "停止环境失败",
    ErrorCodes.DOWNLOAD_FAILED: "下载失败",
    ErrorCodes.DOWNLOAD_TIMEOUT: "下载超时",
    ErrorCodes.CHECKSUM_MISMATCH: "校验和不匹配",
    ErrorCodes.NETWORK_ERROR: "网络错误",
    ErrorCodes.MIRROR_UNAVAILABLE: "镜像源不可用",
    ErrorCodes.DISK_FULL: "磁盘空间不足",
    ErrorCodes.PERMISSION_DENIED: "权限不足",
    ErrorCodes.PATH_INVALID: "路径无效",
    ErrorCodes.IMAGE_NOT_FOUND: "镜像不存在",
    ErrorCodes.IMAGE_CORRUPTED: "镜像已损坏",
    ErrorCodes.DISTRO_UNSUPPORTED: "不支持的发行版",
    ErrorCodes.EXPORT_FAILED: "导出失败",
    ErrorCodes.IMPORT_FAILED: "导入失败",
    ErrorCodes.FILE_NOT_FOUND: "文件不存在",
    ErrorCodes.NAME_CONFLICT: "名称冲突",
    ErrorCodes.CONFIG_INVALID: "配置无效",
    ErrorCodes.CONFIG_MISSING: "配置缺失"
}


def get_error_message(code: int) -> str:
    """获取错误代码对应的消息"""
    return ERROR_MESSAGES.get(code, f"未知错误代码：{code}")


class LazzyToolError(Exception):
    """LazzyTool 自定义异常"""
    
    def __init__(self, message: str, code: int = ErrorCodes.UNKNOWN_ERROR):
        self.message = message
        self.code = code
        super().__init__(self.message)
    
    def __str__(self):
        error_msg = get_error_message(self.code)
        return f"[E{self.code:03d}] {error_msg}: {self.message}"


# 全局日志实例
_logger: Optional[Logger] = None


def get_logger(name: str = "lazzytool") -> Logger:
    """获取日志记录器实例"""
    global _logger
    if _logger is None:
        from src.config import get_config
        config = get_config()
        log_file = config.get_logs_dir() / f"{name}.log"
        _logger = Logger(name, str(log_file))
    return _logger
