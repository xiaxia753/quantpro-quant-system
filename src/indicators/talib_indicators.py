"""
TA-Lib 技术指标封装

如果安装了 TA-Lib，使用 TA-Lib 计算指标（性能更好）
"""

import pandas as pd
import numpy as np
from typing import Tuple, Optional

try:
    import talib
    TALIB_AVAILABLE = True
except ImportError:
    TALIB_AVAILABLE = False
    print("警告：TA-Lib 未安装，将使用 Pandas 实现替代")


class TALibIndicators:
    """
    TA-Lib 技术指标封装类
    """
    
    def __init__(self):
        if not TALIB_AVAILABLE:
            raise ImportError("TA-Lib 未安装，请使用 PandasIndicators")
    
    @staticmethod
    def sma(close: pd.Series, period: int = 20) -> pd.Series:
        """简单移动平均线"""
        return talib.SMA(close.values, timeperiod=period)
    
    @staticmethod
    def ema(close: pd.Series, period: int = 20) -> pd.Series:
        """指数移动平均线"""
        return talib.EMA(close.values, timeperiod=period)
    
    @staticmethod
    def macd(close: pd.Series, fast: int = 12, slow: int = 26,
             signal: int = 9) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """MACD 指标"""
        macd, signal_line, hist = talib.MACD(
            close.values, fastperiod=fast, slowperiod=slow, signalperiod=signal
        )
        return pd.Series(macd, index=close.index), pd.Series(signal_line, index=close.index), pd.Series(hist, index=close.index)
    
    @staticmethod
    def bollinger_bands(close: pd.Series, period: int = 20,
                        std_dev: float = 2.0, nbdevdn: float = 2.0) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """布林带"""
        upper = talib.BBANDS(close.values, timeperiod=period, nbdevup=std_dev, nbdevdn=nbdevdn, matype=0)[0]
        middle = talib.SMA(close.values, timeperiod=period)
        lower = talib.BBANDS(close.values, timeperiod=period, nbdevup=std_dev, nbdevdn=nbdevdn, matype=0)[2]
        return pd.Series(upper, index=close.index), pd.Series(middle, index=close.index), pd.Series(lower, index=close.index)
    
    @staticmethod
    def rsi(close: pd.Series, period: int = 14) -> pd.Series:
        """RSI 指标"""
        return pd.Series(talib.RSI(close.values, timeperiod=period), index=close.index)
    
    @staticmethod
    def kdj(high: pd.Series, low: pd.Series, close: pd.Series,
            fastk_period: int = 9, slowk_period: int = 3, slowd_period: int = 3) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """KDJ 指标"""
        k, d = talib.STOCH(high.values, low.values, close.values,
                          fastk_period=fastk_period,
                          slowk_period=slowk_period, slowk_matype=0,
                          slowd_period=slowd_period, slowd_matype=0)
        j = 3 * k - 2 * d
        return pd.Series(k, index=close.index), pd.Series(d, index=close.index), pd.Series(j, index=close.index)
    
    @staticmethod
    def atr(high: pd.Series, low: pd.Series, close: pd.Series,
            period: int = 14) -> pd.Series:
        """ATR 指标"""
        return pd.Series(talib.ATR(high.values, low.values, close.values, timeperiod=period), index=close.index)
    
    @staticmethod
    def obv(close: pd.Series, volume: pd.Series) -> pd.Series:
        """OBV 指标"""
        return pd.Series(talib.OBV(close.values, volume.values), index=close.index)
    
    @staticmethod
    def adx(high: pd.Series, low: pd.Series, close: pd.Series,
            period: int = 14) -> pd.Series:
        """ADX 指标"""
        return pd.Series(talib.ADX(high.values, low.values, close.values, timeperiod=period), index=close.index)
    
    @staticmethod
    def cci(high: pd.Series, low: pd.Series, close: pd.Series,
            period: int = 20) -> pd.Series:
        """CCI 指标"""
        return pd.Series(talib.CCI(high.values, low.values, close.values, timeperiod=period), index=close.index)
    
    @staticmethod
    def williams_r(high: pd.Series, low: pd.Series, close: pd.Series,
                   period: int = 14) -> pd.Series:
        """威廉指标"""
        return pd.Series(talib.WILLR(high.values, low.values, close.values, timeperiod=period), index=close.index)
    
    @staticmethod
    def mfi(high: pd.Series, low: pd.Series, close: pd.Series,
            volume: pd.Series, period: int = 14) -> pd.Series:
        """MFI 指标"""
        return pd.Series(talib.MFI(high.values, low.values, close.values, volume.values, timeperiod=period), index=close.index)
    
    @staticmethod
    def calculate_all(df: pd.DataFrame, use_talib: bool = True) -> pd.DataFrame:
        """
        计算所有常用指标
        
        Args:
            df: DataFrame，包含 open, high, low, close, volume 列
            use_talib: 是否使用 TA-Lib
            
        Returns:
            添加指标后的 DataFrame
        """
        result = df.copy()
        
        if use_talib and TALIB_AVAILABLE:
            # 移动平均线
            result['sma_20'] = TALibIndicators.sma(result['close'], 20)
            result['sma_60'] = TALibIndicators.sma(result['close'], 60)
            result['ema_12'] = TALibIndicators.ema(result['close'], 12)
            result['ema_26'] = TALibIndicators.ema(result['close'], 26)
            
            # MACD
            macd, signal, hist = TALibIndicators.macd(result['close'])
            result['macd'] = macd
            result['macd_signal'] = signal
            result['macd_hist'] = hist
            
            # 布林带
            upper, middle, lower = TALibIndicators.bollinger_bands(result['close'])
            result['bb_upper'] = upper
            result['bb_middle'] = middle
            result['bb_lower'] = lower
            
            # RSI
            result['rsi_14'] = TALibIndicators.rsi(result['close'], 14)
            
            # KDJ
            k, d, j = TALibIndicators.kdj(result['high'], result['low'], result['close'])
            result['kdj_k'] = k
            result['kdj_d'] = d
            result['kdj_j'] = j
            
            # ATR
            result['atr_14'] = TALibIndicators.atr(result['high'], result['low'], result['close'])
            
            # OBV
            result['obv'] = TALibIndicators.obv(result['close'], result['volume'])
            
            # ADX
            result['adx_14'] = TALibIndicators.adx(result['high'], result['low'], result['close'])
            
            # CCI
            result['cci_20'] = TALibIndicators.cci(result['high'], result['low'], result['close'])
            
            # Williams %R
            result['wr_14'] = TALibIndicators.williams_r(result['high'], result['low'], result['close'])
            
            # MFI
            result['mfi_14'] = TALibIndicators.mfi(result['high'], result['low'], result['close'], result['volume'])
        else:
            # 使用 Pandas 实现
            from .pandas_indicators import PandasIndicators
            result = PandasIndicators.calculate_all(df)
        
        return result


# 便捷的指标计算函数
def calculate_indicators(df: pd.DataFrame, use_talib: bool = True) -> pd.DataFrame:
    """
    计算技术指标（自动选择 TA-Lib 或 Pandas 实现）
    
    Args:
        df: DataFrame，包含 open, high, low, close, volume 列
        use_talib: 是否优先使用 TA-Lib
        
    Returns:
        添加指标后的 DataFrame
    """
    if use_talib and TALIB_AVAILABLE:
        return TALibIndicators.calculate_all(df, use_talib=True)
    else:
        from .pandas_indicators import PandasIndicators
        return PandasIndicators.calculate_all(df)


if __name__ == "__main__":
    print("=== TA-Lib 指标库测试 ===\n")
    print(f"TA-Lib 可用：{TALIB_AVAILABLE}")
    
    if TALIB_AVAILABLE:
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
        
        # 计算所有指标
        result = TALibIndicators.calculate_all(df)
        
        print("\n数据形状:", result.shape)
        print("\n列名:", list(result.columns))
        print("\n最后 5 行数据:")
        print(result.tail())
    else:
        print("\nTA-Lib 未安装，请使用 PandasIndicators")
