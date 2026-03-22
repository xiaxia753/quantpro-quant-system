"""
QuantPro 量化交易系统 - Phase 4: 风控系统
仓位控制模块

功能：
- 单只股票仓位上限
- 行业仓位上限
- 总仓位控制
- 动态仓位调整（基于波动率）
- 凯利公式仓位计算
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PositionLimits:
    """仓位限制配置"""
    
    def __init__(self,
                 single_stock_limit: float = 0.2,      # 单只股票上限 20%
                 single_industry_limit: float = 0.4,   # 单一行业上限 40%
                 total_position_limit: float = 0.95,   # 总仓位上限 95%
                 min_cash_ratio: float = 0.05,         # 最低现金比例 5%
                 max_positions: int = 20):             # 最大持仓数量
        """
        初始化仓位限制
        
        Args:
            single_stock_limit: 单只股票占组合价值上限
            single_industry_limit: 单一行业占组合价值上限
            total_position_limit: 股票总仓位上限
            min_cash_ratio: 最低现金比例
            max_positions: 最大持仓股票数量
        """
        self.single_stock_limit = single_stock_limit
        self.single_industry_limit = single_industry_limit
        self.total_position_limit = total_position_limit
        self.min_cash_ratio = min_cash_ratio
        self.max_positions = max_positions
    
    def check_single_stock(self, position_value: float, portfolio_value: float) -> Tuple[bool, str]:
        """
        检查单只股票仓位
        
        Returns:
            (是否合规，提示信息)
        """
        weight = position_value / portfolio_value if portfolio_value > 0 else 0
        if weight > self.single_stock_limit:
            return False, f"单只股票仓位 {weight:.1%} > 上限 {self.single_stock_limit:.0%}"
        return True, f"单只股票仓位 {weight:.1%} ✓"
    
    def check_industry(self, industry_positions: Dict[str, float], 
                       portfolio_value: float) -> Tuple[bool, List[str]]:
        """
        检查行业仓位
        
        Args:
            industry_positions: 行业市值字典 {industry: value}
            portfolio_value: 组合总价值
        
        Returns:
            (是否合规，警告列表)
        """
        warnings = []
        for industry, value in industry_positions.items():
            weight = value / portfolio_value if portfolio_value > 0 else 0
            if weight > self.single_industry_limit:
                warnings.append(
                    f"行业{industry}仓位 {weight:.1%} > 上限 {self.single_industry_limit:.0%}"
                )
        
        return len(warnings) == 0, warnings
    
    def check_total_position(self, total_position_value: float, 
                             portfolio_value: float,
                             cash: float) -> Tuple[bool, str]:
        """
        检查总仓位
        
        Returns:
            (是否合规，提示信息)
        """
        position_ratio = total_position_value / portfolio_value if portfolio_value > 0 else 0
        cash_ratio = cash / portfolio_value if portfolio_value > 0 else 0
        
        if position_ratio > self.total_position_limit:
            return False, f"总仓位 {position_ratio:.1%} > 上限 {self.total_position_limit:.0%}"
        
        if cash_ratio < self.min_cash_ratio:
            return False, f"现金比例 {cash_ratio:.1%} < 下限 {self.min_cash_ratio:.0%}"
        
        return True, f"总仓位 {position_ratio:.1%}, 现金 {cash_ratio:.1%} ✓"
    
    def check_position_count(self, current_count: int) -> Tuple[bool, str]:
        """
        检查持仓数量
        
        Returns:
            (是否合规，提示信息)
        """
        if current_count >= self.max_positions:
            return False, f"持仓数量 {current_count} >= 上限 {self.max_positions}"
        return True, f"持仓数量 {current_count}/{self.max_positions} ✓"


class PositionSizer:
    """仓位计算器"""
    
    def __init__(self, portfolio_value: float, limits: PositionLimits):
        """
        初始化仓位计算器
        
        Args:
            portfolio_value: 组合总价值
            limits: 仓位限制配置
        """
        self.portfolio_value = portfolio_value
        self.limits = limits
        self.current_positions: Dict[str, Dict] = {}
        self.cash = portfolio_value
    
    def update_portfolio(self, positions: Dict[str, Dict], cash: float):
        """
        更新当前持仓
        
        Args:
            positions: 持仓字典 {code: {'quantity': qty, 'price': price, 'industry': industry}}
            cash: 现金
        """
        self.current_positions = positions
        self.cash = cash
        self.portfolio_value = cash + sum(
            pos['quantity'] * pos['price'] for pos in positions.values()
        )
    
    def calculate_fixed_fraction(self, risk_percent: float = 0.02) -> float:
        """
        固定分数法仓位计算
        
        Args:
            risk_percent: 每笔交易风险占组合比例（如 2%）
        
        Returns:
            建议仓位金额
        """
        return self.portfolio_value * risk_percent
    
    def calculate_kelly(self, win_rate: float, win_loss_ratio: float) -> float:
        """
        凯利公式仓位计算
        
        f* = (p × b - q) / b
        
        其中:
        - p = 胜率
        - q = 败率 = 1 - p
        - b = 盈亏比 = 平均盈利 / 平均亏损
        
        Args:
            win_rate: 胜率 (0-1)
            win_loss_ratio: 盈亏比
        
        Returns:
            凯利最优仓位比例
        """
        p = win_rate
        q = 1 - win_rate
        b = win_loss_ratio
        
        if b <= 0:
            return 0.0
        
        kelly_fraction = (p * b - q) / b
        
        # 通常使用半凯利或四分之一凯利以降低风险
        half_kelly = kelly_fraction / 2
        
        # 限制在合理范围内
        return max(0.0, min(half_kelly, self.limits.single_stock_limit))
    
    def calculate_volatility_adjusted(self, 
                                      stock_volatility: float,
                                      target_volatility: float = 0.2) -> float:
        """
        波动率调整仓位
        
        高波动股票降低仓位，低波动股票增加仓位
        
        Args:
            stock_volatility: 股票年化波动率
            target_volatility: 目标组合波动率
        
        Returns:
            建议仓位比例
        """
        if stock_volatility <= 0:
            return 0.0
        
        # 基于波动率倒数分配仓位
        volatility_ratio = target_volatility / stock_volatility
        
        # 限制在合理范围内
        position_ratio = min(volatility_ratio, self.limits.single_stock_limit)
        
        return max(0.01, position_ratio)  # 至少 1%
    
    def calculate_affordable_quantity(self,
                                      stock_code: str,
                                      current_price: float,
                                      target_position_value: float) -> int:
        """
        计算可买入数量
        
        Args:
            stock_code: 股票代码
            current_price: 当前价格
            target_position_value: 目标仓位金额
        
        Returns:
            建议买入数量（100 股的整数倍）
        """
        # 检查是否已有持仓
        existing_quantity = 0
        if stock_code in self.current_positions:
            existing_quantity = self.current_positions[stock_code]['quantity']
        
        # 计算目标数量
        target_quantity = int(target_position_value / current_price / 100) * 100
        
        # 减去已有持仓
        new_quantity = max(0, target_quantity - existing_quantity)
        
        return new_quantity
    
    def check_buy_order(self,
                       stock_code: str,
                       quantity: int,
                       price: float,
                       industry: Optional[str] = None) -> Tuple[bool, List[str]]:
        """
        检查买入订单是否符合仓位限制
        
        Args:
            stock_code: 股票代码
            quantity: 买入数量
            price: 买入价格
            industry: 所属行业
        
        Returns:
            (是否合规，警告/错误列表)
        """
        messages = []
        order_value = quantity * price
        
        # 1. 检查持仓数量限制
        valid, msg = self.limits.check_position_count(len(self.current_positions))
        if not valid:
            messages.append(f"❌ {msg}")
            return False, messages
        
        # 2. 计算买入后仓位
        new_cash = self.cash - order_value
        if new_cash < 0:
            messages.append(f"❌ 资金不足：需要¥{order_value:,.0f}, 可用¥{self.cash:,.0f}")
            return False, messages
        
        # 3. 计算买入后各仓位
        new_positions = self.current_positions.copy()
        if stock_code in new_positions:
            new_positions[stock_code]['quantity'] += quantity
            new_positions[stock_code]['price'] = price  # 简化：假设全部以新价格买入
        else:
            new_positions[stock_code] = {
                'quantity': quantity,
                'price': price,
                'industry': industry
            }
        
        new_portfolio_value = new_cash + sum(
            pos['quantity'] * pos['price'] for pos in new_positions.values()
        )
        
        # 4. 检查单只股票仓位
        new_stock_value = new_positions[stock_code]['quantity'] * new_positions[stock_code]['price']
        valid, msg = self.limits.check_single_stock(new_stock_value, new_portfolio_value)
        if not valid:
            messages.append(f"❌ {msg}")
        
        # 5. 检查行业仓位
        if industry:
            industry_value = sum(
                pos['quantity'] * pos['price']
                for pos in new_positions.values()
                if pos.get('industry') == industry
            )
            industry_positions = {industry: industry_value}
            valid, warnings = self.limits.check_industry(industry_positions, new_portfolio_value)
            if not valid:
                messages.extend([f"⚠️ {w}" for w in warnings])
        
        # 6. 检查总仓位
        total_position_value = sum(
            pos['quantity'] * pos['price'] for pos in new_positions.values()
        )
        valid, msg = self.limits.check_total_position(total_position_value, 
                                                       new_portfolio_value, 
                                                       new_cash)
        if not valid:
            messages.append(f"❌ {msg}")
        
        is_valid = len([m for m in messages if m.startswith('❌')]) == 0
        return is_valid, messages
    
    def get_available_cash(self) -> float:
        """获取可用现金"""
        return self.cash
    
    def get_position_ratio(self) -> float:
        """获取当前仓位比例"""
        position_value = sum(
            pos['quantity'] * pos['price'] for pos in self.current_positions.values()
        )
        return position_value / self.portfolio_value if self.portfolio_value > 0 else 0
    
    def get_summary(self) -> Dict:
        """获取仓位汇总"""
        position_value = sum(
            pos['quantity'] * pos['price'] for pos in self.current_positions.values()
        )
        
        # 行业分布
        industry_breakdown = {}
        for code, pos in self.current_positions.items():
            industry = pos.get('industry', '未知')
            value = pos['quantity'] * pos['price']
            if industry not in industry_breakdown:
                industry_breakdown[industry] = 0
            industry_breakdown[industry] += value
        
        return {
            'portfolio_value': self.portfolio_value,
            'position_value': position_value,
            'cash': self.cash,
            'position_ratio': position_value / self.portfolio_value if self.portfolio_value > 0 else 0,
            'cash_ratio': self.cash / self.portfolio_value if self.portfolio_value > 0 else 0,
            'num_positions': len(self.current_positions),
            'industry_breakdown': industry_breakdown
        }


class DynamicPositionAdjuster:
    """动态仓位调整器"""
    
    def __init__(self, base_volatility: float = 0.25):
        """
        初始化动态仓位调整器
        
        Args:
            base_volatility: 基准波动率
        """
        self.base_volatility = base_volatility
    
    def adjust_by_volatility(self, 
                            current_volatility: float,
                            base_position: float) -> float:
        """
        根据波动率调整仓位
        
        Args:
            current_volatility: 当前波动率
            base_position: 基础仓位
        
        Returns:
            调整后的仓位
        """
        if current_volatility <= 0:
            return base_position
        
        # 波动率越高，仓位越低
        adjustment_factor = self.base_volatility / current_volatility
        
        # 限制调整幅度在 0.5-2 倍之间
        adjustment_factor = max(0.5, min(2.0, adjustment_factor))
        
        return base_position * adjustment_factor
    
    def adjust_by_drawdown(self,
                          current_drawdown: float,
                          base_position: float,
                          drawdown_thresholds: List[Tuple[float, float]] = None) -> float:
        """
        根据回撤调整仓位
        
        Args:
            current_drawdown: 当前回撤
            base_position: 基础仓位
            drawdown_thresholds: 回撤阈值列表 [(回撤，仓位系数), ...]
        
        Returns:
            调整后的仓位
        """
        if drawdown_thresholds is None:
            # 默认：回撤越大，仓位越低
            drawdown_thresholds = [
                (0.05, 1.0),   # 回撤<5%, 100% 仓位
                (0.10, 0.8),   # 回撤 5-10%, 80% 仓位
                (0.15, 0.6),   # 回撤 10-15%, 60% 仓位
                (0.20, 0.4),   # 回撤 15-20%, 40% 仓位
                (0.30, 0.2),   # 回撤 20-30%, 20% 仓位
            ]
        
        # 找到对应的仓位系数
        position_factor = 0.2  # 默认最低
        for threshold, factor in sorted(drawdown_thresholds, key=lambda x: x[0]):
            if current_drawdown <= threshold:
                position_factor = factor
                break
        
        return base_position * position_factor
    
    def adjust_by_market_trend(self,
                               trend_signal: int,
                               base_position: float) -> float:
        """
        根据市场趋势调整仓位
        
        Args:
            trend_signal: 趋势信号 (1=看涨，0=中性，-1=看跌)
            base_position: 基础仓位
        
        Returns:
            调整后的仓位
        """
        if trend_signal == 1:
            # 看涨：增加仓位
            return min(base_position * 1.2, 1.0)
        elif trend_signal == -1:
            # 看跌：降低仓位
            return base_position * 0.5
        else:
            # 中性：保持
            return base_position


if __name__ == '__main__':
    # 测试
    print("=" * 60)
    print("仓位控制模块测试")
    print("=" * 60)
    
    print("\n1. 仓位限制配置")
    limits = PositionLimits(
        single_stock_limit=0.2,
        single_industry_limit=0.4,
        total_position_limit=0.95,
        min_cash_ratio=0.05,
        max_positions=20
    )
    print(f"   单只股票上限：{limits.single_stock_limit:.0%}")
    print(f"   单一行业上限：{limits.single_industry_limit:.0%}")
    print(f"   总仓位上限：{limits.total_position_limit:.0%}")
    
    print("\n2. 仓位计算器初始化")
    portfolio_value = 100000
    sizer = PositionSizer(portfolio_value, limits)
    
    # 模拟现有持仓
    existing_positions = {
        '600519': {'quantity': 100, 'price': 1800, 'industry': '食品饮料'},
        '000001': {'quantity': 1000, 'price': 15, 'industry': '银行'}
    }
    sizer.update_portfolio(existing_positions, cash=70000)
    
    summary = sizer.get_summary()
    print(f"   组合总值：¥{summary['portfolio_value']:,.0f}")
    print(f"   持仓市值：¥{summary['position_value']:,.0f}")
    print(f"   现金：¥{summary['cash']:,.0f}")
    print(f"   仓位：{summary['position_ratio']:.1%}")
    print(f"   行业分布：{summary['industry_breakdown']}")
    
    print("\n3. 固定分数法仓位计算")
    position = sizer.calculate_fixed_fraction(0.02)
    print(f"   风险 2% -> 建议仓位：¥{position:,.0f}")
    
    print("\n4. 凯利公式仓位计算")
    kelly = sizer.calculate_kelly(win_rate=0.55, win_loss_ratio=2.0)
    print(f"   胜率 55%, 盈亏比 2:1 -> 凯利仓位：{kelly:.1%}")
    
    print("\n5. 波动率调整仓位")
    vol_position = sizer.calculate_volatility_adjusted(stock_volatility=0.35)
    print(f"   波动率 35% -> 建议仓位：{vol_position:.1%}")
    
    print("\n6. 买入订单检查")
    valid, messages = sizer.check_buy_order(
        stock_code='600519',
        quantity=50,
        price=1800,
        industry='食品饮料'
    )
    print(f"   买入 600519 50 股 @ 1800")
    print(f"   结果：{'✅ 合规' if valid else '❌ 不合规'}")
    for msg in messages:
        print(f"   {msg}")
    
    print("\n7. 动态仓位调整")
    adjuster = DynamicPositionAdjuster(base_volatility=0.25)
    
    # 波动率调整
    current_vol = 0.35
    base_pos = 0.2
    adjusted = adjuster.adjust_by_volatility(current_vol, base_pos)
    print(f"   波动率调整：{current_vol:.0%} -> 仓位 {base_pos:.0%} → {adjusted:.0%}")
    
    # 回撤调整
    current_dd = 0.12
    adjusted = adjuster.adjust_by_drawdown(current_dd, base_pos)
    print(f"   回撤调整：{current_dd:.0%} -> 仓位 {base_pos:.0%} → {adjusted:.0%}")
    
    # 趋势调整
    for trend in [1, 0, -1]:
        adjusted = adjuster.adjust_by_market_trend(trend, base_pos)
        trend_name = {1: '看涨', 0: '中性', -1: '看跌'}[trend]
        print(f"   趋势调整：{trend_name} -> 仓位 {base_pos:.0%} → {adjusted:.0%}")
    
    print("\n✅ 仓位控制模块测试完成")
