"""
Pandas 实现的技术指标库

不依赖 TA-Lib，使用纯 pandas/numpy 计算
"""

import pandas as pd
import numpy as np
from typing import Union, Tuple, List


class PandasIndicators:
    """
    技术指标计算类（Pandas 实现）
    
    提供常用的技术分析指标计算
    """
    
    # ==================== 趋势指标 ====================
    
    @staticmethod
    def sma(close: pd.Series, period: int = 20) -> pd.Series:
        """
        简单移动平均线 (SMA)
        
        Args:
            close: 收盘价序列
            period: 周期
            
        Returns:
            SMA 序列
        """
        return close.rolling(window=period).mean()
    
    @staticmethod
    def ema(close: pd.Series, period: int = 20) -> pd.Series:
        """
        指数移动平均线 (EMA)
        
        Args:
            close: 收盘价序列
            period: 周期
            
        Returns:
            EMA 序列
        """
        return close.ewm(span=period, adjust=False).mean()
    
    @staticmethod
    def macd(close: pd.Series, fast: int = 12, slow: int = 26, 
             signal: int = 9) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        MACD 指标
        
        Args:
            close: 收盘价序列
            fast: 快线周期
            slow: 慢线周期
            signal: 信号线周期
            
        Returns:
            (MACD 线，信号线，柱状图)
        """
        ema_fast = close.ewm(span=fast, adjust=False).mean()
        ema_slow = close.ewm(span=slow, adjust=False).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal, adjust=False).mean()
        histogram = macd_line - signal_line
        return macd_line, signal_line, histogram
    
    @staticmethod
    def bollinger_bands(close: pd.Series, period: int = 20, 
                        std_dev: float = 2.0) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        布林带
        
        Args:
            close: 收盘价序列
            period: 周期
            std_dev: 标准差倍数
            
        Returns:
            (上轨，中轨，下轨)
        """
        middle = close.rolling(window=period).mean()
        std = close.rolling(window=period).std()
        upper = middle + std_dev * std
        lower = middle - std_dev * std
        return upper, middle, lower
    
    @staticmethod
    def adx(high: pd.Series, low: pd.Series, close: pd.Series, 
            period: int = 14) -> pd.Series:
        """
        平均趋向指标 (ADX)
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            period: 周期
            
        Returns:
            ADX 序列
        """
        # 计算 TR
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # 计算 DMI
        plus_dm = high.diff()
        minus_dm = -low.diff()
        plus_dm[plus_dm < 0] = 0
        minus_dm[minus_dm < 0] = 0
        
        # 平滑
        atr = tr.rolling(window=period).mean()
        plus_di = 100 * (plus_dm.rolling(window=period).mean() / atr)
        minus_di = 100 * (minus_dm.rolling(window=period).mean() / atr)
        
        # 计算 ADX
        dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
        adx = dx.rolling(window=period).mean()
        
        return adx
    
    # ==================== 动量指标 ====================
    
    @staticmethod
    def rsi(close: pd.Series, period: int = 14) -> pd.Series:
        """
        相对强弱指标 (RSI)
        
        Args:
            close: 收盘价序列
            period: 周期
            
        Returns:
            RSI 序列
        """
        delta = close.diff()
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)
        
        avg_gain = gain.rolling(window=period).mean()
        avg_loss = loss.rolling(window=period).mean()
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    @staticmethod
    def kdj(high: pd.Series, low: pd.Series, close: pd.Series,
            n: int = 9, m1: int = 3, m2: int = 3) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        KDJ 指标
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            n: RSV 周期
            m1: K 值周期
            m2: D 值周期
            
        Returns:
            (K 线，D 线，J 线)
        """
        lowest = low.rolling(window=n).min()
        highest = high.rolling(window=n).max()
        
        rsv = 100 * (close - lowest) / (highest - lowest)
        
        k = rsv.ewm(com=m1-1, adjust=False).mean()
        d = k.ewm(com=m2-1, adjust=False).mean()
        j = 3 * k - 2 * d
        
        return k, d, j
    
    @staticmethod
    def williams_r(high: pd.Series, low: pd.Series, close: pd.Series,
                   period: int = 14) -> pd.Series:
        """
        威廉指标 (Williams %R)
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            period: 周期
            
        Returns:
            Williams %R 序列
        """
        highest = high.rolling(window=period).max()
        lowest = low.rolling(window=period).min()
        
        wr = -100 * (highest - close) / (highest - lowest)
        
        return wr
    
    # ==================== 波动率指标 ====================
    
    @staticmethod
    def atr(high: pd.Series, low: pd.Series, close: pd.Series,
            period: int = 14) -> pd.Series:
        """
        平均真实波幅 (ATR)
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            period: 周期
            
        Returns:
            ATR 序列
        """
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        atr = tr.rolling(window=period).mean()
        
        return atr
    
    @staticmethod
    def bollinger_bandwidth(close: pd.Series, period: int = 20,
                            std_dev: float = 2.0) -> pd.Series:
        """
        布林带带宽
        
        Args:
            close: 收盘价序列
            period: 周期
            std_dev: 标准差倍数
            
        Returns:
            带宽序列
        """
        upper, middle, lower = PandasIndicators.bollinger_bands(close, period, std_dev)
        bandwidth = (upper - lower) / middle
        return bandwidth
    
    # ==================== 成交量指标 ====================
    
    @staticmethod
    def obv(close: pd.Series, volume: pd.Series) -> pd.Series:
        """
        能量潮 (OBV)
        
        Args:
            close: 收盘价序列
            volume: 成交量序列
            
        Returns:
            OBV 序列
        """
        direction = np.sign(close.diff())
        obv = (direction * volume).cumsum()
        return obv
    
    @staticmethod
    def vwap(high: pd.Series, low: pd.Series, close: pd.Series,
             volume: pd.Series) -> pd.Series:
        """
        成交量加权平均价 (VWAP)
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            volume: 成交量序列
            
        Returns:
            VWAP 序列
        """
        typical_price = (high + low + close) / 3
        vwap = (typical_price * volume).cumsum() / volume.cumsum()
        return vwap
    
    @staticmethod
    def mfi(high: pd.Series, low: pd.Series, close: pd.Series,
            volume: pd.Series, period: int = 14) -> pd.Series:
        """
        资金流量指标 (MFI)
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            volume: 成交量序列
            period: 周期
            
        Returns:
            MFI 序列
        """
        typical_price = (high + low + close) / 3
        money_flow = typical_price * volume
        
        delta = typical_price.diff()
        positive_flow = money_flow.where(delta > 0, 0)
        negative_flow = money_flow.where(delta < 0, 0)
        
        positive_mf = positive_flow.rolling(window=period).sum()
        negative_mf = negative_flow.rolling(window=period).sum()
        
        mfi = 100 - (100 / (1 + positive_mf / negative_mf))
        
        return mfi
    
    # ==================== 其他指标 ====================
    
    @staticmethod
    def ichimoku(high: pd.Series, low: pd.Series, close: pd.Series,
                 conversion: int = 9, base: int = 26,
                 span_b: int = 52, displacement: int = 26) -> dict:
        """
        一目均衡表
        
        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            conversion: 转换线周期
            base: 基准线周期
            span_b: 先行带 B 周期
            displacement: 迟行带位移
            
        Returns:
            包含各条线的字典
        """
        # 转换线
        conversion_line = (high.rolling(conversion).max() + low.rolling(conversion).min()) / 2
        
        # 基准线
        base_line = (high.rolling(base).max() + low.rolling(base).min()) / 2
        
        # 先行带 A
        span_a = (conversion_line + base_line) / 2
        span_a = span_a.shift(displacement)
        
        # 先行带 B
        span_b = (high.rolling(span_b).max() + low.rolling(span_b).min()) / 2
        span_b = span_b.shift(displacement)
        
        # 迟行带
        chikou_span = close.shift(-displacement)
        
        return {
            'conversion_line': conversion_line,
            'base_line': base_line,
            'span_a': span_a,
            'span_b': span_b,
            'chikou_span': chikou_span,
        }
    
    @staticmethod
    def calculate_all(df: pd.DataFrame) -> pd.DataFrame:
        """
        计算所有常用指标
        
        Args:
            df: DataFrame，包含 open, high, low, close, volume 列
            
        Returns:
            添加指标后的 DataFrame
        """
        result = df.copy()
        
        # 移动平均线
        result['sma_20'] = PandasIndicators.sma(result['close'], 20)
        result['sma_60'] = PandasIndicators.sma(result['close'], 60)
        result['ema_12'] = PandasIndicators.ema(result['close'], 12)
        result['ema_26'] = PandasIndicators.ema(result['close'], 26)
        
        # MACD
        macd, signal, hist = PandasIndicators.macd(result['close'])
        result['macd'] = macd
        result['macd_signal'] = signal
        result['macd_hist'] = hist
        
        # 布林带
        upper, middle, lower = PandasIndicators.bollinger_bands(result['close'])
        result['bb_upper'] = upper
        result['bb_middle'] = middle
        result['bb_lower'] = lower
        
        # RSI
        result['rsi_14'] = PandasIndicators.rsi(result['close'], 14)
        
        # KDJ
        k, d, j = PandasIndicators.kdj(result['high'], result['low'], result['close'])
        result['kdj_k'] = k
        result['kdj_d'] = d
        result['kdj_j'] = j
        
        # ATR
        result['atr_14'] = PandasIndicators.atr(result['high'], result['low'], result['close'])
        
        # OBV
        result['obv'] = PandasIndicators.obv(result['close'], result['volume'])
        
        # VWAP
        result['vwap'] = PandasIndicators.vwap(result['high'], result['low'], 
                                                result['close'], result['volume'])
        
        return result


if __name__ == "__main__":
    # 测试代码
    print("=== Pandas 技术指标库测试 ===\n")
    
    # 创建测试数据
    np.random.seed(42)
    n = 100
    dates = pd.date_range('2024-01-01', periods=n)
    
    close = pd.Series(np.random.randn(n).cumsum() + 100)
    high = close * (1 + np.random.random(n) * 0.02)
    low = close * (1 - np.random.random(n) * 0.02)
    open_price = close.shift(1)
    volume = pd.Series(np.random.randint(1000, 10000, n))
    
    df = pd.DataFrame({
        'open': open_price,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume,
    }, index=dates)
    
    # 计算所有指标
    result = PandasIndicators.calculate_all(df)
    
    print("数据形状:", result.shape)
    print("\n列名:", list(result.columns))
    print("\n最后 5 行数据:")
    print(result.tail())
