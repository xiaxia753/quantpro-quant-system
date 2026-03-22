"""
双均线策略

经典趋势跟踪策略
- 短期均线上穿长期均线：买入
- 短期均线下穿长期均线：卖出
"""

import pandas as pd
from typing import Dict, Any
from src.strategy.base import Strategy, Signal


class DualMaStrategy(Strategy):
    """
    双均线策略
    
    参数:
        short_window: 短期均线周期 (默认：5)
        long_window: 长期均线周期 (默认：20)
    """
    
    name = "DualMaStrategy"
    version = "1.0.0"
    author = "QuantPro"
    description = "双均线趋势跟踪策略"
    
    def __init__(self, short_window: int = 5, long_window: int = 20, **kwargs):
        super().__init__(**kwargs)
        self.params.update({
            'short_window': short_window,
            'long_window': long_window,
        })
        self.short_window = short_window
        self.long_window = long_window
        
        # 策略状态
        self._short_ma = None
        self._long_ma = None
        self._prev_short_ma = None
        self._prev_long_ma = None
    
    def init(self):
        """初始化策略"""
        self._short_ma = None
        self._long_ma = None
        self._prev_short_ma = None
        self._prev_long_ma = None
    
    def on_bar(self, bar: pd.Series) -> Signal:
        """
        K 线回调
        
        Args:
            bar: K 线数据
            
        Returns:
            交易信号
        """
        # 获取历史数据
        if self._data is None or len(self._data) < self.long_window:
            return Signal.HOLD
        
        # 计算均线
        close_prices = self._data['close'].iloc[:bar.name + 1] if hasattr(bar, 'name') else self._data['close']
        
        self._prev_short_ma = self._short_ma
        self._prev_long_ma = self._long_ma
        
        self._short_ma = close_prices.rolling(window=self.short_window).mean().iloc[-1]
        self._long_ma = close_prices.rolling(window=self.long_window).mean().iloc[-1]
        
        # 检查是否有有效数据
        if pd.isna(self._short_ma) or pd.isna(self._long_ma):
            return Signal.HOLD
        
        # 金叉：短期均线上穿长期均线 -> 买入
        if self._prev_short_ma is not None and self._prev_long_ma is not None:
            if self._prev_short_ma <= self._prev_long_ma and self._short_ma > self._long_ma:
                return Signal.BUY
            
            # 死叉：短期均线下穿长期均线 -> 卖出
            if self._prev_short_ma >= self._prev_long_ma and self._short_ma < self._long_ma:
                return Signal.SELL
        
        return Signal.HOLD
    
    def get_indicators(self) -> Dict[str, float]:
        """获取当前指标值"""
        return {
            'short_ma': self._short_ma,
            'long_ma': self._long_ma,
        }
    
    def __repr__(self):
        return f"DualMaStrategy(short={self.short_window}, long={self.long_window})"
