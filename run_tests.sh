#!/bin/bash
# 运行所有测试

set -e

echo "======================================"
echo "  LazzyTool 测试套件"
echo "======================================"
echo ""

# 检查是否安装了 pytest
if ! command -v pytest &> /dev/null; then
    echo "错误：未找到 pytest"
    echo "请先安装：pip install pytest"
    exit 1
fi

# 运行单元测试
echo "[1/2] 运行单元测试..."
pytest tests/test_models.py tests/test_environment.py -v \
    --tb=short \
    --color=yes

echo ""
echo "======================================"
echo "  测试完成！"
echo "======================================"
echo ""
