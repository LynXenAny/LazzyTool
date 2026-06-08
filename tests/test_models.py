"""
配置模块测试
"""

import pytest
import tempfile
import shutil
from pathlib import Path

from src.config import Config
from src.models import Environment, EnvironmentStatus, Distro, Progress, DownloadTask, DownloadStatus


class TestConfig:
    """配置模块测试"""
    
    def setup_method(self):
        """设置测试环境"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_path = Path(self.temp_dir) / "config.json"
        self.config = Config(str(self.config_path))
    
    def teardown_method(self):
        """清理测试环境"""
        shutil.rmtree(self.temp_dir)
    
    def test_default_config_exists(self):
        """测试默认配置存在"""
        assert self.config.get("default_distro") == "ubuntu-22.04"
        assert "mirrors" in self.config.all
    
    def test_get_nested_value(self):
        """测试获取嵌套配置值"""
        timeout = self.config.get("network.timeout")
        assert timeout == 30
    
    def test_set_value(self):
        """测试设置配置值"""
        self.config.set("custom_key", "custom_value")
        assert self.config.get("custom_key") == "custom_value"
    
    def test_reset_config(self):
        """测试重置配置"""
        self.config.set("custom_key", "test")
        self.config.reset()
        assert self.config.get("custom_key") is None
    
    def test_get_environments_dir(self):
        """测试获取环境目录"""
        env_dir = self.config.get_environments_dir()
        assert isinstance(env_dir, Path)
        assert env_dir.exists()


class TestEnvironmentModel:
    """环境模型测试"""
    
    def test_create_environment(self):
        """测试创建环境"""
        env = Environment(
            name="test-env",
            distro="ubuntu-22.04",
            path="/tmp/test"
        )
        
        assert env.name == "test-env"
        assert env.status == EnvironmentStatus.STOPPED.value
        assert env.created_at is not None
    
    def test_update_status(self):
        """测试更新状态"""
        env = Environment(
            name="test-env",
            distro="ubuntu-22.04",
            path="/tmp/test"
        )
        
        env.update_status(EnvironmentStatus.RUNNING)
        assert env.status == "running"
    
    def test_to_dict(self):
        """测试转换为字典"""
        env = Environment(
            name="test-env",
            distro="ubuntu-22.04",
            path="/tmp/test"
        )
        
        data = env.to_dict()
        assert data["name"] == "test-env"
        assert data["distro"] == "ubuntu-22.04"
    
    def test_from_dict(self):
        """测试从字典创建"""
        data = {
            "name": "test-env",
            "distro": "ubuntu-22.04",
            "path": "/tmp/test",
            "status": "stopped",
            "size_mb": 1024,
            "created_at": "2026-06-07T10:00:00",
            "updated_at": "2026-06-07T10:00:00",
            "packages": [],
            "settings": {}
        }
        
        env = Environment.from_dict(data)
        assert env.name == "test-env"
        assert env.distro == "ubuntu-22.04"


class TestDistroModel:
    """发行版模型测试"""
    
    def test_create_distro(self):
        """测试创建发行版"""
        distro = Distro(
            name="ubuntu-22.04",
            version="22.04",
            description="Ubuntu 22.04 LTS"
        )
        
        assert distro.full_name == "ubuntu-22.04"
        assert distro.architecture == "aarch64"


class TestProgress:
    """下载进度测试"""
    
    def test_progress_update(self):
        """测试进度更新"""
        progress = Progress()
        progress.update(50, 100, 10.0)
        
        assert progress.percent == 50.0
        assert progress.downloaded == 50
        assert progress.total == 100
    
    def test_progress_calculations(self):
        """测试进度计算"""
        progress = Progress()
        progress.update(50 * 1024 * 1024, 100 * 1024 * 1024)
        
        assert progress.downloaded_mb == 50.0
        assert progress.total_mb == 100.0


class TestModels:
    """模型模块测试"""
    
    def test_download_task(self):
        """测试下载任务"""
        task = DownloadTask(
            url="https://example.com/file.tar.xz",
            destination="/tmp/file.tar.xz"
        )
        
        assert task.url == "https://example.com/file.tar.xz"
        assert task.max_retries == 3
