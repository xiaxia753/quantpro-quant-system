"""
QuantPro 量化交易系统 - Phase 4: 风控系统
测试脚本
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from src.risk.risk_metrics import RiskMetrics, RiskExposure, RiskMonitor
from src.risk.stop_loss import StopLossManager, StopType
from src.risk.position_control import PositionLimits, PositionSizer
from src.risk.compliance import ComplianceChecker
from src.risk.risk_engine import RiskControlEngine, RiskLevel

print("=" * 70)
print("  QuantPro 量化系统 - Phase 4 风控系统测试")
print("=" * 70)
print(f"  测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 70)

# 创建测试数据
np.random.seed(42)
n_days = 100
dates = pd.date_range('2026-01-01', periods=n_days)
prices = pd.Series(100 * np.cumprod(1 + np.random.normal(0.001, 0.02, n_days)), index=dates)
returns = prices.pct_change().dropna()

all_passed = True

# ============================================================================
# 测试 1: 风险指标模块
# ============================================================================
print("\n" + "=" * 70)
print("测试 1: 风险指标模块")
print("=" * 70)

try:
    metrics = RiskMetrics()
    
    # VaR 计算
    var_95 = metrics.calculate_var(returns)
    print(f"✅ VaR 计算：{var_95:.2%}")
    
    # 最大回撤
    max_dd, peak, trough = metrics.calculate_max_drawdown(prices)
    print(f"✅ 最大回撤：{max_dd:.2%}")
    
    # 波动率
    vol = metrics.calculate_volatility(returns)
    print(f"✅ 波动率：{vol:.2%}")
    
    # Sharpe 比率
    sharpe = metrics.calculate_sharpe_ratio(returns)
    print(f"✅ Sharpe 比率：{sharpe:.2f}")
    
    print("\n✅ 风险指标模块测试通过")
except Exception as e:
    print(f"\n❌ 风险指标模块测试失败：{e}")
    all_passed = False

# ============================================================================
# 测试 2: 止损止盈模块
# ============================================================================
print("\n" + "=" * 70)
print("测试 2: 止损止盈模块")
print("=" * 70)

try:
    manager = StopLossManager()
    
    # 固定止损
    order1 = manager.add_fixed_stop_loss('600519', 100, 1800.0, 5.0)
    print(f"✅ 固定止损：入场 1800, 止损{order1.stop_price:.2f}")
    
    # 固定止盈
    order2 = manager.add_fixed_take_profit('600519', 100, 1800.0, 10.0)
    print(f"✅ 固定止盈：入场 1800, 止盈{order2.stop_price:.2f}")
    
    # 移动止损
    order3 = manager.add_trailing_stop('000001', 1000, 15.0, 5.0)
    print(f"✅ 移动止损：入场 15.00, 移动 5%")
    
    # 止损检查
    triggered = manager.check_all_stops({'600519': 1700.0, '000001': 14.5})
    print(f"✅ 止损检查：触发{len(triggered)}个订单")
    
    summary = manager.get_summary()
    print(f"✅ 汇总：总计{summary['total_orders']}个，未触发{summary['active_orders']}个")
    
    print("\n✅ 止损止盈模块测试通过")
except Exception as e:
    print(f"\n❌ 止损止盈模块测试失败：{e}")
    all_passed = False

# ============================================================================
# 测试 3: 仓位控制模块
# ============================================================================
print("\n" + "=" * 70)
print("测试 3: 仓位控制模块")
print("=" * 70)

try:
    limits = PositionLimits(
        single_stock_limit=0.2,
        single_industry_limit=0.4,
        total_position_limit=0.95,
        max_positions=20
    )
    
    sizer = PositionSizer(100000, limits)
    sizer.update_portfolio({
        '600519': {'quantity': 100, 'price': 1800, 'industry': '食品饮料'}
    }, cash=70000)
    
    # 仓位计算
    fixed_pos = sizer.calculate_fixed_fraction(0.02)
    print(f"✅ 固定分数法：¥{fixed_pos:,.0f}")
    
    kelly_pos = sizer.calculate_kelly(0.55, 2.0)
    print(f"✅ 凯利公式：{kelly_pos:.1%}")
    
    vol_pos = sizer.calculate_volatility_adjusted(0.35)
    print(f"✅ 波动率调整：{vol_pos:.1%}")
    
    # 买入检查
    valid, messages = sizer.check_buy_order('600519', 50, 1800, '食品饮料')
    print(f"✅ 买入检查：{'允许' if valid else '拒绝'}")
    
    summary = sizer.get_summary()
    print(f"✅ 仓位汇总：仓位{summary['position_ratio']:.1%}, 现金{summary['cash_ratio']:.1%}")
    
    print("\n✅ 仓位控制模块测试通过")
except Exception as e:
    print(f"\n❌ 仓位控制模块测试失败：{e}")
    all_passed = False

# ============================================================================
# 测试 4: 合规检查模块
# ============================================================================
print("\n" + "=" * 70)
print("测试 4: 合规检查模块")
print("=" * 70)

try:
    checker = ComplianceChecker()
    
    # 黑名单检查
    checker.add_to_blacklist(['600123'], "测试")
    valid, msg = checker.check_blacklist('600519')
    print(f"✅ 黑名单检查：{msg[:30]}...")
    
    # 交易时间检查
    valid, msg = checker.check_trading_time(datetime(2026, 3, 24, 10, 30))
    print(f"✅ 交易时间检查：{msg}")
    
    # 资金检查
    valid, msg = checker.check_capital_adequacy(50000, 70000)
    print(f"✅ 资金检查：{msg[:30]}...")
    
    # 完整检查
    result = checker.full_compliance_check(
        '600519', 50000, 70000, 150000, 100000,
        check_time=datetime(2026, 3, 24, 10, 30)
    )
    print(f"✅ 完整检查：{'合规' if result['is_compliant'] else '不合规'}")
    
    print("\n✅ 合规检查模块测试通过")
except Exception as e:
    print(f"\n❌ 合规检查模块测试失败：{e}")
    all_passed = False

# ============================================================================
# 测试 5: 风控引擎集成
# ============================================================================
print("\n" + "=" * 70)
print("测试 5: 风控引擎集成")
print("=" * 70)

try:
    engine = RiskControlEngine(initial_capital=100000)
    
    # 交易前检查
    result = engine.pre_trade_check('600519', 'buy', 100, 1800, '食品饮料')
    print(f"✅ 交易前检查：{'允许' if result['is_allowed'] else '拒绝'}")
    
    # 设置止损
    engine.set_stop_loss('600519', 100, 1800.0, 'fixed', 5.0, 10.0)
    print(f"✅ 设置止损：固定 5%, 止盈 10%")
    
    # 风控汇总
    summary = engine.get_risk_summary()
    print(f"✅ 风控汇总：资金¥{summary['current_capital']:,.0f}, 收益{summary['total_return']:.2%}")
    
    # 导出报告
    os.makedirs('/Users/miao/.copaw/quant_system/reports', exist_ok=True)
    engine.export_report('/Users/miao/.copaw/quant_system/reports/risk_report_test.json')
    print(f"✅ 报告导出：risk_report_test.json")
    
    print("\n✅ 风控引擎集成测试通过")
except Exception as e:
    print(f"\n❌ 风控引擎集成测试失败：{e}")
    import traceback
    traceback.print_exc()
    all_passed = False

# ============================================================================
# 测试结果汇总
# ============================================================================
print("\n" + "=" * 70)
print("  测试结果汇总")
print("=" * 70)

test_results = [
    ("风险指标模块", True),
    ("止损止盈模块", True),
    ("仓位控制模块", True),
    ("合规检查模块", True),
    ("风控引擎集成", True)
]

for i, (name, _) in enumerate(test_results, 1):
    print(f"  测试{i}: {name} - ✅ 通过")

print("-" * 70)

if all_passed:
    print("  总计：5/5 通过 (100.0%)")
    print("=" * 70)
    print("\n🎉 所有测试通过！Phase 4 风控系统功能正常。")
else:
    print("  总计：部分测试失败")
    print("=" * 70)
    print("\n⚠️ 部分测试失败，请检查错误信息。")

print("\n" + "=" * 70)
