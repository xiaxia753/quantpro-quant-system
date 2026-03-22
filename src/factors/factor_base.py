"""
因子基类模块

定义因子的统一接口和类型
"""

from enum import Enum
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
import pandas as pd
import numpy as np


class FactorType(Enum):
    """因子类型枚举"""
    MOMENTUM = "momentum"           # 动量因子
    VALUE = "value"                 # 价值因子
    GROWTH = "growth"               # 成长因子
    QUALITY = "quality"             # 质量因子
    VOLATILITY = "volatility"       # 波动率因子
    SIZE = "size"                   # 规模因子
    TECHNICAL = "technical"         # 技术因子
    SENTIMENT = "sentiment"         # 情绪因子
    CUSTOM = "custom"               # 自定义因子


class Factor(ABC):
    """
    因子基类
    
    所有因子需要继承此类并实现 calculate 方法
    """
    
    # 因子元信息
    name = "BaseFactor"
    factor_type = FactorType.CUSTOM
    description = "因子基类"
    
    # 因子参数
    params = {}
    
    def __init__(self, **kwargs):
        """
        初始化因子
        
        Args:
            **kwargs: 因子参数
        """
        self.params.update(kwargs)
    
    @abstractmethod
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """
        计算因子值
        
        Args:
            data: DataFrame，包含 open, high, low, close, volume 等列
            
        Returns:
            因子值 Series
        """
        pass
    
    def validate(self, data: pd.DataFrame) -> bool:
        """
        验证数据是否满足计算要求
        
        Args:
            data: 输入数据
            
        Returns:
            是否有效
        """
        required_columns = ['close']
        return all(col in data.columns for col in required_columns)
    
    def normalize(self, factor_values: pd.Series) -> pd.Series:
        """
        因子值标准化（Z-Score）
        
        Args:
            factor_values: 因子值
            
        Returns:
            标准化后的因子值
        """
        mean = factor_values.mean()
        std = factor_values.std()
        if std == 0:
            return pd.Series(0, index=factor_values.index)
        return (factor_values - mean) / std
    
    def rank_normalize(self, factor_values: pd.Series) -> pd.Series:
        """
        因子值秩标准化
        
        Args:
            factor_values: 因子值
            
        Returns:
            秩标准化后的因子值
        """
        return factor_values.rank(pct=True)
    
    def neutralize(self, factor_values: pd.Series, market_values: pd.Series) -> pd.Series:
        """
        因子中性化（去除市场影响）
        
        Args:
            factor_values: 因子值
            market_values: 市场基准值
            
        Returns:
            中性化后的因子值
        """
        # 简单实现：减去市场均值
        return factor_values - market_values.mean()
    
    def ic_analysis(self, factor_values: pd.Series, returns: pd.Series) -> Dict[str, float]:
        """
        因子 IC 分析
        
        Args:
            factor_values: 因子值
            returns: 未来收益率
            
        Returns:
            IC 统计指标
        """
        # 对齐数据
        aligned = pd.DataFrame({'factor': factor_values, 'return': returns}).dropna()
        
        if len(aligned) < 10:
            return {'ic': 0.0, 'ic_ir': 0.0}
        
        # 计算 IC
        ic = aligned['factor'].corr(aligned['return'])
        
        # 计算 IC IR
        ic_std = aligned['factor'].std()
        ic_ir = ic / ic_std if ic_std > 0 else 0
        
        return {
            'ic': ic,
            'ic_ir': ic_ir,
            'count': len(aligned),
        }
    
    def __repr__(self):
        return f"{self.name}(type={self.factor_type.value}, params={self.params})"


class MomentumFactor(Factor):
    """
    动量因子
    
    计算过去 N 期的收益率
    """
    
    name = "MomentumFactor"
    factor_type = FactorType.MOMENTUM
    description = "动量因子 - 过去 N 期收益率"
    
    def __init__(self, lookback: int = 20, **kwargs):
        super().__init__(**kwargs)
        self.params['lookback'] = lookback
        self.lookback = lookback
    
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """计算动量因子"""
        if not self.validate(data):
            return pd.Series(index=data.index)
        
        momentum = data['close'].pct_change(periods=self.lookback)
        return momentum


class ValueFactor(Factor):
    """
    价值因子
    
    基于市盈率的倒数（EP）
    """
    
    name = "ValueFactor"
    factor_type = FactorType.VALUE
    description = "价值因子 - 市盈率倒数"
    
    def __init__(self, pe_column: str = 'pe', **kwargs):
        super().__init__(**kwargs)
        self.params['pe_column'] = pe_column
        self.pe_column = pe_column
    
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """计算价值因子"""
        if self.pe_column not in data.columns:
            return pd.Series(index=data.index)
        
        # EP = 1 / PE
        value = 1 / data[self.pe_column]
        value = value.replace([np.inf, -np.inf], np.nan)
        return value


class VolatilityFactor(Factor):
    """
    波动率因子
    
    计算过去 N 期的收益率波动率
    """
    
    name = "VolatilityFactor"
    factor_type = FactorType.VOLATILITY
    description = "波动率因子 - 过去 N 期收益率标准差"
    
    def __init__(self, lookback: int = 20, **kwargs):
        super().__init__(**kwargs)
        self.params['lookback'] = lookback
        self.lookback = lookback
    
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """计算波动率因子"""
        if not self.validate(data):
            return pd.Series(index=data.index)
        
        returns = data['close'].pct_change()
        volatility = returns.rolling(window=self.lookback).std()
        return volatility


class TechnicalFactor(Factor):
    """
    技术因子
    
    基于技术指标的因子
    """
    
    name = "TechnicalFactor"
    factor_type = FactorType.TECHNICAL
    description = "技术因子 - 基于技术指标"
    
    def __init__(self, indicator: str = 'rsi', lookback: int = 14, **kwargs):
        super().__init__(**kwargs)
        self.params['indicator'] = indicator
        self.params['lookback'] = lookback
        self.indicator = indicator
        self.lookback = lookback
    
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """计算技术因子"""
        from src.indicators.pandas_indicators import PandasIndicators
        
        if self.indicator == 'rsi':
            return PandasIndicators.rsi(data['close'], self.lookback)
        elif self.indicator == 'macd':
            macd, _, _ = PandasIndicators.macd(data['close'])
            return macd
        elif self.indicator == 'bb_position':
            # 布林带位置
            upper, middle, lower = PandasIndicators.bollinger_bands(data['close'])
            position = (data['close'] - lower) / (upper - lower)
            return position
        else:
            return PandasIndicators.rsi(data['close'], self.lookback)


class CompositeFactor(Factor):
    """
    复合因子
    
    多个因子的加权组合
    """
    
    name = "CompositeFactor"
    factor_type = FactorType.CUSTOM
    description = "复合因子 - 多因子加权组合"
    
    def __init__(self, factors: List[Factor], weights: Optional[List[float]] = None, **kwargs):
        super().__init__(**kwargs)
        self.factors = factors
        self.weights = weights or [1.0 / len(factors)] * len(factors)
        self.params['factor_count'] = len(factors)
    
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """计算复合因子"""
        if len(self.factors) == 0:
            return pd.Series(index=data.index)
        
        # 计算各因子值
        factor_values = []
        for factor in self.factors:
            fv = factor.calculate(data)
            # 标准化
            fv_normalized = factor.rank_normalize(fv)
            factor_values.append(fv_normalized)
        
        # 加权组合
        result = pd.Series(0, index=data.index)
        for fv, weight in zip(factor_values, self.weights):
            result += fv * weight
        
        return result
    
    def add_factor(self, factor: Factor, weight: float = 1.0):
        """添加因子"""
        self.factors.append(factor)
        self.weights.append(weight)
        # 重新归一化权重
        total_weight = sum(self.weights)
        self.weights = [w / total_weight for w in self.weights]
