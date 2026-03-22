"""
订单管理模块

定义订单类型和订单管理功能
"""

from enum import Enum
from typing import Optional, Dict, Any
from datetime import datetime
from dataclasses import dataclass, field
import uuid


class OrderType(Enum):
    """订单类型"""
    MARKET = "market"           # 市价单
    LIMIT = "limit"             # 限价单
    STOP = "stop"               # 止损单
    STOP_LIMIT = "stop_limit"   # 止损限价单


class OrderSide(Enum):
    """订单方向"""
    BUY = "buy"                 # 买入
    SELL = "sell"               # 卖出


class OrderStatus(Enum):
    """订单状态"""
    PENDING = "pending"         # 待提交
    SUBMITTED = "submitted"     # 已提交
    PARTIAL_FILLED = "partial_filled"  # 部分成交
    FILLED = "filled"           # 完全成交
    CANCELLED = "cancelled"     # 已取消
    REJECTED = "rejected"       # 已拒绝


@dataclass
class Order:
    """
    订单类
    
    表示一笔交易订单
    """
    symbol: str                              # 股票代码
    side: OrderSide                          # 买卖方向
    order_type: OrderType                    # 订单类型
    quantity: float                          # 数量
    price: Optional[float] = None            # 价格（限价单）
    stop_price: Optional[float] = None       # 止损价（止损单）
    
    # 自动生成的字段
    order_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # 成交信息
    filled_quantity: float = 0.0             # 已成交数量
    filled_price: float = 0.0                # 成交均价
    commission: float = 0.0                  # 手续费
    status: OrderStatus = OrderStatus.PENDING
    
    # 策略信息
    strategy_name: Optional[str] = None      # 策略名称
    remark: Optional[str] = None             # 备注
    
    @property
    def is_active(self) -> bool:
        """订单是否活跃"""
        return self.status in [OrderStatus.PENDING, OrderStatus.SUBMITTED, OrderStatus.PARTIAL_FILLED]
    
    @property
    def is_filled(self) -> bool:
        """订单是否完全成交"""
        return self.status == OrderStatus.FILLED
    
    @property
    def remaining_quantity(self) -> float:
        """剩余未成交数量"""
        return self.quantity - self.filled_quantity
    
    @property
    def fill_ratio(self) -> float:
        """成交比例"""
        if self.quantity == 0:
            return 0.0
        return self.filled_quantity / self.quantity
    
    def fill(self, price: float, quantity: float, commission: float = 0.0):
        """
        更新订单成交信息
        
        Args:
            price: 成交价格
            quantity: 成交数量
            commission: 手续费
        """
        old_filled = self.filled_quantity
        self.filled_quantity += quantity
        self.filled_price = (old_filled * self.filled_price + quantity * price) / self.filled_quantity
        self.commission += commission
        self.updated_at = datetime.now()
        
        # 更新状态
        if self.filled_quantity >= self.quantity:
            self.status = OrderStatus.FILLED
        elif self.filled_quantity > 0:
            self.status = OrderStatus.PARTIAL_FILLED
    
    def cancel(self):
        """取消订单"""
        self.status = OrderStatus.CANCELLED
        self.updated_at = datetime.now()
    
    def reject(self, reason: str = ""):
        """
        拒绝订单
        
        Args:
            reason: 拒绝原因
        """
        self.status = OrderStatus.REJECTED
        self.remark = reason
        self.updated_at = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'order_id': self.order_id,
            'symbol': self.symbol,
            'side': self.side.value,
            'order_type': self.order_type.value,
            'quantity': self.quantity,
            'price': self.price,
            'stop_price': self.stop_price,
            'filled_quantity': self.filled_quantity,
            'filled_price': self.filled_price,
            'commission': self.commission,
            'status': self.status.value,
            'strategy_name': self.strategy_name,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'remark': self.remark,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Order':
        """从字典创建"""
        return cls(
            symbol=data['symbol'],
            side=OrderSide(data['side']),
            order_type=OrderType(data['order_type']),
            quantity=data['quantity'],
            price=data.get('price'),
            stop_price=data.get('stop_price'),
            order_id=data.get('order_id', str(uuid.uuid4())),
            filled_quantity=data.get('filled_quantity', 0.0),
            commission=data.get('commission', 0.0),
            status=OrderStatus(data.get('status', 'pending')),
            strategy_name=data.get('strategy_name'),
            remark=data.get('remark'),
        )
    
    def __repr__(self):
        return f"Order({self.order_id[:8]}... {self.side.value} {self.quantity} {self.symbol} @ {self.price or 'MARKET'})"


class OrderManager:
    """
    订单管理器
    
    管理订单的生命周期
    """
    
    def __init__(self):
        """初始化订单管理器"""
        self.orders: Dict[str, Order] = {}
        self.order_history: list = []
    
    def create_order(self, symbol: str, side: OrderSide, order_type: OrderType,
                     quantity: float, price: Optional[float] = None,
                     strategy_name: Optional[str] = None) -> Order:
        """
        创建订单
        
        Args:
            symbol: 股票代码
            side: 买卖方向
            order_type: 订单类型
            quantity: 数量
            price: 价格（限价单）
            strategy_name: 策略名称
            
        Returns:
            订单对象
        """
        order = Order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            strategy_name=strategy_name
        )
        
        self.orders[order.order_id] = order
        return order
    
    def get_order(self, order_id: str) -> Optional[Order]:
        """获取订单"""
        return self.orders.get(order_id)
    
    def cancel_order(self, order_id: str) -> bool:
        """
        取消订单
        
        Args:
            order_id: 订单 ID
            
        Returns:
            是否成功
        """
        order = self.get_order(order_id)
        if order and order.is_active:
            order.cancel()
            self.order_history.append(order)
            return True
        return False
    
    def update_order(self, order: Order):
        """更新订单"""
        if order.order_id in self.orders:
            self.orders[order.order_id] = order
    
    def get_active_orders(self) -> list:
        """获取所有活跃订单"""
        return [o for o in self.orders.values() if o.is_active]
    
    def get_filled_orders(self) -> list:
        """获取已成交订单"""
        return [o for o in self.orders.values() if o.is_filled]
    
    def clear_filled_orders(self):
        """清除已成交订单"""
        filled_ids = [o.order_id for o in self.orders.values() if o.is_filled]
        for order_id in filled_ids:
            self.order_history.append(self.orders.pop(order_id))
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取订单统计"""
        all_orders = list(self.orders.values()) + self.order_history
        
        return {
            'total_orders': len(all_orders),
            'active_orders': len([o for o in all_orders if o.is_active]),
            'filled_orders': len([o for o in all_orders if o.is_filled]),
            'cancelled_orders': len([o for o in all_orders if o.status == OrderStatus.CANCELLED]),
            'rejected_orders': len([o for o in all_orders if o.status == OrderStatus.REJECTED]),
        }


if __name__ == "__main__":
    # 测试代码
    print("=== 订单管理测试 ===\n")
    
    # 创建订单管理器
    manager = OrderManager()
    
    # 创建订单
    order = manager.create_order(
        symbol="600519",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        quantity=1000,
        price=1800.0,
        strategy_name="dual_ma"
    )
    
    print(f"创建订单：{order}")
    print(f"订单状态：{order.status.value}")
    print(f"是否活跃：{order.is_active}")
    
    # 模拟成交
    order.fill(1800.0, 500, 1.0)
    print(f"\n部分成交后：{order.filled_quantity} / {order.quantity}")
    print(f"成交状态：{order.status.value}")
    
    order.fill(1800.0, 500, 1.0)
    print(f"\n完全成交后：{order.filled_quantity} / {order.quantity}")
    print(f"成交状态：{order.status.value}")
    
    # 统计
    stats = manager.get_statistics()
    print(f"\n订单统计：{stats}")
