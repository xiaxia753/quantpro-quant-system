"""
QuantPro 量化交易系统 - Phase 4: 风控系统
止损止盈模块

功能：
- 固定止损/止盈
- 移动止损（追踪止损）
- 条件止盈
- 时间止损
- 止损止盈订单管理
"""

import pandas as pd
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StopType(Enum):
    """止损止盈类型"""
    FIXED_STOP_LOSS = "fixed_stop_loss"      # 固定止损
    FIXED_TAKE_PROFIT = "fixed_take_profit"  # 固定止盈
    TRAILING_STOP = "trailing_stop"          # 移动止损
    CONDITIONAL_STOP = "conditional_stop"    # 条件止损
    TIME_STOP = "time_stop"                  # 时间止损


class StopOrder:
    """止损止盈订单"""
    
    def __init__(self, 
                 stock_code: str,
                 position_quantity: int,
                 stop_type: StopType,
                 trigger_price: float,
                 stop_price: float,
                 created_at: datetime,
                 entry_price: float,
                 trailing_percent: Optional[float] = None,
                 target_days: Optional[int] = None):
        """
        初始化止损止盈订单
        
        Args:
            stock_code: 股票代码
            position_quantity: 持仓数量
            stop_type: 止损类型
            trigger_price: 触发价格
            stop_price: 止损价格
            created_at: 创建时间
            entry_price: 入场价格
            trailing_percent: 移动止损百分比（仅移动止损）
            target_days: 目标持仓天数（仅时间止损）
        """
        self.stock_code = stock_code
        self.position_quantity = position_quantity
        self.stop_type = stop_type
        self.trigger_price = trigger_price
        self.stop_price = stop_price
        self.created_at = created_at
        self.entry_price = entry_price
        self.trailing_percent = trailing_percent
        self.target_days = target_days
        self.is_triggered = False
        self.triggered_at: Optional[datetime] = None
        self.triggered_price: Optional[float] = None
        
        # 移动止损专用
        self.highest_price = entry_price
        self.current_stop_price = stop_price
    
    def update_trailing_stop(self, current_price: float) -> bool:
        """
        更新移动止损价格
        
        Args:
            current_price: 当前价格
        
        Returns:
            是否触发止损
        """
        if self.stop_type != StopType.TRAILING_STOP:
            return False
        
        # 更新最高价
        if current_price > self.highest_price:
            self.highest_price = current_price
            # 重新计算止损价
            new_stop_price = self.highest_price * (1 - self.trailing_percent / 100)
            # 止损价只上移不下移
            if new_stop_price > self.current_stop_price:
                self.current_stop_price = new_stop_price
                logger.info(f"移动止损上移：{self.stock_code} 止损价 {self.current_stop_price:.2f}")
        
        # 检查是否触发
        if current_price <= self.current_stop_price:
            self.is_triggered = True
            self.triggered_at = datetime.now()
            self.triggered_price = current_price
            return True
        
        return False
    
    def check_fixed_stop(self, current_price: float) -> bool:
        """
        检查固定止损/止盈
        
        Args:
            current_price: 当前价格
        
        Returns:
            是否触发
        """
        if self.stop_type in [StopType.FIXED_STOP_LOSS, StopType.FIXED_TAKE_PROFIT]:
            if self.stop_type == StopType.FIXED_STOP_LOSS:
                # 止损：价格跌破止损价
                if current_price <= self.stop_price:
                    self.is_triggered = True
                    self.triggered_at = datetime.now()
                    self.triggered_price = current_price
                    return True
            elif self.stop_type == StopType.FIXED_TAKE_PROFIT:
                # 止盈：价格突破止盈价
                if current_price >= self.stop_price:
                    self.is_triggered = True
                    self.triggered_at = datetime.now()
                    self.triggered_price = current_price
                    return True
        
        return False
    
    def check_time_stop(self, current_date: datetime) -> bool:
        """
        检查时间止损
        
        Args:
            current_date: 当前日期
        
        Returns:
            是否触发
        """
        if self.stop_type != StopType.TIME_STOP:
            return False
        
        holding_days = (current_date - self.created_at).days
        if holding_days >= self.target_days:
            self.is_triggered = True
            self.triggered_at = current_date
            logger.info(f"时间止损触发：{self.stock_code} 持仓{holding_days}天")
            return True
        
        return False
    
    def get_info(self) -> Dict:
        """获取订单信息"""
        return {
            'stock_code': self.stock_code,
            'stop_type': self.stop_type.value,
            'position': self.position_quantity,
            'entry_price': self.entry_price,
            'stop_price': self.stop_price,
            'current_stop_price': self.current_stop_price if self.stop_type == StopType.TRAILING_STOP else None,
            'is_triggered': self.is_triggered,
            'created_at': self.created_at.strftime('%Y-%m-%d') if self.created_at else None,
            'triggered_at': self.triggered_at.strftime('%Y-%m-%d') if self.triggered_at else None,
            'triggered_price': self.triggered_price
        }


class StopLossManager:
    """止损止盈管理器"""
    
    def __init__(self):
        self.stop_orders: Dict[str, List[StopOrder]] = {}
    
    def add_fixed_stop_loss(self, 
                           stock_code: str,
                           position_quantity: int,
                           entry_price: float,
                           stop_loss_percent: float) -> StopOrder:
        """
        添加固定止损
        
        Args:
            stock_code: 股票代码
            position_quantity: 持仓数量
            entry_price: 入场价格
            stop_loss_percent: 止损百分比（如 5 表示 5%）
        
        Returns:
            止损订单
        """
        stop_price = entry_price * (1 - stop_loss_percent / 100)
        order = StopOrder(
            stock_code=stock_code,
            position_quantity=position_quantity,
            stop_type=StopType.FIXED_STOP_LOSS,
            trigger_price=stop_price,
            stop_price=stop_price,
            created_at=datetime.now(),
            entry_price=entry_price
        )
        
        if stock_code not in self.stop_orders:
            self.stop_orders[stock_code] = []
        self.stop_orders[stock_code].append(order)
        
        logger.info(f"添加固定止损：{stock_code} 入场{entry_price:.2f} 止损{stop_price:.2f} (-{stop_loss_percent}%)")
        return order
    
    def add_fixed_take_profit(self,
                             stock_code: str,
                             position_quantity: int,
                             entry_price: float,
                             take_profit_percent: float) -> StopOrder:
        """
        添加固定止盈
        
        Args:
            stock_code: 股票代码
            position_quantity: 持仓数量
            entry_price: 入场价格
            take_profit_percent: 止盈百分比
        
        Returns:
            止盈订单
        """
        stop_price = entry_price * (1 + take_profit_percent / 100)
        order = StopOrder(
            stock_code=stock_code,
            position_quantity=position_quantity,
            stop_type=StopType.FIXED_TAKE_PROFIT,
            trigger_price=stop_price,
            stop_price=stop_price,
            created_at=datetime.now(),
            entry_price=entry_price
        )
        
        if stock_code not in self.stop_orders:
            self.stop_orders[stock_code] = []
        self.stop_orders[stock_code].append(order)
        
        logger.info(f"添加固定止盈：{stock_code} 入场{entry_price:.2f} 止盈{stop_price:.2f} (+{take_profit_percent}%)")
        return order
    
    def add_trailing_stop(self,
                         stock_code: str,
                         position_quantity: int,
                         entry_price: float,
                         trailing_percent: float,
                         initial_stop_percent: Optional[float] = None) -> StopOrder:
        """
        添加移动止损
        
        Args:
            stock_code: 股票代码
            position_quantity: 持仓数量
            entry_price: 入场价格
            trailing_percent: 移动止损百分比
            initial_stop_percent: 初始止损百分比（可选）
        
        Returns:
            止损订单
        """
        # 初始止损价
        if initial_stop_percent:
            stop_price = entry_price * (1 - initial_stop_percent / 100)
        else:
            stop_price = entry_price * (1 - trailing_percent / 100)
        
        order = StopOrder(
            stock_code=stock_code,
            position_quantity=position_quantity,
            stop_type=StopType.TRAILING_STOP,
            trigger_price=stop_price,
            stop_price=stop_price,
            created_at=datetime.now(),
            entry_price=entry_price,
            trailing_percent=trailing_percent
        )
        
        if stock_code not in self.stop_orders:
            self.stop_orders[stock_code] = []
        self.stop_orders[stock_code].append(order)
        
        logger.info(f"添加移动止损：{stock_code} 入场{entry_price:.2f} 移动止损{trailing_percent}%")
        return order
    
    def add_time_stop(self,
                     stock_code: str,
                     position_quantity: int,
                     entry_price: float,
                     target_days: int,
                     stop_loss_percent: float) -> StopOrder:
        """
        添加时间止损
        
        Args:
            stock_code: 股票代码
            position_quantity: 持仓数量
            entry_price: 入场价格
            target_days: 目标持仓天数
            stop_loss_percent: 超时止损百分比
        
        Returns:
            止损订单
        """
        stop_price = entry_price * (1 - stop_loss_percent / 100)
        order = StopOrder(
            stock_code=stock_code,
            position_quantity=position_quantity,
            stop_type=StopType.TIME_STOP,
            trigger_price=stop_price,
            stop_price=stop_price,
            created_at=datetime.now(),
            entry_price=entry_price,
            target_days=target_days
        )
        
        if stock_code not in self.stop_orders:
            self.stop_orders[stock_code] = []
        self.stop_orders[stock_code].append(order)
        
        logger.info(f"添加时间止损：{stock_code} 目标{target_days}天 超时止损-{stop_loss_percent}%")
        return order
    
    def check_all_stops(self, 
                       prices: Dict[str, float],
                       current_date: Optional[datetime] = None) -> List[StopOrder]:
        """
        检查所有止损止盈
        
        Args:
            prices: 当前价格字典 {stock_code: price}
            current_date: 当前日期
        
        Returns:
            触发的止损订单列表
        """
        if current_date is None:
            current_date = datetime.now()
        
        triggered_orders = []
        
        for stock_code, orders in self.stop_orders.items():
            current_price = prices.get(stock_code)
            if current_price is None:
                continue
            
            for order in orders:
                if order.is_triggered:
                    continue
                
                triggered = False
                
                # 检查移动止损
                if order.stop_type == StopType.TRAILING_STOP:
                    triggered = order.update_trailing_stop(current_price)
                # 检查固定止损/止盈
                elif order.stop_type in [StopType.FIXED_STOP_LOSS, StopType.FIXED_TAKE_PROFIT]:
                    triggered = order.check_fixed_stop(current_price)
                # 检查时间止损
                elif order.stop_type == StopType.TIME_STOP:
                    triggered = order.check_time_stop(current_date)
                
                if triggered:
                    triggered_orders.append(order)
                    logger.warning(
                        f"⚠️ 止损/止盈触发：{stock_code} 类型{order.stop_type.value} "
                        f"触发价{order.triggered_price:.2f}"
                    )
        
        return triggered_orders
    
    def get_active_orders(self) -> List[StopOrder]:
        """获取所有未触发的订单"""
        active = []
        for orders in self.stop_orders.values():
            for order in orders:
                if not order.is_triggered:
                    active.append(order)
        return active
    
    def get_triggered_orders(self) -> List[StopOrder]:
        """获取所有已触发的订单"""
        triggered = []
        for orders in self.stop_orders.values():
            for order in orders:
                if order.is_triggered:
                    triggered.append(order)
        return triggered
    
    def remove_stock_stops(self, stock_code: str):
        """移除某只股票的所有止损止盈"""
        if stock_code in self.stop_orders:
            del self.stop_orders[stock_code]
            logger.info(f"移除{stock_code}的所有止损止盈")
    
    def get_summary(self) -> Dict:
        """获取止损止盈汇总"""
        all_orders = []
        for orders in self.stop_orders.values():
            all_orders.extend(orders)
        
        return {
            'total_orders': len(all_orders),
            'active_orders': len([o for o in all_orders if not o.is_triggered]),
            'triggered_orders': len([o for o in all_orders if o.is_triggered]),
            'by_type': {
                stop_type.value: len([o for o in all_orders if o.stop_type == stop_type])
                for stop_type in StopType
            }
        }


if __name__ == '__main__':
    # 测试
    print("=" * 60)
    print("止损止盈模块测试")
    print("=" * 60)
    
    manager = StopLossManager()
    
    print("\n1. 固定止损测试")
    order1 = manager.add_fixed_stop_loss('600519', 100, 1800.0, 5.0)
    print(f"   入场价：1800.00, 止损价：{order1.stop_price:.2f} (-5%)")
    
    print("\n2. 固定止盈测试")
    order2 = manager.add_fixed_take_profit('600519', 100, 1800.0, 10.0)
    print(f"   入场价：1800.00, 止盈价：{order2.stop_price:.2f} (+10%)")
    
    print("\n3. 移动止损测试")
    order3 = manager.add_trailing_stop('000001', 1000, 15.0, 5.0, initial_stop_percent=8.0)
    print(f"   入场价：15.00, 移动止损：5%, 初始止损 8%")
    
    # 模拟价格变动
    print("\n4. 移动止损更新测试")
    test_prices = [15.0, 15.5, 16.0, 15.8, 15.2, 14.9]
    for price in test_prices:
        triggered = order3.update_trailing_stop(price)
        print(f"   价格{price:.2f} -> 止损价{order3.current_stop_price:.2f} "
              f"{'触发!' if triggered else ''}")
    
    print("\n5. 时间止损测试")
    order4 = manager.add_time_stop('000002', 500, 10.0, 30, 10.0)
    print(f"   入场价：10.00, 目标 30 天，超时止损 -10%")
    
    print("\n6. 止损检查测试")
    current_prices = {
        '600519': 1700.0,  # 触发固定止损
        '000001': 14.0,
        '000002': 9.5
    }
    triggered = manager.check_all_stops(current_prices)
    print(f"   触发订单数：{len(triggered)}")
    for order in triggered:
        print(f"   - {order.stock_code} {order.stop_type.value} @ {order.triggered_price:.2f}")
    
    print("\n7. 汇总信息")
    summary = manager.get_summary()
    print(f"   总订单数：{summary['total_orders']}")
    print(f"   未触发：{summary['active_orders']}")
    print(f"   已触发：{summary['triggered_orders']}")
    print(f"   按类型：{summary['by_type']}")
    
    print("\n✅ 止损止盈模块测试完成")
