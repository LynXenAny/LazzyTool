# LazzyTool

Proot 环境管理器 - 在 Android Termux 上管理 Linux 发行版

## 功能特性

- 创建/删除 proot 环境
- 支持多种 Linux 发行版（Ubuntu、Debian、Arch、Alpine）
- 环境导入/导出
- 包管理集成
- CLI 和 TUI 双界面

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 运行 CLI
python src/main.py --help

# 运行 TUI
python src/main.py
```

## 文档

- [需求文档](.monkeycode/specs/proot-env-manager/requirements.md)
- [设计文档](.monkeycode/specs/proot-env-manager/design.md)

## 许可证

MIT
