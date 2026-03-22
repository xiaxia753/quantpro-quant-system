#!/usr/bin/env python3
"""
Phase 2 测试脚本 - 验证指标库和因子框架

使用方法:
    python scripts/phase2_test.py
"""

import sys
from pathlib import Path
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger

def setup_logger():
    """配置日志"""
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
        level="INFO",
    )

def test_indicators():
    """测试技术指标库"""
    print("\n" + "=" * 60)
    print("测试 1: 技术指标库")
    print("=" * 60)
    
    try:
        from src.indicators.pandas_indicators import PandasIndicators
        import pandas as pd
        import numpy as np
        
        # 创建测试数据
        np.random.seed(42)
        n = 100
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
        })
        
        # 计算指标
        df['sma_20'] = PandasIndicators.sma(close, 20)
        df['rsi_14'] = PandasIndicators.rsi(close, 14)
        macd, signal, hist = PandasIndicators.macd(close)
        df['macd'] = macd
        
        print(f"✅ 指标计算成功 - 数据形状：{df.shape}")
        print(f"   列数：{len(df.columns)}")
        return True
        
    except Exception as e:
        print(f"❌ 指标库测试失败：{e}")
        return False

def test_factors():
    """测试因子框架"""
    print("\n" + "=" * 60)
    print("测试 2: 因子框架")
    print("=" * 60)
    
    try:
        from src.factors.factor_library import FactorLibrary
        from src.factors.factor_base import MomentumFactor, TechnicalFactor
        import pandas as pd
        import numpy as np
        
        # 创建因子库
        library = FactorLibrary()
        print(f"✅ 因子库创建成功 - 因子数量：{len(library.factors)}")
        
        # 创建测试数据
        np.random.seed(42)
        n = 100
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
        })
        
        # 计算因子
        momentum = library.calculate_factor('momentum_20', df)
        rsi = library.calculate_factor('rsi_14', df)
        
        print(f"✅ 因子计算成功")
        print(f"   Momentum_20 均值：{momentum.mean():.4f}")
        print(f"   RSI_14 均值：{rsi.mean():.2f}")
        
        # 计算所有因子
        all_factors = library.calculate_all(df, ['momentum_5', 'momentum_20', 'rsi_14'])
        print(f"✅ 多因子计算成功 - 形状：{all_factors.shape}")
        
        return True
        
    except Exception as e:
        print(f"❌ 因子框架测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False

def test_factor_analyzer():
    """测试因子分析"""
    print("\n" + "=" * 60)
    print("测试 3: 因子分析")
    print("=" * 60)
    
    try:
        from src.factors.factor_analyzer import FactorAnalyzer
        import pandas as pd
        import numpy as np
        
        # 创建测试数据
        np.random.seed(42)
        n = 200
        dates = pd.date_range('2024-01-01', periods=n)
        
        # 模拟因子值
        factor = pd.Series(np.random.randn(n), index=dates)
        
        # 模拟收益率（与因子有微弱相关性）
        returns = pd.Series(0.05 * factor + np.random.randn(n) * 0.02, index=dates)
        returns = returns.shift(-1)  # 滞后一期
        
        # 创建分析器
        analyzer = FactorAnalyzer(factor, returns)
        
        # 计算 IC
        ic = analyzer.calculate_ic()
        print(f"✅ IC 计算成功 - IC={ic:.4f}")
        
        # IC 统计
        stats = analyzer.calculate_ic_statistics()
        print(f"✅ IC 统计成功 - IC IR={stats['ic_ir']:.2f}")
        
        # 分层分析
        quantile = analyzer.quantile_analysis()
        print(f"✅ 分层分析成功 - 组数：{len(quantile['returns'])}")
        
        return True
        
    except Exception as e:
        print(f"❌ 因子分析测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False

def test_composite_factor():
    """测试复合因子"""
    print("\n" + "=" * 60)
    print("测试 4: 复合因子")
    print("=" * 60)
    
    try:
        from src.factors.factor_library import FactorLibrary
        from src.factors.factor_base import CompositeFactor
        import pandas as pd
        import numpy as np
        
        # 创建因子库
        library = FactorLibrary()
        
        # 创建测试数据
        np.random.seed(42)
        n = 100
        close = pd.Series(np.random.randn(n).cumsum() + 100)
        high = close * (1 + np.random.random(n) * 0.02)
        low = close * (1 - np.random.random(n) * 0.02)
        
        df = pd.DataFrame({
            'high': high,
            'low': low,
            'close': close,
        })
        
        # 创建复合因子
        composite = library.create_composite(
            'my_composite',
            ['momentum_20', 'rsi_14', 'volatility_20'],
            [0.4, 0.4, 0.2]
        )
        
        result = composite.calculate(df)
        print(f"✅ 复合因子计算成功 - 均值：{result.mean():.4f}")
        
        return True
        
    except Exception as e:
        print(f"❌ 复合因子测试失败：{e}")
        return False

def main():
    """主函数"""
    setup_logger()
    
    print("\n" + "=" * 60)
    print("  QuantPro 量化系统 - Phase 2 测试")
    print("=" * 60)
    print(f"  测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    results = []
    
    # 运行测试
    results.append(("技术指标库", test_indicators()))
    results.append(("因子框架", test_factors()))
    results.append(("因子分析", test_factor_analyzer()))
    results.append(("复合因子", test_composite_factor()))
    
    # 汇总结果
    print("\n" + "=" * 60)
    print("  测试结果汇总")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {name}: {status}")
    
    print("-" * 60)
    print(f"  总计：{passed}/{total} 通过 ({passed/total*100:.1f}%)")
    print("=" * 60)
    
    if passed == total:
        print("\n🎉 所有测试通过！Phase 2 功能正常。")
        return 0
    else:
        print(f"\n⚠️  {total - passed} 个测试失败，请检查相关模块。")
        return 1

if __name__ == "__main__":
    sys.exit(main())
