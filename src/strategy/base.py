"""
策略基类模块

定义策略开发的统一接口
"""

from enum import Enum
from typing import Dict, Any, Optional, List
from datetime import datetime
import pandas as pd


class Signal(Enum):
    """交易信号枚举"""
    BUY = 1          # 买入
    SELL = -1        # 卖出
    HOLD = 0         # 持有
    CLOSE_LONG = 2   # 平多仓
    CLOSE_SHORT = 3  # 平空仓


class Strategy:
    """
    策略基类
    
    所有策略需要继承此类并实现 on_bar 方法
    """
    
    # 策略元信息
    name = "BaseStrategy"
    version = "1.0.0"
    author = "QuantPro"
    description = "策略基类"
    
    # 策略参数
    params = {}
    
    def __init__(self, **kwargs):
        """
        初始化策略
        
        Args:
            **kwargs: 策略参数
        """
        # 更新参数
        self.params.update(kwargs)
        
        # 策略状态
        self.position = 0  # 当前持仓
        self.cash = 0      # 当前现金
        self.orders = []   # 当前订单
        
        # 数据缓存
        self._data = None
        self._indicators = {}
        
    def init(self):
        """
        策略初始化方法
        
        在回测或实盘开始前调用，用于初始化指标等
        子类可以重写此方法
        """
        pass
    
    def on_bar(self, bar: pd.Series) -> Signal:
        """
        K 线回调方法
        
        每根 K 线完成后调用，子类需要实现此方法
        
        Args:
            bar: 当前 K 线数据，包含 open, high, low, close, volume 等
            
        Returns:
            Signal: 交易信号
        """
        raise NotImplementedError("子类必须实现 on_bar 方法")
    
    def on_order(self, order: Dict):
        """
        订单回调方法
        
        订单状态变化时调用
        
        Args:
            order: 订单信息
        """
        pass
    
    def on_trade(self, trade: Dict):
        """
        成交回调方法
        
        成交时调用
        
        Args:
            trade: 成交信息
        """
        pass
    
    def on_start(self):
        """
        策略启动回调
        """
        pass
    
    def on_stop(self):
        """
        策略停止回调
        """
        pass
    
    def buy(self, price: float, volume: float, **kwargs) -> Dict:
        """
        买入开仓
        
        Args:
            price: 买入价格
            volume: 买入数量
            **kwargs: 其他参数
            
        Returns:
            订单信息
        """
        order = {
            'action': 'BUY',
            'price': price,
            'volume': volume,
            'timestamp': datetime.now(),
            **kwargs
        }
        self.orders.append(order)
        return order
    
    def sell(self, price: float, volume: float, **kwargs) -> Dict:
        """
        卖出平仓
        
        Args:
            price: 卖出价格
            volume: 卖出数量
            **kwargs: 其他参数
            
        Returns:
            订单信息
        """
        order = {
            'action': 'SELL',
            'price': price,
            'volume': volume,
            'timestamp': datetime.now(),
            **kwargs
        }
        self.orders.append(order)
        return order
    
    def set_data(self, data: pd.DataFrame):
        """
        设置历史数据
        
        Args:
            data: DataFrame 包含历史 K 线数据
        """
        self._data = data
    
    def get_indicator(self, name: str) -> Any:
        """
        获取指标值
        
        Args:
            name: 指标名称
            
        Returns:
            指标值
        """
        return self._indicators.get(name)
    
    def set_indicator(self, name: str, value: Any):
        """
        设置指标值
        
        Args:
            name: 指标名称
            value: 指标值
        """
        self._indicators[name] = value
    
    @property
    def data(self) -> Optional[pd.DataFrame]:
        """获取当前数据"""
        return self._data
    
    def __repr__(self):
        return f"{self.name}(params={self.params})"


class SignalGenerator:
    """
    信号生成器
    
    用于生成和管理交易信号
    """
    
    def __init__(self):
        self.signals = []
    
    def generate(self, strategy: Strategy, bar: pd.Series) -> Signal:
        """
        生成信号
        
        Args:
            strategy: 策略实例
            bar: 当前 K 线
            
        Returns:
            Signal: 交易信号
        """
        signal = strategy.on_bar(bar)
        
        self.signals.append({
            'signal': signal,
            'price': bar['close'],
            'time': bar.name if hasattr(bar, 'name') else datetime.now(),
        })
        
        return signal
    
    def get_signals(self) -> List[Dict]:
        """获取所有信号"""
        return self.signals
    
    def clear(self):
        """清除信号"""
        self.signals = []
