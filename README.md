# QuantPro 量化交易系统

[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Status](https://img.shields.io/badge/status-beta-orange.svg)](https://github.com/)

**专业的量化交易系统的研究与回测框架**

---

## 📖 目录

- [简介](#简介)
- [系统架构](#系统架构)
- [核心功能](#核心功能)
- [快速开始](#快速开始)
- [使用示例](#使用示例)
- [模块说明](#模块说明)
- [测试报告](#测试报告)
- [项目结构](#项目结构)
- [贡献指南](#贡献指南)
- [许可证](#许可证)

---

## 📊 简介

QuantPro 是一个功能完整的量化交易系统，提供从数据采集、策略开发、回测分析到交易执行的全流程支持。系统采用模块化设计，易于扩展和定制。

### 核心特性

- **多数据源支持**: AkShare/CSV/数据库
- **丰富的技术指标**: 20+ 常用指标（MACD/KDJ/RSI/BOLL 等）
- **多因子框架**: 11 个预定义因子 + 自定义因子
- **事件驱动回测**: 高精度回测引擎
- **完整的交易系统**: 订单管理/持仓管理/执行引擎
- **专业风控系统**: VaR/止损止盈/仓位控制/合规检查

---

## 🏗️ 系统架构

```
QuantPro 量化系统
│
├── Phase 1: 基础框架 ✅
│   ├── 数据模块 (database.py, akshare_data.py, downloader.py)
│   ├── 策略模块 (base.py, dual_ma.py, momentum.py)
│   └── 回测模块 (engine.py, portfolio.py, performance.py)
│
├── Phase 2: 策略引擎增强 ✅
│   ├── 技术指标库 (pandas_indicators.py - 20+ 指标)
│   └── 因子框架 (factor_base.py, factor_library.py, factor_analyzer.py)
│
├── Phase 3: 交易系统 ✅
│   ├── 订单管理 (order.py - Order/OrderManager)
│   ├── 交易组合 (portfolio.py - TradingPortfolio)
│   └── 执行引擎 (execution.py - ExecutionEngine/SimulatedEngine)
│
└── Phase 4: 风控系统 ✅
    ├── 风险指标 (risk_metrics.py - VaR/回撤/波动率)
    ├── 止损止盈 (stop_loss.py - 固定/移动/时间止损)
    ├── 仓位控制 (position_control.py - 限制/计算/调整)
    ├── 合规检查 (compliance.py - 黑名单/ST/停牌/交易时间)
    └── 风控引擎 (risk_engine.py - 整合所有风控模块)
```

---

## 🎯 核心功能

### 1. 数据采集
- ✅ AkShare 数据源（A 股/期货/基金/宏观经济）
- ✅ CSV 文件导入
- ✅ SQLite 数据库存储
- ✅ 数据下载器（批量下载历史数据）

### 2. 策略开发
- ✅ 策略基类（统一接口）
- ✅ 双均线策略（示例）
- ✅ 动量策略（示例）
- ✅ 自定义策略（继承 Strategy 基类）

### 3. 技术指标
- ✅ 趋势指标：MA/EMA/MACD/ADX
- ✅ 动量指标：RSI/KDJ/CCI/Williams %R
- ✅ 波动率指标：BOLL/ATR
- ✅ 成交量指标：OBV/MFI

### 4. 因子分析
- ✅ 11 个预定义因子（动量/价值/质量/波动率等）
- ✅ 因子 IC 分析
- ✅ 因子分层回测
- ✅ 因子正交化

### 5. 回测引擎
- ✅ 事件驱动架构
- ✅ 支持多股票回测
- ✅ 手续费计算（印花税/佣金/过户费）
- ✅ 绩效分析（年化收益/Sharpe/最大回撤等）

### 6. 交易执行
- ✅ 订单管理（LIMIT/MARKET/STOP）
- ✅ 持仓管理（多头/空头）
- ✅ 执行引擎（模拟/实盘接口）
- ✅ 成交回报

### 7. 风险控制
- ✅ 风险指标（VaR/最大回撤/波动率/Sharpe）
- ✅ 止损止盈（固定/移动/时间/条件）
- ✅ 仓位控制（凯利公式/波动率调整）
- ✅ 合规检查（黑名单/ST/停牌/交易时间）

---

## 🚀 快速开始

### 安装依赖

```bash
# 创建虚拟环境
cd quant_system
uv venv --python 3.11
source .venv/bin/activate

# 安装依赖
uv pip install -r requirements.txt

# 可选：安装 AkShare（金融数据）
uv pip install akshare
```

### 运行测试

```bash
# Phase 1 测试
python scripts/quick_test.py

# Phase 2 测试
python scripts/phase2_test.py

# Phase 3 测试
python scripts/phase3_test.py

# Phase 4 测试
python scripts/phase4_test.py
```

### 运行策略回测

```python
from src.strategy.examples.dual_ma import DualMAStrategy
from src.backtest.engine import BacktestEngine

# 创建策略
strategy = DualMAStrategy(short_window=5, long_window=20)

# 创建回测引擎
engine = BacktestEngine(initial_capital=100000)

# 运行回测
results = engine.run(strategy, '600519', '2025-01-01', '2026-03-22')

# 查看结果
print(results.summary())
```

---

## 📝 使用示例

### 1. 创建自定义策略

```python
from src.strategy.base import Strategy, Signal

class MyStrategy(Strategy):
    def __init__(self, params):
        super().__init__('MyStrategy', params)
    
    def generate_signals(self, data):
        signals = []
        for i in range(len(data)):
            # 你的策略逻辑
            if data['close'].iloc[i] > data['ma20'].iloc[i]:
                signals.append(Signal('buy', data.index[i]))
            elif data['close'].iloc[i] < data['ma20'].iloc[i]:
                signals.append(Signal('sell', data.index[i]))
        return signals
```

### 2. 使用技术指标

```python
from src.indicators.pandas_indicators import PandasIndicators
import pandas as pd

# 计算 MACD
df = pd.read_csv('stock_data.csv')
macd, signal, hist = PandasIndicators.macd(df['close'])

# 计算 RSI
rsi = PandasIndicators.rsi(df['close'], period=14)

# 计算布林带
upper, middle, lower = PandasIndicators.bollinger_bands(df['close'])
```

### 3. 设置止损止盈

```python
from src.risk.stop_loss import StopLossManager

manager = StopLossManager()

# 固定止损
manager.add_fixed_stop_loss('600519', 100, 1800.0, 5.0)

# 移动止损
manager.add_trailing_stop('600519', 100, 1800.0, 5.0)

# 固定止盈
manager.add_fixed_take_profit('600519', 100, 1800.0, 10.0)

# 检查止损
triggered = manager.check_all_stops({'600519': 1700.0})
```

### 4. 风险控制

```python
from src.risk.risk_engine import RiskControlEngine

# 初始化风控引擎
engine = RiskControlEngine(initial_capital=100000)

# 交易前检查
result = engine.pre_trade_check(
    stock_code='600519',
    action='buy',
    quantity=100,
    price=1800,
    industry='食品饮料'
)

if result['is_allowed']:
    print("✅ 交易允许")
else:
    print("❌ 交易拒绝")
```

---

## 📚 模块说明

### 数据模块 (`src/data/`)
- `database.py`: SQLite 数据库操作
- `akshare_data.py`: AkShare 数据源接口
- `downloader.py`: 批量数据下载器

### 策略模块 (`src/strategy/`)
- `base.py`: 策略基类
- `examples/dual_ma.py`: 双均线策略
- `examples/momentum.py`: 动量策略

### 指标模块 (`src/indicators/`)
- `pandas_indicators.py`: Pandas 实现的技术指标（无需 TA-Lib）
- `talib_indicators.py`: TA-Lib 封装（可选）

### 因子模块 (`src/factors/`)
- `factor_base.py`: 因子基类
- `factor_library.py`: 因子库（11 个预定义因子）
- `factor_analyzer.py`: 因子分析器（IC 分析/分层回测）

### 回测模块 (`src/backtest/`)
- `engine.py`: 回测引擎
- `portfolio.py`: 回测组合
- `performance.py`: 绩效分析

### 交易模块 (`src/trading/`)
- `order.py`: 订单管理
- `portfolio.py`: 交易组合
- `execution.py`: 执行引擎

### 风控模块 (`src/risk/`)
- `risk_metrics.py`: 风险指标
- `stop_loss.py`: 止损止盈
- `position_control.py`: 仓位控制
- `compliance.py`: 合规检查
- `risk_engine.py`: 风控引擎

---

## 📊 测试报告

| 阶段 | 测试文件 | 通过率 | 说明 |
|------|----------|--------|------|
| Phase 1 | `scripts/quick_test.py` | 6/6 (100%) | 基础框架测试 |
| Phase 2 | `scripts/phase2_test.py` | 4/4 (100%) | 策略引擎增强测试 |
| Phase 3 | `scripts/phase3_test.py` | 4/4 (100%) | 交易系统测试 |
| Phase 4 | `scripts/phase4_test.py` | 5/5 (100%) | 风控系统测试 |
| **总计** | - | **19/19 (100%)** | - |

---

## 📁 项目结构

```
quant_system/
├── src/
│   ├── data/              # 数据模块
│   ├── strategy/          # 策略模块
│   ├── indicators/        # 技术指标
│   ├── factors/           # 因子分析
│   ├── backtest/          # 回测模块
│   ├── trading/           # 交易模块
│   └── risk/              # 风控模块
├── scripts/               # 测试脚本
│   ├── quick_test.py
│   ├── phase2_test.py
│   ├── phase3_test.py
│   └── phase4_test.py
├── data/                  # 数据目录
├── reports/               # 报告输出
├── tests/                 # 单元测试
├── requirements.txt       # 依赖列表
├── README.md             # 本文件
├── PRD.md                # 产品需求文档
└── Phase{1-4}_完成报告.md  # 各阶段报告
```

---

## 🤝 贡献指南

欢迎贡献代码、报告问题或提出建议！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

---

## 📞 联系方式

- **项目负责人**: AI 商业分析师
- **开发团队**: Claude Code + wshobson/agents 插件
- **项目启动**: 2026-03-21
- **当前版本**: v1.0.0-beta

---

## 🎉 致谢

感谢以下开源项目：
- [AkShare](https://github.com/akfamily/akshare) - 金融数据接口
- [Pandas](https://pandas.pydata.org/) - 数据处理
- [NumPy](https://numpy.org/) - 科学计算

---

**Built with ❤️ by QuantPro Team**
