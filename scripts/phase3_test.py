#!/usr/bin/env python3
"""
Phase 3 测试脚本 - 验证交易系统功能

使用方法:
    python scripts/phase3_test.py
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

def test_order_module():
    """测试订单模块"""
    print("\n" + "=" * 60)
    print("测试 1: 订单模块")
    print("=" * 60)
    
    try:
        from src.trading.order import Order, OrderType, OrderSide, OrderStatus, OrderManager
        
        # 创建订单
        order = Order(
            symbol="600519",
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            quantity=1000,
            price=1800.0
        )
        
        print(f"✅ 订单创建成功 - {order}")
        print(f"   订单状态：{order.status.value}")
        
        # 模拟成交
        order.fill(1800.0, 500, 1.0)
        print(f"✅ 部分成交 - {order.filled_quantity}/{order.quantity}")
        
        order.fill(1800.0, 500, 1.0)
        print(f"✅ 完全成交 - 状态：{order.status.value}")
        
        # 订单管理器
        manager = OrderManager()
        order2 = manager.create_order("000001", OrderSide.BUY, OrderType.MARKET, 100)
        print(f"✅ 订单管理器 - 创建订单：{order2}")
        
        return True
        
    except Exception as e:
        print(f"❌ 订单模块测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False

def test_portfolio_module():
    """测试交易组合模块"""
    print("\n" + "=" * 60)
    print("测试 2: 交易组合模块")
    print("=" * 60)
    
    try:
        from src.trading.portfolio import TradingPortfolio
        
        # 创建组合
        portfolio = TradingPortfolio(initial_cash=100000)
        print(f"✅ 组合创建成功 - 初始资金：¥{portfolio.initial_cash:,.2f}")
        
        # 买入测试
        result = portfolio.buy("600519", 100, 1800.0)
        print(f"✅ 买入测试 - {result['success']}")
        
        # 更新价格
        portfolio.update_price("600519", 1850.0)
        
        # 组合摘要
        summary = portfolio.get_summary()
        print(f"✅ 组合摘要 - 总值：¥{summary['total_value']:,.2f}, 收益：{summary['total_return']:.2%}")
        
        # 卖出测试
        result = portfolio.sell("600519", 50, 1850.0)
        print(f"✅ 卖出测试 - {result['success']}")
        
        return True
        
    except Exception as e:
        print(f"❌ 交易组合测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False

def test_execution_engine():
    """测试执行引擎"""
    print("\n" + "=" * 60)
    print("测试 3: 执行引擎")
    print("=" * 60)
    
    try:
        from src.trading.execution import ExecutionEngine, TradingPortfolio
        from src.trading.order import Order, OrderType, OrderSide
        
        # 创建组合和执行引擎
        portfolio = TradingPortfolio(initial_cash=100000)
        engine = ExecutionEngine(portfolio)
        
        print(f"✅ 执行引擎创建成功")
        
        # 创建订单
        order = Order(
            symbol="600519",
            side=OrderSide.BUY,
            order_type=OrderType.MARKET,
            quantity=100,
            price=1800.0
        )
        
        # 提交订单
        result = engine.submit_order(order)
        print(f"✅ 订单提交 - 结果：{result['success']}")
        
        # 统计
        stats = engine.get_statistics()
        print(f"✅ 执行统计 - 成交数：{stats['total_executions']}")
        
        return True
        
    except Exception as e:
        print(f"❌ 执行引擎测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False

def test_simulated_trading():
    """测试模拟交易引擎"""
    print("\n" + "=" * 60)
    print("测试 4: 模拟交易引擎")
    print("=" * 60)
    
    try:
        from src.trading.execution import SimulatedTradingEngine
        from src.trading.order import OrderType
        
        # 创建模拟交易引擎
        engine = SimulatedTradingEngine(initial_cash=100000)
        print(f"✅ 模拟交易引擎创建成功")
        
        # 更新价格
        engine.update_price("600519", 1800.0)
        engine.update_price("000001", 12.5)
        print(f"✅ 价格更新成功")
        
        # 买入测试
        result = engine.buy("600519", 100, strategy_name="test")
        print(f"✅ 买入测试 - {result['success']}")
        
        result = engine.buy("000001", 200, strategy_name="test")
        print(f"✅ 买入测试 - {result['success']}")
        
        # 更新价格
        engine.update_price("600519", 1850.0)
        engine.update_price("000001", 12.8)
        
        # 组合摘要
        summary = engine.get_portfolio_summary()
        print(f"✅ 组合摘要 - 总值：¥{summary['total_value']:,.2f}, 收益：{summary['total_return']:.2%}")
        
        # 卖出测试
        result = engine.sell("600519", 50, strategy_name="test")
        print(f"✅ 卖出测试 - {result['success']}")
        
        # 最终统计
        stats = engine.get_statistics()
        print(f"✅ 交易统计 - 次数：{stats['executions']['total_executions']}, 手续费：¥{stats['executions']['total_commission']:.2f}")
        
        return True
        
    except Exception as e:
        print(f"❌ 模拟交易引擎测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主函数"""
    setup_logger()
    
    print("\n" + "=" * 60)
    print("  QuantPro 量化系统 - Phase 3 测试")
    print("=" * 60)
    print(f"  测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    results = []
    
    # 运行测试
    results.append(("订单模块", test_order_module()))
    results.append(("交易组合", test_portfolio_module()))
    results.append(("执行引擎", test_execution_engine()))
    results.append(("模拟交易", test_simulated_trading()))
    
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
        print("\n🎉 所有测试通过！Phase 3 功能正常。")
        return 0
    else:
        print(f"\n⚠️  {total - passed} 个测试失败，请检查相关模块。")
        return 1

if __name__ == "__main__":
    sys.exit(main())
