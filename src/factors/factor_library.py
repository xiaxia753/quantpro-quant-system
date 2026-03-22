"""
因子库模块

提供常用因子的快速访问
"""

from typing import Dict, List, Optional
import pandas as pd

from .factor_base import (
    Factor, FactorType,
    MomentumFactor, ValueFactor, VolatilityFactor,
    TechnicalFactor, CompositeFactor
)


class FactorLibrary:
    """
    因子库类
    
    提供常用因子的快速创建和访问
    """
    
    # 预定义因子配置
    PREDEFINED_FACTORS = {
        # 动量因子
        'momentum_5': {'class': MomentumFactor, 'params': {'lookback': 5}},
        'momentum_10': {'class': MomentumFactor, 'params': {'lookback': 10}},
        'momentum_20': {'class': MomentumFactor, 'params': {'lookback': 20}},
        'momentum_60': {'class': MomentumFactor, 'params': {'lookback': 60}},
        
        # 波动率因子
        'volatility_5': {'class': VolatilityFactor, 'params': {'lookback': 5}},
        'volatility_10': {'class': VolatilityFactor, 'params': {'lookback': 10}},
        'volatility_20': {'class': VolatilityFactor, 'params': {'lookback': 20}},
        
        # 技术因子
        'rsi_14': {'class': TechnicalFactor, 'params': {'indicator': 'rsi', 'lookback': 14}},
        'rsi_7': {'class': TechnicalFactor, 'params': {'indicator': 'rsi', 'lookback': 7}},
        'macd': {'class': TechnicalFactor, 'params': {'indicator': 'macd'}},
        'bb_position': {'class': TechnicalFactor, 'params': {'indicator': 'bb_position'}},
    }
    
    def __init__(self):
        """初始化因子库"""
        self.factors: Dict[str, Factor] = {}
        self._init_predefined_factors()
    
    def _init_predefined_factors(self):
        """初始化预定义因子"""
        for name, config in self.PREDEFINED_FACTORS.items():
            self.add_factor(name, config['class'](**config['params']))
    
    def add_factor(self, name: str, factor: Factor):
        """
        添加因子到库
        
        Args:
            name: 因子名称
            factor: 因子实例
        """
        self.factors[name] = factor
    
    def get_factor(self, name: str) -> Optional[Factor]:
        """
        获取因子
        
        Args:
            name: 因子名称
            
        Returns:
            因子实例
        """
        return self.factors.get(name)
    
    def create_factor(self, name: str, **params) -> Factor:
        """
        创建因子
        
        Args:
            name: 因子名称
            **params: 因子参数
            
        Returns:
            因子实例
        """
        if name not in self.PREDEFINED_FACTORS:
            raise ValueError(f"未知因子：{name}")
        
        config = self.PREDEFINED_FACTORS[name]
        factor = config['class'](**{**config['params'], **params})
        self.add_factor(name, factor)
        return factor
    
    def calculate_factor(self, name: str, data: pd.DataFrame) -> pd.Series:
        """
        计算因子值
        
        Args:
            name: 因子名称
            data: 市场数据
            
        Returns:
            因子值
        """
        factor = self.get_factor(name)
        if factor is None:
            raise ValueError(f"因子不存在：{name}")
        return factor.calculate(data)
    
    def calculate_all(self, data: pd.DataFrame, 
                      factor_names: Optional[List[str]] = None) -> pd.DataFrame:
        """
        计算多个因子
        
        Args:
            data: 市场数据
            factor_names: 因子名称列表，None 表示计算所有
            
        Returns:
            DataFrame，每列为一个因子值
        """
        if factor_names is None:
            factor_names = list(self.factors.keys())
        
        result = pd.DataFrame(index=data.index)
        
        for name in factor_names:
            factor = self.get_factor(name)
            if factor:
                result[name] = factor.calculate(data)
        
        return result
    
    def create_composite(self, name: str, factor_names: List[str], 
                         weights: Optional[List[float]] = None) -> CompositeFactor:
        """
        创建复合因子
        
        Args:
            name: 复合因子名称
            factor_names: 组成因子名称列表
            weights: 权重列表
            
        Returns:
            复合因子实例
        """
        factors = []
        for fname in factor_names:
            factor = self.get_factor(fname)
            if factor:
                factors.append(factor)
        
        composite = CompositeFactor(factors=factors, weights=weights)
        self.add_factor(name, composite)
        return composite
    
    def list_factors(self, factor_type: Optional[FactorType] = None) -> List[str]:
        """
        列出因子
        
        Args:
            factor_type: 因子类型过滤
            
        Returns:
            因子名称列表
        """
        if factor_type is None:
            return list(self.factors.keys())
        
        return [name for name, factor in self.factors.items() 
                if factor.factor_type == factor_type]
    
    def get_factor_info(self, name: str) -> Dict:
        """
        获取因子信息
        
        Args:
            name: 因子名称
            
        Returns:
            因子信息字典
        """
        factor = self.get_factor(name)
        if factor is None:
            return {}
        
        return {
            'name': factor.name,
            'type': factor.factor_type.value,
            'description': factor.description,
            'params': factor.params,
        }
    
    def summary(self) -> pd.DataFrame:
        """
        因子库摘要
        
        Returns:
            DataFrame 包含所有因子信息
        """
        info_list = []
        for name in self.factors:
            info = self.get_factor_info(name)
            info['factor_name'] = name
            info_list.append(info)
        
        return pd.DataFrame(info_list).set_index('factor_name')


# 全局因子库实例
_global_library = None

def get_global_library() -> FactorLibrary:
    """获取全局因子库实例"""
    global _global_library
    if _global_library is None:
        _global_library = FactorLibrary()
    return _global_library


if __name__ == "__main__":
    # 测试代码
    print("=== 因子库测试 ===\n")
    
    # 创建因子库
    library = FactorLibrary()
    
    # 列出所有因子
    print("可用因子:")
    print(library.list_factors())
    print()
    
    # 获取因子信息
    print("Momentum_20 因子信息:")
    print(library.get_factor_info('momentum_20'))
    print()
    
    # 创建测试数据
    import numpy as np
    np.random.seed(42)
    n = 100
    dates = pd.date_range('2024-01-01', periods=n)
    
    close = pd.Series(np.random.randn(n).cumsum() + 100)
    high = close * (1 + np.random.random(n) * 0.02)
    low = close * (1 - np.random.random(n) * 0.02)
    volume = pd.Series(np.random.randint(1000, 10000, n))
    
    df = pd.DataFrame({
        'open': close.shift(1),
        'high': high,
        'low': low,
        'close': close,
        'volume': volume,
    }, index=dates)
    
    # 计算单个因子
    print("计算 momentum_20 因子:")
    momentum = library.calculate_factor('momentum_20', df)
    print(momentum.tail())
    print()
    
    # 计算所有因子
    print("计算所有因子:")
    all_factors = library.calculate_all(df, ['momentum_5', 'momentum_20', 'rsi_14', 'volatility_20'])
    print(all_factors.tail())
    print()
    
    # 创建复合因子
    print("创建复合因子:")
    composite = library.create_composite('my_composite', 
                                          ['momentum_20', 'rsi_14', 'volatility_20'],
                                          [0.4, 0.4, 0.2])
    result = composite.calculate(df)
    print(result.tail())
    print()
    
    # 因子库摘要
    print("因子库摘要:")
    print(library.summary())
