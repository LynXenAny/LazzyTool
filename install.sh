#!/bin/bash
# LazzyTool 安装脚本

set -e

echo "======================================"
echo "  LazzyTool 安装脚本"
echo "======================================"

# 检查是否在 Termux 中运行
if [ -z "$PREFIX" ]; then
    echo "警告：似乎不在 Termux 中运行"
    echo "LazzyTool 专为 Android Termux 设计"
    read -p "继续安装吗？(y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# 检查 Python 是否安装
if ! command -v python &> /dev/null; then
    echo "错误：未找到 Python"
    echo "请先安装 Python: pkg install python"
    exit 1
fi

# 检查 proot 是否安装
if ! command -v proot &> /dev/null; then
    echo "错误：未找到 proot"
    echo "请先安装 proot: pkg install proot"
    exit 1
fi

echo ""
echo "[1/3] 安装 Python 依赖..."
pip install -r requirements.txt --break-system-packages > /dev/null 2>&1 || pip install -r requirements.txt

echo ""
echo "[2/3] 创建启动脚本..."
INSTALL_DIR="$HOME/.lazzytool-app"
mkdir -p "$INSTALL_DIR"

# 复制文件
cp -r src "$INSTALL_DIR/"
rm -rf "$INSTALL_DIR/src/__pycache__"
cp requirements.txt "$INSTALL_DIR/"
cp src/main.py "$INSTALL_DIR/lazzytool"

chmod +x "$INSTALL_DIR/lazzytool"

echo ""
echo "[3/3] 配置环境变量..."
if [ -f "$HOME/.bashrc" ]; then
    if ! grep -q "lazzytool" "$HOME/.bashrc"; then
        echo "export PATH=\"$INSTALL_DIR:\$PATH\"" >> "$HOME/.bashrc"
    fi
fi

if [ -f "$HOME/.zshrc" ]; then
    if ! grep -q "lazzytool" "$HOME/.zshrc"; then
        echo "export PATH=\"$INSTALL_DIR:\$PATH\"" >> "$HOME/.zshrc"
    fi
fi

echo ""
echo "======================================"
echo "  安装完成!"
echo "======================================"
echo ""
echo "使用方法:"
echo "  lazzytool          - 运行 TUI 界面"
echo "  lazzytool --help   - 查看 CLI 帮助"
echo "  lazzytool create   - 创建环境"
echo ""
echo "如需手动启动，可运行："
echo "  python $INSTALL_DIR/lazzytool"
echo ""

if [ -n "$BASH_VERSION" ] || [ -n "$ZSH_VERSION" ]; then
    echo "正在重新加载 shell 配置..."
    source "$HOME/.bashrc" 2>/dev/null || source "$HOME/.zshrc" 2>/dev/null || true
fi

echo "完成！🎉"
