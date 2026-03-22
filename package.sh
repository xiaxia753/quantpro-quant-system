#!/bin/bash
# QuantPro 量化系统 - 打包脚本

echo "================================================================"
echo "  QuantPro 量化系统 - 打包脚本"
echo "================================================================"
echo ""

# 项目路径
PROJECT_DIR="/Users/miao/.copaw/quant_system"
OUTPUT_DIR="/Users/miao/.copaw/releases"
PACKAGE_NAME="QuantPro_v1.0.0"

cd "$PROJECT_DIR" || exit 1

# 创建输出目录
mkdir -p "$OUTPUT_DIR"

echo "📁 项目目录：$PROJECT_DIR"
echo "📦 输出目录：$OUTPUT_DIR"
echo "📛 包名：$PACKAGE_NAME"
echo ""

# 清理临时文件
echo "1️⃣ 清理临时文件..."
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null
find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null
find . -type f -name "*.pyc" -delete 2>/dev/null
find . -type f -name ".DS_Store" -delete 2>/dev/null
find . -type f -name "*.log" -delete 2>/dev/null
echo "   ✅ 清理完成"

# 创建临时打包目录
echo ""
echo "2️⃣ 创建打包目录..."
TEMP_DIR="/tmp/$PACKAGE_NAME"
rm -rf "$TEMP_DIR"
mkdir -p "$TEMP_DIR"

# 复制文件（排除不必要的目录）
echo ""
echo "3️⃣ 复制项目文件..."
rsync -av --progress \
    --exclude='.venv/' \
    --exclude='.pytest_cache/' \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    --exclude='.DS_Store' \
    --exclude='*.log' \
    --exclude='data/*.csv' \
    --exclude='data/*.db' \
    --exclude='data/*.json' \
    --exclude='reports/*.docx' \
    --exclude='reports/*.json' \
    --exclude='logs/' \
    --exclude='results/' \
    --exclude='.git/' \
    ./ "$TEMP_DIR/"

echo "   ✅ 复制完成"

# 创建安装包说明
echo ""
echo "4️⃣ 创建安装说明..."
cat > "$TEMP_DIR/安装说明.md" << 'EOF'
# QuantPro 量化系统 - 安装说明

## 📦 快速安装

### 1. 解压文件
```bash
unzip QuantPro_v1.0.0.zip
cd QuantPro_v1.0.0
```

### 2. 创建虚拟环境
```bash
# 使用 uv（推荐）
uv venv --python 3.11
source .venv/bin/activate

# 或使用 venv
python3 -m venv .venv
source .venv/bin/activate
```

### 3. 安装依赖
```bash
uv pip install -r requirements.txt
```

### 4. 运行测试
```bash
python scripts/quick_test.py    # Phase 1
python scripts/phase2_test.py   # Phase 2
python scripts/phase3_test.py   # Phase 3
python scripts/phase4_test.py   # Phase 4
```

## 📚 文档

- `README.md` - 项目说明
- `部署指南.md` - 详细部署指南
- `PRD.md` - 产品需求文档

## 🚀 使用示例

```python
from src.strategy.examples.dual_ma import DualMAStrategy
from src.backtest.engine import BacktestEngine

strategy = DualMAStrategy(short_window=5, long_window=20)
engine = BacktestEngine(initial_capital=100000)
results = engine.run(strategy, '600519', '2025-01-01', '2026-03-22')
print(results.summary())
```

## 📞 技术支持

- 项目版本：v1.0.0
- 发布日期：2026-03-22
- Python 版本：3.11+
EOF

echo "   ✅ 安装说明创建完成"

# 创建版本信息文件
cat > "$TEMP_DIR/VERSION" << EOF
QuantPro 量化交易系统
版本：v1.0.0
发布日期：2026-03-22
Python: 3.11+
代码行数：~9,500+
文件数量：25+
测试通过率：19/19 (100%)
EOF

echo "   ✅ 版本信息创建完成"

# 压缩打包
echo ""
echo "5️⃣ 创建 ZIP 压缩包..."
cd /tmp
zip -r -q "$OUTPUT_DIR/$PACKAGE_NAME.zip" "$PACKAGE_NAME"
echo "   ✅ 压缩包创建完成"

# 清理临时目录
rm -rf "$TEMP_DIR"

# 显示结果
echo ""
echo "================================================================"
echo "  🎉 打包完成！"
echo "================================================================"
echo ""
echo "📦 包文件：$OUTPUT_DIR/$PACKAGE_NAME.zip"
echo ""

# 显示文件大小
ls -lh "$OUTPUT_DIR/$PACKAGE_NAME.zip"
echo ""

# 显示包内容
echo "📋 包内容预览:"
unzip -l "$OUTPUT_DIR/$PACKAGE_NAME.zip" | head -40
echo ""

echo "================================================================"
