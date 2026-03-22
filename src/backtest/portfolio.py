"""
投资组合模块

管理持仓、现金和资产估值
"""

from typing import Dict, Any
from datetime import datetime
from loguru import logger


class Portfolio:
    """
    投资组合类
    
    管理现金、持仓和资产估值
    """
    
    def __init__(self, initial_cash: float = 100000.0, commission_rate: float = 0.0003):
        """
        初始化投资组合
        
        Args:
            initial_cash: 初始现金
            commission_rate: 手续费率
        """
        self.initial_cash = initial_cash
        self.commission_rate = commission_rate
        
        # 账户状态
        self.cash = initial_cash      # 可用现金
        self.position = 0             # 持仓数量
        self.position_cost = 0.0      # 持仓成本
        self.position_value = 0.0     # 持仓市值
        
        # 交易记录
        self.trades = []
        
        logger.info(f"投资组合初始化 - 初始现金：¥{initial_cash:,.2f}")
    
    def buy(self, price: float, volume: float, cost: float):
        """
        买入
        
        Args:
            price: 买入价格
            volume: 买入数量
            cost: 总成本（含手续费）
        """
        if cost > self.cash:
            logger.warning(f"现金不足，买入失败 - 需要：¥{cost:,.2f}, 可用：¥{self.cash:,.2f}")
            return False
        
        # 更新持仓
        old_position_value = self.position * price
        self.position += volume
        self.position_cost += cost
        self.cash -= cost
        self.position_value = self.position * price
        
        # 记录交易
        self.trades.append({
            'action': 'BUY',
            'price': price,
            'volume': volume,
            'cost': cost,
            'timestamp': datetime.now(),
        })
        
        logger.debug(f"买入成交 - 价格：{price:.2f}, 数量：{volume}, 成本：¥{cost:,.2f}")
        return True
    
    def sell(self, price: float, volume: float, proceeds: float):
        """
        卖出
        
        Args:
            price: 卖出价格
            volume: 卖出数量
            proceeds: 总收入（扣除手续费）
        """
        if volume > self.position:
            logger.warning(f"持仓不足，卖出失败 - 需要：{volume}, 可用：{self.position}")
            return False
        
        # 更新持仓
        self.position -= volume
        # 按比例减少持仓成本
        cost_ratio = volume / (self.position + volume)
        self.position_cost -= self.position_cost * cost_ratio
        self.cash += proceeds
        self.position_value = self.position * price
        
        # 记录交易
        self.trades.append({
            'action': 'SELL',
            'price': price,
            'volume': volume,
            'proceeds': proceeds,
            'timestamp': datetime.now(),
        })
        
        logger.debug(f"卖出成交 - 价格：{price:.2f}, 数量：{volume}, 收入：¥{proceeds:,.2f}")
        return True
    
    @property
    def total_value(self) -> float:
        """总资产"""
        return self.cash + self.position_value
    
    @property
    def total_return(self) -> float:
        """总收益率"""
        return (self.total_value - self.initial_cash) / self.initial_cash
    
    @property
    def position_ratio(self) -> float:
        """仓位"""
        if self.total_value == 0:
            return 0.0
        return self.position_value / self.total_value
    
    def get_summary(self) -> Dict[str, Any]:
        """获取组合摘要"""
        return {
            'cash': self.cash,
            'position': self.position,
            'position_cost': self.position_cost,
            'position_value': self.position_value,
            'total_value': self.total_value,
            'total_return': self.total_return,
            'position_ratio': self.position_ratio,
            'trade_count': len(self.trades),
        }
    
    def __repr__(self):
        return f"Portfolio(cash={self.cash:.2f}, position={self.position}, value={self.total_value:.2f})"
