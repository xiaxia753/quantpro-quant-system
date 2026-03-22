#!/bin/bash
# QuantPro 量化系统 - 一键部署脚本

echo "================================================================"
echo "  QuantPro 量化交易系统 - 一键部署脚本"
echo "================================================================"
echo ""

# 项目路径
PROJECT_DIR="/Users/miao/.copaw/quant_system"
cd "$PROJECT_DIR" || exit 1

echo "📁 项目目录：$PROJECT_DIR"
echo ""

# 1. 检查 Python 版本
echo "1️⃣ 检查 Python 版本..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "   Python 版本：$PYTHON_VERSION"

# 2. 检查 uv
echo ""
echo "2️⃣ 检查 uv 工具..."
if command -v uv &> /dev/null; then
    UV_VERSION=$(uv --version)
    echo "   ✅ uv 已安装：$UV_VERSION"
else
    echo "   ❌ uv 未安装，请先安装：curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# 3. 创建虚拟环境
echo ""
echo "3️⃣ 创建虚拟环境..."
if [ -d ".venv" ]; then
    echo "   ⚠️  虚拟环境已存在，跳过创建"
else
    uv venv --python 3.11
    echo "   ✅ 虚拟环境创建成功"
fi

# 4. 激活虚拟环境
echo ""
echo "4️⃣ 激活虚拟环境..."
source .venv/bin/activate
echo "   ✅ 虚拟环境已激活"

# 5. 安装依赖
echo ""
echo "5️⃣ 安装依赖包..."
uv pip install -r requirements.txt
echo "   ✅ 依赖安装完成"

# 6. 验证安装
echo ""
echo "6️⃣ 验证安装..."
python3 -c "import pandas; print(f'   ✅ pandas: {pandas.__version__}')"
python3 -c "import numpy; print(f'   ✅ numpy: {numpy.__version__}')"
python3 -c "import scipy; print(f'   ✅ scipy: {scipy.__version__}')"

# 7. 运行测试
echo ""
echo "7️⃣ 运行系统测试..."
echo ""

# Phase 1
echo "   --- Phase 1: 基础框架 ---"
python3 scripts/quick_test.py 2>&1 | tail -5

# Phase 2
echo ""
echo "   --- Phase 2: 策略引擎增强 ---"
python3 scripts/phase2_test.py 2>&1 | tail -5

# Phase 3
echo ""
echo "   --- Phase 3: 交易系统 ---"
python3 scripts/phase3_test.py 2>&1 | tail -5

# Phase 4
echo ""
echo "   --- Phase 4: 风控系统 ---"
python3 scripts/phase4_test.py 2>&1 | tail -5

# 8. 创建数据目录
echo ""
echo "8️⃣ 创建数据目录..."
mkdir -p data reports logs
echo "   ✅ 目录创建完成"

# 9. 部署总结
echo ""
echo "================================================================"
echo "  🎉 QuantPro 量化系统部署完成！"
echo "================================================================"
echo ""
echo "📁 项目目录：$PROJECT_DIR"
echo "🐍 Python 环境：$PROJECT_DIR/.venv"
echo ""
echo "🚀 快速开始:"
echo "   cd $PROJECT_DIR"
echo "   source .venv/bin/activate"
echo "   python scripts/phase4_test.py  # 运行测试"
echo ""
echo "📚 文档:"
echo "   - README.md          - 项目说明"
echo "   - PRD.md             - 产品需求文档"
echo "   - Phase{1-4}_完成报告.md - 各阶段报告"
echo ""
echo "================================================================"
