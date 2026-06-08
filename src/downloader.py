"""
下载管理器模块
"""

import os
import time
import requests
from pathlib import Path
from typing import Optional, Callable
from tqdm import tqdm
from rich.console import Console

from src.config import get_config
from src.logger import get_logger, ErrorCodes, LazzyToolError
from src.models import DownloadTask, DownloadStatus, Progress, verify_checksum

console = Console()
logger = get_logger("downloader")


class DownloadManager:
    """下载任务管理器"""
    
    def __init__(self):
        self.config = get_config()
        self._current_task: Optional[DownloadTask] = None
    
    def download(
        self,
        url: str,
        destination: str,
        checksum: str = "",
        checksum_type: str = "sha256",
        progress_callback: Optional[Callable[[Progress], None]] = None
    ) -> DownloadTask:
        """
        下载文件
        
        Args:
            url: 下载 URL
            destination: 目标路径
            checksum: 校验和
            checksum_type: 校验和类型
            progress_callback: 进度回调函数
            
        Returns:
            DownloadTask 实例
        """
        task = DownloadTask(
            url=url,
            destination=destination,
            checksum=checksum,
            checksum_type=checksum_type
        )
        
        self._current_task = task
        dest_path = Path(destination)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            # 检查是否支持断点续传
            resume_header = {}
            start_pos = 0
            
            if dest_path.exists():
                start_pos = dest_path.stat().st_size
                resume_header = {'Range': f'bytes={start_pos}-'}
                logger.info(f"发现已存在的文件，尝试断点续传：{start_pos} bytes")
            
            # 获取文件大小
            response = requests.head(url, timeout=self.config.get("network.timeout"))
            total_size = int(response.headers.get('content-length', 0))
            
            # 发起下载请求
            max_retries = self.config.get("network.max_retries", 3)
            timeout = self.config.get("network.timeout", 30)
            
            for attempt in range(max_retries):
                try:
                    logger.info(f"开始下载 (尝试 {attempt + 1}/{max_retries}): {url}")
                    
                    response = requests.get(
                        url,
                        headers=resume_header,
                        stream=True,
                        timeout=timeout,
                        allow_redirects=True
                    )
                    response.raise_for_status()
                    
                    # 使用 tqdm 显示进度
                    progress = Progress()
                    progress.status = DownloadStatus.DOWNLOADING.value
                    progress.total = total_size
                    progress.downloaded = start_pos
                    
                    with open(destination, 'ab') as f:
                        start_time = time.time()
                        
                        with tqdm(
                            total=total_size,
                            initial=start_pos,
                            unit='B',
                            unit_scale=True,
                            unit_divisor=1024,
                            desc=dest_path.name
                        ) as pbar:
                            for chunk in response.iter_content(chunk_size=8192):
                                if chunk:
                                    f.write(chunk)
                                    downloaded = start_pos + f.tell()
                                    elapsed = time.time() - start_time
                                    speed = (downloaded - start_pos) / elapsed if elapsed > 0 else 0
                                    
                                    progress.update(downloaded, total_size, speed)
                                    pbar.update(len(chunk))
                                    
                                    if progress_callback:
                                        progress_callback(progress)
                    
                    progress.status = DownloadStatus.COMPLETED.value
                    logger.info(f"下载完成：{destination}")
                    
                    # 验证校验和
                    if checksum:
                        logger.info("正在验证文件校验和...")
                        progress.status = DownloadStatus.VERIFYING.value
                        if progress_callback:
                            progress_callback(progress)
                        
                        if not verify_checksum(destination, checksum, checksum_type):
                            raise LazzyToolError(
                                "校验和不匹配，文件可能已损坏",
                                ErrorCodes.CHECKSUM_MISMATCH
                            )
                        logger.info("校验和验证通过")
                    
                    task.progress = progress
                    return task
                    
                except requests.exceptions.RequestException as e:
                    task.retries += 1
                    logger.warning(f"下载失败 (尝试 {task.retries}/{max_retries}): {e}")
                    
                    if task.retries >= max_retries:
                        raise LazzyToolError(
                            f"下载失败，已重试 {max_retries} 次：{str(e)}",
                            ErrorCodes.DOWNLOAD_FAILED
                        )
                    
                    # 等待后重试
                    time.sleep(2 ** task.retries)
            
        except Exception as e:
            task.progress.status = DownloadStatus.ERROR.value
            task.error_message = str(e)
            logger.error(f"下载错误：{e}")
            
            if isinstance(e, LazzyToolError):
                raise
            raise LazzyToolError(f"下载失败：{str(e)}", ErrorCodes.DOWNLOAD_FAILED)
        
        finally:
            self._current_task = None
        
        return task
    
    def cancel(self) -> bool:
        """取消当前下载任务"""
        # TODO: 实现真正的取消逻辑（需要 requests 支持）
        logger.warning("取消下载任务（功能实现中）")
        return False
    
    def get_supported_distros(self) -> dict:
        """
        获取支持的发行版列表
        
        Returns:
            发行版信息字典
        """
        return {
            "ubuntu-22.04": {
                "name": "Ubuntu",
                "version": "22.04 LTS",
                "architecture": "aarch64",
                "description": "Ubuntu 22.04 LTS (Jammy Jellyfish)"
            },
            "ubuntu-20.04": {
                "name": "Ubuntu",
                "version": "20.04 LTS",
                "architecture": "aarch64",
                "description": "Ubuntu 20.04 LTS (Focal Fossa)"
            },
            "debian-12": {
                "name": "Debian",
                "version": "12",
                "architecture": "aarch64",
                "description": "Debian 12 (Bookworm)"
            },
            "archlinux-latest": {
                "name": "Arch Linux",
                "version": "latest",
                "architecture": "aarch64",
                "description": "Arch Linux (rolling release)"
            },
            "alpine-3.19": {
                "name": "Alpine Linux",
                "version": "3.19",
                "architecture": "aarch64",
                "description": "Alpine Linux 3.19"
            }
        }
    
    def get_image_url(self, distro_name: str) -> str:
        """
        获取发行版镜像下载 URL
        
        Args:
            distro_name: 发行版名称
            
        Returns:
            下载 URL
        """
        urls = {
            "ubuntu-22.04": "https://github.com/termux/proot-distro/releases/download/adb/ubuntu-22.04-root.tar.xz",
            "ubuntu-20.04": "https://github.com/termux/proot-distro/releases/download/adb/ubuntu-20.04-root.tar.xz",
            "debian-12": "https://github.com/termux/proot-distro/releases/download/adb/debian-12-root.tar.xz",
            "archlinux-latest": "https://github.com/termux/proot-distro/releases/download/adb/archlinux-root.tar.xz",
            "alpine-3.19": "https://github.com/termux/proot-distro/releases/download/adb/alpine-3.19-root.tar.xz"
        }
        
        url = urls.get(distro_name)
        if not url:
            raise LazzyToolError(
                f"不支持的发行版：{distro_name}",
                ErrorCodes.DISTRO_UNSUPPORTED
            )
        
        return url
