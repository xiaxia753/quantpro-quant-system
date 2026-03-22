"""
动量策略

基于价格动量的交易策略
- 买入过去 N 天涨幅最高的股票
- 卖出过去 N 天跌幅最大的股票
"""

import pandas as pd
from typing import Dict, Any
from src.strategy.base import Strategy, Signal


class MomentumStrategy(Strategy):
    """
    动量策略
    
    参数:
        lookback_period: 回看周期 (默认：20)
        threshold: 动量阈值 (默认：0.05)
    """
    
    name = "MomentumStrategy"
    version = "1.0.0"
    author = "QuantPro"
    description = "价格动量策略"
    
    def __init__(self, lookback_period: int = 20, threshold: float = 0.05, **kwargs):
        super().__init__(**kwargs)
        self.params.update({
            'lookback_period': lookback_period,
            'threshold': threshold,
        })
        self.lookback_period = lookback_period
        self.threshold = threshold
        
        # 策略状态
        self._momentum = None
        self._prev_momentum = None
    
    def init(self):
        """初始化策略"""
        self._momentum = None
        self._prev_momentum = None
    
    def on_bar(self, bar: pd.Series) -> Signal:
        """
        K 线回调
        
        Args:
            bar: K 线数据
            
        Returns:
            交易信号
        """
        # 获取历史数据
        if self._data is None or len(self._data) < self.lookback_period:
            return Signal.HOLD
        
        # 计算动量（过去 N 天的收益率）
        close_prices = self._data['close'].iloc[:bar.name + 1] if hasattr(bar, 'name') else self._data['close']
        
        self._prev_momentum = self._momentum
        self._momentum = close_prices.pct_change(periods=self.lookback_period).iloc[-1]
        
        # 检查是否有有效数据
        if pd.isna(self._momentum):
            return Signal.HOLD
        
        # 动量超过阈值 -> 买入
        if self._momentum > self.threshold:
            return Signal.BUY
        
        # 动量低于负阈值 -> 卖出
        if self._momentum < -self.threshold:
            return Signal.SELL
        
        return Signal.HOLD
    
    def get_indicators(self) -> Dict[str, float]:
        """获取当前指标值"""
        return {
            'momentum': self._momentum,
        }
    
    def __repr__(self):
        return f"MomentumStrategy(lookback={self.lookback_period}, threshold={self.threshold})"
