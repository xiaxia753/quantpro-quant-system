#!/usr/bin/env python3
"""
快速测试脚本 - 验证量化系统基本功能

使用方法:
    python scripts/quick_test.py
"""

import sys
from pathlib import Path
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger

def setup_logger():
    """配置日志"""
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
        level="INFO",
    )

def test_imports():
    """测试模块导入"""
    print("\n" + "=" * 60)
    print("测试 1: 模块导入")
    print("=" * 60)
    
    try:
        from src.data import Database, AkShareDataSource
        print("✅ 数据模块导入成功")
    except Exception as e:
        print(f"❌ 数据模块导入失败：{e}")
        return False
    
    try:
        from src.strategy import Strategy, Signal, DualMaStrategy
        print("✅ 策略模块导入成功")
    except Exception as e:
        print(f"❌ 策略模块导入失败：{e}")
        return False
    
    try:
        from src.backtest import BacktestEngine, Portfolio, PerformanceAnalyzer
        print("✅ 回测模块导入成功")
    except Exception as e:
        print(f"❌ 回测模块导入失败：{e}")
        return False
    
    return True

def test_database():
    """测试数据库"""
    print("\n" + "=" * 60)
    print("测试 2: 数据库")
    print("=" * 60)
    
    try:
        from src.data.database import Database
        db = Database()
        print(f"✅ 数据库初始化成功 - 路径：{db.db_path}")
        return True
    except Exception as e:
        print(f"❌ 数据库初始化失败：{e}")
        return False

def test_strategy():
    """测试策略"""
    print("\n" + "=" * 60)
    print("测试 3: 策略")
    print("=" * 60)
    
    try:
        from src.strategy.examples.dual_ma import DualMaStrategy
        strategy = DualMaStrategy(short_window=5, long_window=20)
        print(f"✅ 双均线策略创建成功 - {strategy}")
        return True
    except Exception as e:
        print(f"❌ 策略创建失败：{e}")
        return False

def test_backtest_engine():
    """测试回测引擎"""
    print("\n" + "=" * 60)
    print("测试 4: 回测引擎")
    print("=" * 60)
    
    try:
        from src.backtest.engine import BacktestEngine
        engine = BacktestEngine(initial_capital=100000)
        print(f"✅ 回测引擎初始化成功 - 初始资金：¥{engine.initial_capital:,.2f}")
        return True
    except Exception as e:
        print(f"❌ 回测引擎初始化失败：{e}")
        return False

def test_portfolio():
    """测试投资组合"""
    print("\n" + "=" * 60)
    print("测试 5: 投资组合")
    print("=" * 60)
    
    try:
        from src.backtest.portfolio import Portfolio
        portfolio = Portfolio(initial_cash=100000)
        
        # 测试买入
        portfolio.buy(10.0, 1000, 10000 * 1.0003)
        print(f"✅ 买入测试成功 - {portfolio}")
        
        # 测试卖出
        portfolio.sell(11.0, 500, 5500 * 0.9997)
        print(f"✅ 卖出测试成功 - {portfolio}")
        
        # 打印摘要
        summary = portfolio.get_summary()
        print(f"   组合摘要：{summary}")
        
        return True
    except Exception as e:
        print(f"❌ 投资组合测试失败：{e}")
        return False

def test_performance():
    """测试绩效分析"""
    print("\n" + "=" * 60)
    print("测试 6: 绩效分析")
    print("=" * 60)
    
    try:
        from src.backtest.performance import PerformanceAnalyzer
        
        # 创建模拟权益曲线
        equity_curve = [
            {'date': '2024-01-01', 'equity': 100000, 'cash': 100000, 'position_value': 0},
            {'date': '2024-01-02', 'equity': 101000, 'cash': 50000, 'position_value': 51000},
            {'date': '2024-01-03', 'equity': 102000, 'cash': 50000, 'position_value': 52000},
            {'date': '2024-01-04', 'equity': 100000, 'cash': 50000, 'position_value': 50000},
            {'date': '2024-01-05', 'equity': 105000, 'cash': 50000, 'position_value': 55000},
        ]
        
        trades = [
            {'action': 'BUY', 'price': 10.0, 'volume': 5000},
            {'action': 'SELL', 'price': 11.0, 'volume': 5000},
        ]
        
        analyzer = PerformanceAnalyzer(equity_curve, trades)
        metrics = analyzer.calculate_metrics()
        
        print(f"✅ 绩效分析成功")
        print(f"   总收益率：{metrics['total_return']:.2%}")
        print(f"   夏普比率：{metrics['sharpe_ratio']:.2f}")
        print(f"   最大回撤：{metrics['max_drawdown']:.2%}")
        
        return True
    except Exception as e:
        print(f"❌ 绩效分析测试失败：{e}")
        return False

def main():
    """主函数"""
    setup_logger()
    
    print("\n" + "=" * 60)
    print("  QuantPro 量化交易系统 - 快速测试")
    print("=" * 60)
    print(f"  测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    results = []
    
    # 运行测试
    results.append(("模块导入", test_imports()))
    results.append(("数据库", test_database()))
    results.append(("策略", test_strategy()))
    results.append(("回测引擎", test_backtest_engine()))
    results.append(("投资组合", test_portfolio()))
    results.append(("绩效分析", test_performance()))
    
    # 汇总结果
    print("\n" + "=" * 60)
    print("  测试结果汇总")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {name}: {status}")
    
    print("-" * 60)
    print(f"  总计：{passed}/{total} 通过 ({passed/total*100:.1f}%)")
    print("=" * 60)
    
    if passed == total:
        print("\n🎉 所有测试通过！系统可以正常使用。")
        return 0
    else:
        print(f"\n⚠️  {total - passed} 个测试失败，请检查相关模块。")
        return 1

if __name__ == "__main__":
    sys.exit(main())
