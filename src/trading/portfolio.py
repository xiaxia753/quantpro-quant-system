"""
交易组合模块

管理实盘/模拟盘的持仓和资金
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
from dataclasses import dataclass, field
from loguru import logger


@dataclass
class Position:
    """持仓信息"""
    symbol: str
    quantity: float = 0.0
    avg_price: float = 0.0
    current_price: float = 0.0
    
    @property
    def market_value(self) -> float:
        """市值"""
        return self.quantity * self.current_price
    
    @property
    def cost_basis(self) -> float:
        """成本"""
        return self.quantity * self.avg_price
    
    @property
    def unrealized_pnl(self) -> float:
        """浮动盈亏"""
        return (self.current_price - self.avg_price) * self.quantity
    
    @property
    def unrealized_pnl_pct(self) -> float:
        """浮动盈亏比例"""
        if self.avg_price == 0:
            return 0.0
        return (self.current_price - self.avg_price) / self.avg_price
    
    def update_price(self, price: float):
        """更新当前价格"""
        self.current_price = price
    
    def add(self, quantity: float, price: float):
        """增加持仓"""
        if quantity > 0:
            # 买入：更新平均成本
            total_cost = self.cost_basis + quantity * price
            self.quantity += quantity
            self.avg_price = total_cost / self.quantity if self.quantity > 0 else 0
        else:
            # 卖出：减少数量
            self.quantity += quantity  # quantity 为负数
            if self.quantity <= 0:
                self.avg_price = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'symbol': self.symbol,
            'quantity': self.quantity,
            'avg_price': self.avg_price,
            'current_price': self.current_price,
            'market_value': self.market_value,
            'cost_basis': self.cost_basis,
            'unrealized_pnl': self.unrealized_pnl,
            'unrealized_pnl_pct': self.unrealized_pnl_pct,
        }


class TradingPortfolio:
    """
    交易组合类
    
    管理实盘/模拟盘的资金和持仓
    """
    
    def __init__(self, initial_cash: float = 100000.0,
                 commission_rate: float = 0.0003,
                 slippage: float = 0.001):
        """
        初始化交易组合
        
        Args:
            initial_cash: 初始资金
            commission_rate: 手续费率
            slippage: 滑点
        """
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.commission_rate = commission_rate
        self.slippage = slippage
        
        # 持仓
        self.positions: Dict[str, Position] = {}
        
        # 交易记录
        self.trades: List[Dict] = []
        
        # 组合历史
        self.equity_curve: List[Dict] = []
        
        logger.info(f"交易组合初始化 - 初始资金：¥{initial_cash:,.2f}")
    
    def get_position(self, symbol: str) -> Optional[Position]:
        """获取持仓"""
        return self.positions.get(symbol)
    
    def get_positions(self) -> List[Position]:
        """获取所有持仓"""
        return list(self.positions.values())
    
    def get_active_positions(self) -> List[Position]:
        """获取活跃持仓"""
        return [p for p in self.positions.values() if p.quantity > 0]
    
    def update_price(self, symbol: str, price: float):
        """
        更新股票价格
        
        Args:
            symbol: 股票代码
            price: 最新价格
        """
        if symbol in self.positions:
            self.positions[symbol].update_price(price)
    
    def buy(self, symbol: str, quantity: float, price: float) -> Dict[str, Any]:
        """
        买入
        
        Args:
            symbol: 股票代码
            quantity: 数量
            price: 价格
            
        Returns:
            成交结果
        """
        # 计算成本（含手续费和滑点）
        cost = quantity * price * (1 + self.commission_rate + self.slippage)
        
        if cost > self.cash:
            return {
                'success': False,
                'reason': 'insufficient_cash',
                'required': cost,
                'available': self.cash
            }
        
        # 更新资金
        self.cash -= cost
        
        # 更新持仓
        if symbol not in self.positions:
            self.positions[symbol] = Position(symbol=symbol, current_price=price)
        self.positions[symbol].add(quantity, price)
        
        # 记录交易
        trade = {
            'time': datetime.now(),
            'symbol': symbol,
            'side': 'buy',
            'quantity': quantity,
            'price': price,
            'cost': cost,
            'commission': quantity * price * self.commission_rate,
        }
        self.trades.append(trade)
        
        logger.debug(f"买入 {symbol} {quantity} 股 @ {price:.2f}, 成本：¥{cost:,.2f}")
        
        return {
            'success': True,
            'symbol': symbol,
            'quantity': quantity,
            'price': price,
            'cost': cost,
        }
    
    def sell(self, symbol: str, quantity: float, price: float) -> Dict[str, Any]:
        """
        卖出
        
        Args:
            symbol: 股票代码
            quantity: 数量
            price: 价格
            
        Returns:
            成交结果
        """
        position = self.get_position(symbol)
        if not position or position.quantity < quantity:
            return {
                'success': False,
                'reason': 'insufficient_position',
                'required': quantity,
                'available': position.quantity if position else 0
            }
        
        # 计算收入（扣除手续费和滑点）
        proceeds = quantity * price * (1 - self.commission_rate - self.slippage)
        
        # 更新资金
        self.cash += proceeds
        
        # 更新持仓
        position.add(-quantity, price)
        
        # 移除空持仓
        if position.quantity <= 0:
            del self.positions[symbol]
        
        # 记录交易
        trade = {
            'time': datetime.now(),
            'symbol': symbol,
            'side': 'sell',
            'quantity': quantity,
            'price': price,
            'proceeds': proceeds,
            'commission': quantity * price * self.commission_rate,
        }
        self.trades.append(trade)
        
        logger.debug(f"卖出 {symbol} {quantity} 股 @ {price:.2f}, 收入：¥{proceeds:,.2f}")
        
        return {
            'success': True,
            'symbol': symbol,
            'quantity': quantity,
            'price': price,
            'proceeds': proceeds,
        }
    
    @property
    def total_market_value(self) -> float:
        """总持仓市值"""
        return sum(p.market_value for p in self.positions.values())
    
    @property
    def total_value(self) -> float:
        """组合总市值"""
        return self.cash + self.total_market_value
    
    @property
    def total_return(self) -> float:
        """总收益率"""
        return (self.total_value - self.initial_cash) / self.initial_cash
    
    @property
    def position_ratio(self) -> float:
        """仓位"""
        if self.total_value == 0:
            return 0.0
        return self.total_market_value / self.total_value
    
    def get_summary(self) -> Dict[str, Any]:
        """获取组合摘要"""
        positions_data = [p.to_dict() for p in self.get_active_positions()]
        
        return {
            'initial_cash': self.initial_cash,
            'cash': self.cash,
            'total_market_value': self.total_market_value,
            'total_value': self.total_value,
            'total_return': self.total_return,
            'position_ratio': self.position_ratio,
            'position_count': len(self.get_active_positions()),
            'trade_count': len(self.trades),
            'positions': positions_data,
        }
    
    def record_equity(self, timestamp: Optional[datetime] = None):
        """记录权益曲线"""
        self.equity_curve.append({
            'time': timestamp or datetime.now(),
            'cash': self.cash,
            'market_value': self.total_market_value,
            'total_value': self.total_value,
        })
    
    def get_trade_history(self) -> List[Dict]:
        """获取交易历史"""
        return self.trades
    
    def get_trade_statistics(self) -> Dict[str, Any]:
        """获取交易统计"""
        if not self.trades:
            return {}
        
        buy_trades = [t for t in self.trades if t['side'] == 'buy']
        sell_trades = [t for t in self.trades if t['side'] == 'sell']
        
        total_commission = sum(t.get('commission', 0) for t in self.trades)
        
        return {
            'total_trades': len(self.trades),
            'buy_count': len(buy_trades),
            'sell_count': len(sell_trades),
            'total_commission': total_commission,
        }
    
    def __repr__(self):
        return f"TradingPortfolio(cash={self.cash:.2f}, value={self.total_value:.2f}, return={self.total_return:.2%})"


if __name__ == "__main__":
    # 测试代码
    print("=== 交易组合测试 ===\n")
    
    # 创建组合
    portfolio = TradingPortfolio(initial_cash=100000)
    
    # 买入测试
    print("买入测试:")
    result = portfolio.buy("600519", 100, 1800.0)
    print(f"  结果：{result}")
    
    result = portfolio.buy("000001", 200, 12.5)
    print(f"  结果：{result}")
    
    # 更新价格
    portfolio.update_price("600519", 1850.0)
    portfolio.update_price("000001", 12.8)
    
    # 组合摘要
    print("\n组合摘要:")
    summary = portfolio.get_summary()
    print(f"  现金：¥{summary['cash']:,.2f}")
    print(f"  市值：¥{summary['total_market_value']:,.2f}")
    print(f"  总值：¥{summary['total_value']:,.2f}")
    print(f"  收益：{summary['total_return']:.2%}")
    print(f"  仓位：{summary['position_ratio']:.1%}")
    
    # 持仓详情
    print("\n持仓详情:")
    for pos in portfolio.get_active_positions():
        print(f"  {pos.symbol}: {pos.quantity} 股，盈亏：{pos.unrealized_pnl:.2f} ({pos.unrealized_pnl_pct:.2%})")
    
    # 卖出测试
    print("\n卖出测试:")
    result = portfolio.sell("600519", 50, 1850.0)
    print(f"  结果：{result}")
    
    # 最终摘要
    print("\n最终摘要:")
    print(portfolio)
