"""
因子分析模块

提供因子 IC 分析、分层回测等功能
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from loguru import logger


class FactorAnalyzer:
    """
    因子分析器
    
    提供因子性能评估功能
    """
    
    def __init__(self, factor_values: pd.Series, returns: pd.Series):
        """
        初始化因子分析器
        
        Args:
            factor_values: 因子值序列
            returns: 未来收益率序列
        """
        self.factor_values = factor_values
        self.returns = returns
        
        # 对齐数据
        self.aligned = pd.DataFrame({
            'factor': factor_values,
            'return': returns
        }).dropna()
        
        logger.info(f"因子分析器初始化 - 有效样本数：{len(self.aligned)}")
    
    def calculate_ic(self, method: str = 'pearson') -> float:
        """
        计算因子 IC
        
        Args:
            method: 相关系数方法 ('pearson', 'spearman')
            
        Returns:
            IC 值
        """
        if method == 'pearson':
            ic = self.aligned['factor'].corr(self.aligned['return'])
        elif method == 'spearman':
            ic = self.aligned['factor'].corr(self.aligned['return'], method='spearman')
        else:
            raise ValueError(f"未知方法：{method}")
        
        return ic if not np.isnan(ic) else 0.0
    
    def calculate_ic_series(self, window: int = 252) -> pd.Series:
        """
        计算滚动 IC 序列
        
        Args:
            window: 滚动窗口
            
        Returns:
            IC 序列
        """
        ic_series = self.aligned['factor'].rolling(window=window).corr(
            self.aligned['return']
        )
        return ic_series.fillna(0)
    
    def calculate_ic_statistics(self) -> Dict[str, float]:
        """
        计算 IC 统计指标
        
        Returns:
            IC 统计指标字典
        """
        ic = self.calculate_ic()
        ic_spearman = self.calculate_ic(method='spearman')
        
        ic_series = self.calculate_ic_series()
        ic_mean = ic_series.mean()
        ic_std = ic_series.std()
        ic_ir = ic_mean / ic_std if ic_std > 0 else 0
        
        # 计算 IC > 0 的比例
        ic_positive_ratio = (ic_series > 0).sum() / len(ic_series) if len(ic_series) > 0 else 0
        
        return {
            'ic_pearson': ic,
            'ic_spearman': ic_spearman,
            'ic_mean': ic_mean,
            'ic_std': ic_std,
            'ic_ir': ic_ir,
            'ic_positive_ratio': ic_positive_ratio,
        }
    
    def quantile_analysis(self, n_quantiles: int = 5) -> Dict[str, pd.DataFrame]:
        """
        分层回测分析
        
        Args:
            n_quantiles: 分组数
            
        Returns:
            各组的收益情况
        """
        # 计算分位数
        self.aligned['quantile'] = pd.qcut(
            self.aligned['factor'].rank(method='first'),
            q=n_quantiles,
            labels=False,
            duplicates='drop'
        )
        
        # 计算各组统计
        results = {}
        
        # 各组收益率
        group_returns = self.aligned.groupby('quantile')['return'].agg([
            'mean', 'std', 'count'
        ])
        results['returns'] = group_returns
        
        # 累计收益
        cumulative = {}
        for q in range(n_quantiles):
            q_data = self.aligned[self.aligned['quantile'] == q].copy()
            q_data['cumulative'] = (1 + q_data['return']).cumprod()
            cumulative[q] = q_data['cumulative']
        results['cumulative'] = pd.DataFrame(cumulative)
        
        # 多空组合收益
        if n_quantiles >= 2:
            long_return = self.aligned[self.aligned['quantile'] == n_quantiles - 1]['return'].mean()
            short_return = self.aligned[self.aligned['quantile'] == 0]['return'].mean()
            results['long_short_return'] = long_return - short_return
        
        return results
    
    def calculate_turnover(self, factor_values_next: pd.Series) -> float:
        """
        计算因子换手率
        
        Args:
            factor_values_next: 下一期因子值
            
        Returns:
            平均换手率
        """
        # 计算秩相关系数
        rank_corr = self.factor_values.corr(factor_values_next, method='spearman')
        
        # 换手率 = 1 - 秩相关系数
        turnover = 1 - rank_corr if not np.isnan(rank_corr) else 1.0
        
        return turnover
    
    def generate_report(self) -> str:
        """
        生成因子分析报告
        
        Returns:
            报告文本
        """
        stats = self.calculate_ic_statistics()
        quantile_results = self.quantile_analysis()
        
        report = []
        report.append("=" * 60)
        report.append("因子分析报告")
        report.append("=" * 60)
        report.append("")
        report.append("IC 分析:")
        report.append(f"  Pearson IC:    {stats['ic_pearson']:.4f}")
        report.append(f"  Spearman IC:   {stats['ic_spearman']:.4f}")
        report.append(f"  IC 均值：       {stats['ic_mean']:.4f}")
        report.append(f"  IC 标准差：     {stats['ic_std']:.4f}")
        report.append(f"  IC IR:         {stats['ic_ir']:.2f}")
        report.append(f"  IC 正比率：     {stats['ic_positive_ratio']:.2%}")
        report.append("")
        
        if 'long_short_return' in quantile_results:
            report.append("多空组合:")
            report.append(f"  多空收益：     {quantile_results['long_short_return']:.4%}")
            report.append("")
        
        report.append("分层收益:")
        returns_df = quantile_results['returns']
        for idx, row in returns_df.iterrows():
            report.append(f"  第{idx + 1}组：  {row['mean']:.4%} (样本数：{int(row['count'])})")
        
        report.append("")
        report.append("=" * 60)
        
        return "\n".join(report)


def analyze_factor(factor_values: pd.Series, returns: pd.Series,
                   name: str = "") -> Dict:
    """
    便捷函数：分析因子
    
    Args:
        factor_values: 因子值
        returns: 未来收益率
        name: 因子名称
        
    Returns:
        分析结果字典
    """
    analyzer = FactorAnalyzer(factor_values, returns)
    
    results = {
        'name': name,
        'ic_statistics': analyzer.calculate_ic_statistics(),
        'quantile_analysis': analyzer.quantile_analysis(),
        'report': analyzer.generate_report(),
    }
    
    return results


if __name__ == "__main__":
    # 测试代码
    print("=== 因子分析测试 ===\n")
    
    # 创建测试数据
    np.random.seed(42)
    n = 500
    dates = pd.date_range('2024-01-01', periods=n)
    
    # 模拟因子值（有一定预测能力）
    factor = pd.Series(np.random.randn(n), index=dates)
    
    # 模拟收益率（与因子有一定相关性）
    returns = pd.Series(0.001 * factor + np.random.randn(n) * 0.02, index=dates)
    
    # 滞后一期（因子预测未来收益）
    returns = returns.shift(-1)
    
    # 创建分析器
    analyzer = FactorAnalyzer(factor, returns)
    
    # 计算 IC
    print("IC 分析:")
    ic = analyzer.calculate_ic()
    print(f"  Pearson IC: {ic:.4f}")
    print()
    
    # IC 统计
    print("IC 统计指标:")
    stats = analyzer.calculate_ic_statistics()
    for key, value in stats.items():
        if isinstance(value, float):
            print(f"  {key}: {value:.4f}")
        else:
            print(f"  {key}: {value}")
    print()
    
    # 分层分析
    print("分层分析:")
    quantile_results = analyzer.quantile_analysis()
    print(quantile_results['returns'])
    print()
    
    # 生成报告
    print("因子分析报告:")
    report = analyzer.generate_report()
    print(report)
