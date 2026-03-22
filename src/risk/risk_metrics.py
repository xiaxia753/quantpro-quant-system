"""
QuantPro 量化交易系统 - Phase 4: 风控系统
风险指标监控模块

功能：
- VaR 计算（在险价值）
- 最大回撤监控
- 波动率计算
- 风险敞口分析
- Beta 系数计算
- Sharpe 比率计算
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RiskMetrics:
    """风险指标计算器"""
    
    def __init__(self, confidence_level: float = 0.95):
        """
        初始化风险指标计算器
        
        Args:
            confidence_level: 置信水平，默认 95%
        """
        self.confidence_level = confidence_level
    
    def calculate_var(self, returns: pd.Series, method: str = 'historical') -> float:
        """
        计算在险价值 (Value at Risk)
        
        Args:
            returns: 收益率序列
            method: 计算方法 ('historical', 'parametric', 'monte_carlo')
        
        Returns:
            VaR 值（正数表示最大可能损失）
        """
        if len(returns) < 10:
            logger.warning("收益率数据不足，VaR 计算可能不准确")
        
        if method == 'historical':
            # 历史模拟法
            var = -np.percentile(returns.dropna(), (1 - self.confidence_level) * 100)
        elif method == 'parametric':
            # 参数法（假设正态分布）
            mu = returns.mean()
            sigma = returns.std()
            from scipy import stats
            var = -(mu + stats.norm.ppf(1 - self.confidence_level) * sigma)
        elif method == 'monte_carlo':
            # 蒙特卡洛模拟
            n_simulations = 10000
            mu = returns.mean()
            sigma = returns.std()
            simulated_returns = np.random.normal(mu, sigma, n_simulations)
            var = -np.percentile(simulated_returns, (1 - self.confidence_level) * 100)
        else:
            raise ValueError(f"不支持的 VaR 计算方法：{method}")
        
        return var
    
    def calculate_max_drawdown(self, prices: pd.Series) -> Tuple[float, datetime, datetime]:
        """
        计算最大回撤
        
        Args:
            prices: 价格序列
        
        Returns:
            (最大回撤率，峰值日期，谷值日期)
        """
        # 计算累计最高价
        cummax = prices.cummax()
        # 计算回撤
        drawdown = (prices - cummax) / cummax
        # 找到最大回撤
        max_dd = drawdown.min()
        min_idx = drawdown.idxmin()
        # 找到对应的峰值
        peak_idx = prices[:min_idx].idxmax()
        
        return abs(max_dd), peak_idx, min_idx
    
    def calculate_volatility(self, returns: pd.Series, annualize: bool = True) -> float:
        """
        计算波动率
        
        Args:
            returns: 收益率序列
            annualize: 是否年化
        
        Returns:
            波动率
        """
        daily_vol = returns.std()
        if annualize:
            # 年化波动率（假设 252 个交易日）
            return daily_vol * np.sqrt(252)
        return daily_vol
    
    def calculate_sharpe_ratio(self, returns: pd.Series, risk_free_rate: float = 0.03) -> float:
        """
        计算 Sharpe 比率
        
        Args:
            returns: 收益率序列
            risk_free_rate: 无风险利率（年化）
        
        Returns:
            Sharpe 比率
        """
        excess_returns = returns - risk_free_rate / 252  # 日化无风险利率
        if excess_returns.std() == 0:
            return 0.0
        sharpe = excess_returns.mean() / excess_returns.std()
        # 年化 Sharpe 比率
        return sharpe * np.sqrt(252)
    
    def calculate_beta(self, stock_returns: pd.Series, market_returns: pd.Series) -> float:
        """
        计算 Beta 系数（相对于市场的系统性风险）
        
        Args:
            stock_returns: 个股收益率
            market_returns: 市场收益率
        
        Returns:
            Beta 系数
        """
        # 对齐数据
        aligned = pd.concat([stock_returns, market_returns], axis=1).dropna()
        if len(aligned) < 10:
            logger.warning("数据不足，Beta 计算可能不准确")
            return 1.0
        
        covariance = aligned.iloc[:, 0].cov(aligned.iloc[:, 1])
        market_variance = aligned.iloc[:, 1].var()
        
        if market_variance == 0:
            return 1.0
        
        return covariance / market_variance
    
    def calculate_var_cvar(self, returns: pd.Series) -> Tuple[float, float]:
        """
        计算 VaR 和 CVaR（条件在险价值）
        
        Args:
            returns: 收益率序列
        
        Returns:
            (VaR, CVaR)
        """
        var = self.calculate_var(returns)
        # CVaR 是超过 VaR 的损失的期望值
        cvar = -returns[returns <= -var].mean()
        return var, cvar if not np.isnan(cvar) else var


class RiskExposure:
    """风险敞口分析器"""
    
    def __init__(self):
        self.industry_mapping = {
            '600519': '食品饮料', '000001': '银行', '000002': '房地产',
            '601318': '金融', '600036': '银行', '000858': '食品饮料'
        }
    
    def analyze_position_exposure(self, positions: Dict[str, Dict]) -> Dict:
        """
        分析持仓风险敞口
        
        Args:
            positions: 持仓字典 {stock_code: {'quantity': qty, 'price': price}}
        
        Returns:
            风险敞口分析结果
        """
        total_value = sum(
            pos['quantity'] * pos['price'] for pos in positions.values()
        )
        
        # 个股敞口
        stock_exposure = {}
        for code, pos in positions.items():
            value = pos['quantity'] * pos['price']
            stock_exposure[code] = {
                'value': value,
                'weight': value / total_value if total_value > 0 else 0
            }
        
        # 行业敞口
        industry_exposure = {}
        for code, pos in positions.items():
            industry = self.industry_mapping.get(code, '其他')
            value = pos['quantity'] * pos['price']
            if industry not in industry_exposure:
                industry_exposure[industry] = 0
            industry_exposure[industry] += value
        
        # 转换为权重
        for industry in industry_exposure:
            industry_exposure[industry] = {
                'value': industry_exposure[industry],
                'weight': industry_exposure[industry] / total_value if total_value > 0 else 0
            }
        
        return {
            'total_value': total_value,
            'stock_exposure': stock_exposure,
            'industry_exposure': industry_exposure,
            'num_positions': len(positions)
        }
    
    def check_concentration_risk(self, exposure: Dict, 
                                  single_stock_limit: float = 0.2,
                                  industry_limit: float = 0.4) -> List[str]:
        """
        检查集中度风险
        
        Args:
            exposure: 风险敞口分析结果
            single_stock_limit: 单只股票上限
            industry_limit: 单一行业上限
        
        Returns:
            风险警告列表
        """
        warnings = []
        
        # 检查个股集中度
        for code, data in exposure['stock_exposure'].items():
            if data['weight'] > single_stock_limit:
                warnings.append(
                    f"⚠️ 个股集中度过高：{code} 权重 {data['weight']:.1%} > {single_stock_limit:.0%}"
                )
        
        # 检查行业集中度
        for industry, data in exposure['industry_exposure'].items():
            if data['weight'] > industry_limit:
                warnings.append(
                    f"⚠️ 行业集中度过高：{industry} 权重 {data['weight']:.1%} > {industry_limit:.0%}"
                )
        
        return warnings


class RiskMonitor:
    """风险监控器"""
    
    def __init__(self, portfolio_value: float):
        """
        初始化风险监控器
        
        Args:
            portfolio_value: 组合初始价值
        """
        self.portfolio_value = portfolio_value
        self.metrics = RiskMetrics()
        self.exposure = RiskExposure()
        self.history = []
    
    def update_portfolio(self, positions: Dict, prices: pd.DataFrame) -> Dict:
        """
        更新组合并计算风险指标
        
        Args:
            positions: 持仓字典
            prices: 价格 DataFrame（columns: code, close, return）
        
        Returns:
            风险指标汇总
        """
        # 计算当前组合价值
        current_value = sum(
            pos['quantity'] * prices[prices['code'] == code]['close'].iloc[-1]
            for code, pos in positions.items()
        )
        
        # 计算收益率序列
        returns = prices['return'] if 'return' in prices.columns else prices['close'].pct_change()
        
        # 计算风险指标
        var_95 = self.metrics.calculate_var(returns)
        max_dd, peak_date, trough_date = self.metrics.calculate_max_drawdown(prices['close'])
        volatility = self.metrics.calculate_volatility(returns)
        sharpe = self.metrics.calculate_sharpe_ratio(returns)
        
        # 风险敞口分析
        exposure = self.exposure.analyze_position_exposure(positions)
        concentration_warnings = self.exposure.check_concentration_risk(exposure)
        
        risk_report = {
            'timestamp': datetime.now(),
            'portfolio_value': current_value,
            'total_return': (current_value - self.portfolio_value) / self.portfolio_value,
            'var_95': var_95,
            'max_drawdown': max_dd,
            'max_drawdown_period': (peak_date, trough_date),
            'volatility_annual': volatility,
            'sharpe_ratio': sharpe,
            'exposure': exposure,
            'warnings': concentration_warnings
        }
        
        self.history.append(risk_report)
        return risk_report
    
    def get_risk_level(self, risk_report: Dict) -> str:
        """
        根据风险指标判断风险等级
        
        Args:
            risk_report: 风险报告
        
        Returns:
            风险等级 ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')
        """
        score = 0
        
        # VaR 评分
        if risk_report['var_95'] > 0.05:
            score += 2
        elif risk_report['var_95'] > 0.03:
            score += 1
        
        # 最大回撤评分
        if risk_report['max_drawdown'] > 0.2:
            score += 2
        elif risk_report['max_drawdown'] > 0.1:
            score += 1
        
        # 波动率评分
        if risk_report['volatility_annual'] > 0.4:
            score += 2
        elif risk_report['volatility_annual'] > 0.25:
            score += 1
        
        # 警告数量评分
        score += len(risk_report['warnings'])
        
        if score >= 6:
            return 'CRITICAL'
        elif score >= 4:
            return 'HIGH'
        elif score >= 2:
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def generate_risk_alert(self, risk_report: Dict) -> Optional[str]:
        """
        生成风险预警
        
        Args:
            risk_report: 风险报告
        
        Returns:
            预警信息（无预警则返回 None）
        """
        risk_level = self.get_risk_level(risk_report)
        
        if risk_level == 'CRITICAL':
            return (
                f"🔴 严重风险预警！\n"
                f"VaR(95%): {risk_report['var_95']:.2%}\n"
                f"最大回撤：{risk_report['max_drawdown']:.2%}\n"
                f"年化波动率：{risk_report['volatility_annual']:.2%}\n"
                f"警告：{', '.join(risk_report['warnings']) if risk_report['warnings'] else '无'}"
            )
        elif risk_level == 'HIGH':
            return (
                f"🟠 高风险预警\n"
                f"VaR(95%): {risk_report['var_95']:.2%}\n"
                f"最大回撤：{risk_report['max_drawdown']:.2%}\n"
                f"建议：降低仓位，加强监控"
            )
        elif risk_level == 'MEDIUM':
            return (
                f"🟡 中等风险\n"
                f"VaR(95%): {risk_report['var_95']:.2%}\n"
                f"当前风险可控，保持关注"
            )
        
        return None


if __name__ == '__main__':
    # 测试
    print("=" * 60)
    print("风险指标模块测试")
    print("=" * 60)
    
    # 创建测试数据
    np.random.seed(42)
    n_days = 100
    dates = pd.date_range('2026-01-01', periods=n_days)
    
    # 模拟价格序列
    prices = pd.Series(100 * np.cumprod(1 + np.random.normal(0.001, 0.02, n_days)), index=dates)
    returns = prices.pct_change().dropna()
    
    # 测试风险指标
    metrics = RiskMetrics()
    
    print("\n1. VaR 计算")
    var_95 = metrics.calculate_var(returns)
    print(f"   VaR(95%): {var_95:.2%}")
    print(f"   含义：95% 置信度下，单日最大损失不超过 {var_95:.2%}")
    
    print("\n2. 最大回撤")
    max_dd, peak, trough = metrics.calculate_max_drawdown(prices)
    print(f"   最大回撤：{max_dd:.2%}")
    print(f"   峰值日期：{peak.strftime('%Y-%m-%d')}")
    print(f"   谷值日期：{trough.strftime('%Y-%m-%d')}")
    
    print("\n3. 波动率")
    vol = metrics.calculate_volatility(returns)
    print(f"   年化波动率：{vol:.2%}")
    
    print("\n4. Sharpe 比率")
    sharpe = metrics.calculate_sharpe_ratio(returns)
    print(f"   Sharpe 比率：{sharpe:.2f}")
    
    print("\n5. 风险敞口分析")
    exposure_analyzer = RiskExposure()
    test_positions = {
        '600519': {'quantity': 100, 'price': 1800},
        '000001': {'quantity': 1000, 'price': 15},
        '600519': {'quantity': 50, 'price': 1800}
    }
    exposure = exposure_analyzer.analyze_position_exposure(test_positions)
    print(f"   组合总值：¥{exposure['total_value']:,.2f}")
    print(f"   持仓数量：{exposure['num_positions']}")
    
    print("\n6. 集中度风险检查")
    warnings = exposure_analyzer.check_concentration_risk(exposure)
    if warnings:
        for w in warnings:
            print(f"   {w}")
    else:
        print("   ✅ 无集中度风险")
    
    print("\n7. 风险监控器")
    monitor = RiskMonitor(portfolio_value=270000)
    price_df = pd.DataFrame({
        'code': ['600519'] * n_days,
        'close': prices.values,
        'return': returns.values
    })
    risk_report = monitor.update_portfolio(test_positions, price_df)
    risk_level = monitor.get_risk_level(risk_report)
    print(f"   风险等级：{risk_level}")
    alert = monitor.generate_risk_alert(risk_report)
    if alert:
        print(f"   预警：{alert[:100]}...")
    
    print("\n✅ 风险指标模块测试完成")
