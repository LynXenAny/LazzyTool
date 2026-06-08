# Proot 环境管理器

Feature Name: proot-env-manager
Updated: 2026-06-07

## Description

LazzyTool 是一个专为 Android Termux 设计的 proot 环境管理器，提供完整的 Linux 环境生命周期管理能力。支持多种 Linux 发行版，具备 CLI 和 TUI 双界面，满足新手和高级用户的不同需求。

## Architecture

```mermaid
graph TD
    A[用户界面层] --> B[CLI 命令行]
    A --> C[TUI 文本界面]
    B --> D[核心控制层]
    C --> D
    D --> E[环境管理模块]
    D --> F[下载管理模块]
    D --> G[镜像管理模块]
    E --> H[proot 会话管理]
    E --> I[文件系统操作]
    F --> J[镜像下载]
    F --> K[断点续传]
    G --> L[导入导出]
    G --> M[备份恢复]
    H --> N[进程监控]
    I --> O[存储管理]
```

### 架构说明

1. **用户界面层**: 提供 CLI 和 TUI 两种交互方式
2. **核心控制层**: 统一命令解析和调度
3. **功能模块层**: 环境管理、下载管理、镜像管理三大核心模块
4. **基础服务层**: proot 会话、文件系统、进程监控等底层服务

## Components and Interfaces

### 1. CLI 命令行界面

**文件**: `src/cli.py`

```python
class CLI:
    def parse_command(args: List[str]) -> Command
    def execute(command: Command) -> Result
    def show_help() -> None
    def show_error(message: str, code: int) -> None
```

**支持的命令**:
- `create -n <name> -d <distro>` - 创建环境
- `start -n <name>` - 启动环境
- `stop -n <name>` - 停止环境
- `delete -n <name>` - 删除环境
- `list [--format <format>]` - 列出环境
- `export -n <name> -o <output>` - 导出环境
- `import -f <file> -n <name>` - 导入环境
- `help [command]` - 显示帮助

### 2. TUI 文本界面

**文件**: `src/tui.py`

```python
class TUI:
    def render_main_menu() -> Menu
    def render_environment_list(environments: List[Env]) -> ListDisplay
    def render_dialog(title: str, content: str) -> Dialog
    def handle_input(key: str) -> Action
    def show_notification(message: str, level: LogLevel) -> None
```

**界面元素**:
- 主菜单
- 环境列表（支持搜索、排序）
- 操作对话框
- 进度条显示
- 通知提示

### 3. 环境管理器

**文件**: `src/environment.py`

```python
class EnvironmentManager:
    def create(name: str, distro: str) -> Environment
    def start(name: str) -> ProotSession
    def stop(name: str) -> bool
    def delete(name: str) -> bool
    def list() -> List[Environment]
    def get(name: str) -> Environment
```

**Environment 数据结构**:
```python
class Environment:
    name: str
    distro: str
    path: str
    size: int
    status: str  # running, stopped, error
    created_at: datetime
    updated_at: datetime
```

### 4. 下载管理器

**文件**: `src/downloader.py`

```python
class DownloadManager:
    def download(url: str, dest: str, checksum: str) -> DownloadTask
    def resume(task: DownloadTask) -> DownloadTask
    def cancel(task: DownloadTask) -> bool
    def get_progress(task: DownloadTask) -> Progress
```

**Progress 数据结构**:
```python
class Progress:
    downloaded: int
    total: int
    speed: float  # bytes/s
    eta: int  # seconds
    status: str  # downloading, verifying, completed, error
```

### 5. 镜像管理器

**文件**: `src/image.py`

```python
class ImageManager:
    def get_supported_distros() -> List[Distro]
    def add_custom_image(name: str, url: str, checksum: str) -> Distro
    def verify_image(path: str, checksum: str) -> bool
    def extract(archive: str, dest: str) -> bool
```

## Data Models

### 1. 环境配置文件

**路径**: `~/.lazzytool/environments/<name>/config.json`

```json
{
    "name": "ubuntu-dev",
    "distro": "ubuntu-22.04",
    "path": "/data/data/com.termux/files/home/.lazzytool/environments/ubuntu-dev",
    "size_mb": 1024,
    "status": "stopped",
    "created_at": "2026-06-07T10:00:00Z",
    "updated_at": "2026-06-07T10:00:00Z",
    "packages": ["python3", "git", "vim"],
    "settings": {
        "username": "user",
        "home": "/home/user"
    }
}
```

### 2. 全局配置文件

**路径**: `~/.lazzytool/config.json`

```json
{
    "default_distro": "ubuntu-22.04",
    "download_dir": "/sdcard/Download",
    "environments_dir": "/data/data/com.termux/files/home/.lazzytool/environments",
    "mirrors": {
        "ubuntu": "https://mirrors.tuna.tsinghua.edu.cn/ubuntu-ports",
        "debian": "https://mirrors.tuna.tsinghua.edu.cn/debian"
    },
    "network": {
        "max_retries": 3,
        "timeout": 30,
        "parallel_downloads": 4
    }
}
```

### 3. 日志文件

**路径**: `~/.lazzytool/logs/lazzytool.log`

```json
{
    "timestamp": "2026-06-07T10:00:00Z",
    "level": "INFO",
    "module": "environment",
    "action": "create",
    "message": "Creating environment ubuntu-dev",
    "details": {
        "distro": "ubuntu-22.04",
        "path": "/path/to/env"
    }
}
```

## Correctness Properties

### 不变量

1. **环境唯一性**: 同一时间不存在两个同名的环境
2. **状态一致性**: 环境状态（running/stopped）始终与实际进程状态一致
3. **数据完整性**: 所有下载的镜像必须通过校验和验证
4. **原子操作**: 创建、删除等操作要么完全成功，要么完全回滚

### 约束条件

1. **存储空间**: 创建环境前剩余空间必须大于镜像大小的 2 倍
2. **并发限制**: 同一时间只能有一个下载任务
3. **进程隔离**: proot 环境不能访问主机敏感目录（/system, /vendor等）
4. **名称规范**: 环境名称只能包含小写字母、数字和连字符

## Error Handling

### 错误类型与处理策略

| 错误代码 | 错误类型 | 处理策略 |
|---------|---------|---------|
| E001 | 环境已存在 | 提示用户更换名称或使用--force 覆盖 |
| E002 | 环境不存在 | 列出可用环境供用户选择 |
| E003 | 下载失败 | 自动重试 3 次，失败后提供备用镜像源 |
| E004 | 校验和错误 | 删除损坏文件，重新下载 |
| E005 | 空间不足 | 显示所需空间和可用空间，建议清理 |
| E006 | proot 启动失败 | 显示详细日志，检查权限和依赖 |
| E007 | 网络超时 | 切换镜像源，支持断点续传 |
| E008 | 权限错误 | 指导用户授予 Termux 存储权限 |

### 错误恢复流程

```mermaid
graph LR
    A[错误发生] --> B{错误类型}
    B -->|可恢复 | C[执行回滚]
    B -->|不可恢复 | D[清理现场]
    C --> E[记录日志]
    D --> E
    E --> F[显示错误信息]
    F --> G[提供解决建议]
```

## Test Strategy

### 1. 单元测试

**覆盖模块**:
- `cli.py` - 命令解析测试
- `environment.py` - 环境操作测试
- `downloader.py` - 下载逻辑测试
- `image.py` - 镜像验证测试

**测试框架**: pytest

示例测试：
```python
def test_create_environment():
    manager = EnvironmentManager()
    env = manager.create("test-env", "ubuntu-22.04")
    assert env.name == "test-env"
    assert os.path.exists(env.path)

def test_download_resume():
    downloader = DownloadManager()
    task = downloader.download(url, dest, checksum)
    downloader.cancel(task)
    task = downloader.resume(task)
    assert task.status == "completed"
```

### 2. 集成测试

**测试场景**:
1. 完整创建流程：下载→解压→配置→启动
2. 导入导出流程：导出→删除→导入→验证
3. 并发操作：同时操作多个环境

### 3. E2E 测试

**测试用例**:
1. 新手用户通过 TUI 创建并启动 Ubuntu 环境
2. 高级用户通过 CLI 批量管理多个环境
3. 网络中断后续传下载
4. 异常断电后的环境恢复

### 4. 性能测试

**测试指标**:
- 冷启动时间 < 3 秒
- 下载速度达到网络带宽的 80%
- 列表命令响应时间 < 100ms
- 内存占用 < 50MB（非运行状态）

## References

[^1]: (Website) - [PRoot 官方文档](https://github.com/termux/proot)
[^2]: (Website) - [Termux 官方 Wiki](https://wiki.termux.com/wiki/Main_Page)
[^3]: (Website) - [proot-distro 源码](https://github.com/termux/proot-distro)
[^4]: (Filename#L1) - [需求文档](.monkeycode/specs/proot-env-manager/requirements.md)
