"""
测试环境管理器模块
"""

import pytest
import tempfile
import shutil
from pathlib import Path

from src.environment import EnvironmentManager
from src.config import Config, init_config


class TestEnvironmentManager:
    """环境管理器测试"""
    
    def setup_method(self):
        """设置测试环境"""
        self.temp_dir = tempfile.mkdtemp()
        self.config = init_config()
        self.config.set("environments_dir", self.temp_dir)
        
        self.env_mgr = EnvironmentManager()
    
    def teardown_method(self):
        """清理测试环境"""
        shutil.rmtree(self.temp_dir)
    
    def test_list_empty(self):
        """测试列出空环境列表"""
        envs = self.env_mgr.list()
        assert len(envs) == 0
    
    def test_get_nonexistent(self):
        """测试获取不存在的环境"""
        from src.logger import LazzyToolError, ErrorCodes
        
        with pytest.raises(LazzyToolError) as exc_info:
            self.env_mgr.get("nonexistent")
        
        assert exc_info.value.code == ErrorCodes.ENV_NOT_FOUND


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
