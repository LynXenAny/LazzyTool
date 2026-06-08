"""
LazzyTool 开发指南
"""

# 项目结构

```
lazzytool/
├── src/                      # 源代码
│   ├── __init__.py          # 包初始化
│   ├── main.py              # 主入口
│   ├── cli.py               # 命令行界面
│   ├── tui.py               # 文本用户界面
│   ├── config.py            # 配置管理
│   ├── logger.py            # 日志管理
│   ├── models.py            # 数据模型
│   ├── downloader.py        # 下载管理器
│   ├── image.py             # 镜像管理器
│   ├── environment.py       # 环境管理器
│   ├── backup.py            # 导入导出
│   └── package_manager.py   # 包管理集成
├── tests/                    # 测试文件
│   ├── test_models.py
│   └── test_environment.py
├── docs/                     # 文档
├── requirements.txt          # Python 依赖
├── install.sh               # 安装脚本
└── README.md                # 项目说明
```

# 开发环境设置

## 1. 安装依赖

```bash
# 进入项目目录
cd /workspace

# 安装 Python 依赖
pip install -r requirements.txt --break-system-packages
```

## 2. 代码风格

本项目遵循以下代码规范：

- 使用 4 个空格缩进
- 函数和类使用 docstring 文档字符串
- 类型注解用于函数参数和返回值
- 日志使用 logger 模块
- 错误处理使用 LazzyToolError 异常

## 3. 运行测试

```bash
# 运行所有测试
pytest tests/ -v

# 运行单个测试文件
pytest tests/test_models.py -v

# 运行并生成覆盖率报告
pytest tests/ --cov=src --cov-report=html
```

## 4. 调试技巧

```bash
# 启用详细日志
export LAZZYTOOL_DEBUG=1
python src/main.py create -n test -d ubuntu-22.04

# 查看日志文件
cat ~/.lazzytool/logs/lazzytool.log
```

# 架构设计

## 核心模块

### 1. Config (配置管理)
- 加载和保存全局配置
- 管理镜像源、下载目录等设置
- 自动创建必要的目录结构

### 2. LogManager (日志管理)
- 统一日志记录
- 支持控制台和文件输出
- 错误码定义和管理

### 3. Models (数据模型)
- Environment: 环境实例
- Distro: 发行版信息
- DownloadTask: 下载任务
- Progress: 下载进度

### 4. DownloadManager (下载管理)
- HTTP/HTTPS 下载
- 断点续传
- 自动重试
- 校验和验证

### 5. ImageManager (镜像管理)
- 发行版列表管理
- 镜像验证
- 镜像解压

### 6. EnvironmentManager (环境管理)
- 环境创建/删除
- 环境启动/停止
- 环境列表查询

### 7. BackupManager (备份管理)
- 环境导出
- 环境导入
- 元数据管理

### 8. CLI/TUI (用户界面)
- CLI: argparse 命令行界面
- TUI: 基于 Rich 的文本界面

# 添加新功能

## 步骤

1. **在 models.py 中定义数据模型**
```python
@dataclass
class NewFeature:
    name: str
    value: str
```

2. **实现核心功能模块**
```python
class NewFeatureManager:
    def __init__(self):
        self.config = get_config()
        self.logger = get_logger("new_feature")
    
    def do_something(self):
        pass
```

3. **添加 CLI 命令**
```python
def cmd_new_feature(self, args):
    mgr = NewFeatureManager()
    mgr.do_something()
```

4. **添加 TUI 菜单项**
```python
("✨ 新功能", self.cmd_new_feature)
```

5. **编写测试用例**
```python
def test_new_feature():
    mgr = NewFeatureManager()
    assert mgr.do_something() == expected
```

# 常见任务

## 添加新的发行版支持

1. 在 `downloader.py` 的 `get_supported_distros()` 中添加发行版信息
2. 在 `get_image_url()` 中添加镜像 URL

## 修改默认配置

编辑 `config.py` 中的 `DEFAULT_CONFIG` 字典。

## 添加新的错误类型

在 `logger.py` 中的 `ErrorCodes` 类添加错误码，在 `ERROR_MESSAGES` 中添加消息。

# 故障排查

## 下载失败

1. 检查网络连接
2. 更换镜像源（修改 config.json）
3. 查看日志文件：`~/.lazzytool/logs/lazzytool.log`

## 环境无法启动

1. 检查 proot 是否安装：`which proot`
2. 检查环境配置文件：`~/.lazzytool/environments/<name>/config.json`
3. 尝试手动启动：`proot -r <环境路径> -0 /bin/bash`

## 导入导出问题

1. 检查压缩包格式（tar.gz 或 tar.xz）
2. 检查磁盘空间
3. 查看错误日志
