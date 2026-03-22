"""
绩效分析模块

计算回测和实盘的各项绩效指标
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List
from datetime import datetime


class PerformanceAnalyzer:
    """
    绩效分析器
    
    计算各种投资绩效指标
    """
    
    def __init__(self, equity_curve: List[Dict], trades: List[Dict]):
        """
        初始化绩效分析器
        
        Args:
            equity_curve: 权益曲线数据
            trades: 交易记录
        """
        self.equity_curve = pd.DataFrame(equity_curve)
        self.trades = trades
        
        # 计算收益率序列
        if len(self.equity_curve) > 1:
            self.equity_curve['return'] = self.equity_curve['equity'].pct_change()
            self.equity_curve['cum_return'] = (1 + self.equity_curve['return']).cumprod() - 1
    
    def calculate_metrics(self) -> Dict[str, Any]:
        """
        计算所有绩效指标
        
        Returns:
            绩效指标字典
        """
        if len(self.equity_curve) < 2:
            return self._empty_metrics()
        
        metrics = {}
        
        # 基本指标
        metrics['total_return'] = self._calculate_total_return()
        metrics['annual_return'] = self._calculate_annual_return()
        metrics['volatility'] = self._calculate_volatility()
        
        # 风险调整收益
        metrics['sharpe_ratio'] = self._calculate_sharpe_ratio()
        metrics['sortino_ratio'] = self._calculate_sortino_ratio()
        metrics['calmar_ratio'] = self._calculate_calmar_ratio()
        
        # 风险指标
        metrics['max_drawdown'] = self._calculate_max_drawdown()
        metrics['max_drawdown_duration'] = self._calculate_max_drawdown_duration()
        
        # 交易统计
        metrics['total_trades'] = len(self.trades)
        metrics['win_rate'] = self._calculate_win_rate()
        metrics['profit_factor'] = self._calculate_profit_factor()
        metrics['avg_win'] = self._calculate_avg_win()
        metrics['avg_loss'] = self._calculate_avg_loss()
        
        return metrics
    
    def _calculate_total_return(self) -> float:
        """计算总收益率"""
        if len(self.equity_curve) < 2:
            return 0.0
        initial = self.equity_curve['equity'].iloc[0]
        final = self.equity_curve['equity'].iloc[-1]
        return (final - initial) / initial
    
    def _calculate_annual_return(self) -> float:
        """计算年化收益率"""
        total_return = self._calculate_total_return()
        if len(self.equity_curve) < 2:
            return 0.0
        
        # 计算交易天数
        dates = pd.to_datetime(self.equity_curve['date'])
        days = (dates.iloc[-1] - dates.iloc[0]).days
        if days <= 0:
            return 0.0
        
        # 年化
        years = days / 365.0
        if years <= 0:
            return total_return
        return (1 + total_return) ** (1 / years) - 1
    
    def _calculate_volatility(self) -> float:
        """计算年化波动率"""
        if 'return' not in self.equity_curve.columns:
            return 0.0
        returns = self.equity_curve['return'].dropna()
        if len(returns) < 2:
            return 0.0
        return returns.std() * np.sqrt(252)
    
    def _calculate_sharpe_ratio(self) -> float:
        """计算夏普比率"""
        annual_return = self._calculate_annual_return()
        volatility = self._calculate_volatility()
        
        if volatility == 0:
            return 0.0
        
        # 假设无风险利率为 3%
        risk_free_rate = 0.03
        return (annual_return - risk_free_rate) / volatility
    
    def _calculate_sortino_ratio(self) -> float:
        """计算索提诺比率"""
        annual_return = self._calculate_annual_return()
        
        if 'return' not in self.equity_curve.columns:
            return 0.0
        
        returns = self.equity_curve['return'].dropna()
        downside_returns = returns[returns < 0]
        
        if len(downside_returns) < 2:
            return 0.0
        
        downside_std = downside_returns.std() * np.sqrt(252)
        
        if downside_std == 0:
            return 0.0
        
        risk_free_rate = 0.03
        return (annual_return - risk_free_rate) / downside_std
    
    def _calculate_calmar_ratio(self) -> float:
        """计算卡玛比率"""
        annual_return = self._calculate_annual_return()
        max_drawdown = self._calculate_max_drawdown()
        
        if max_drawdown == 0:
            return 0.0
        
        return annual_return / abs(max_drawdown)
    
    def _calculate_max_drawdown(self) -> float:
        """计算最大回撤"""
        if 'cum_return' not in self.equity_curve.columns:
            return 0.0
        
        # 计算 running maximum
        equity = self.equity_curve['equity']
        running_max = equity.cummax()
        drawdown = (equity - running_max) / running_max
        
        return drawdown.min()
    
    def _calculate_max_drawdown_duration(self) -> int:
        """计算最大回撤持续期（天数）"""
        if 'cum_return' not in self.equity_curve.columns:
            return 0
        
        equity = self.equity_curve['equity']
        running_max = equity.cummax()
        drawdown = equity - running_max
        
        # 找出回撤期间
        in_drawdown = drawdown < 0
        if not in_drawdown.any():
            return 0
        
        # 计算最长连续回撤天数
        max_duration = 0
        current_duration = 0
        
        for is_dd in in_drawdown:
            if is_dd:
                current_duration += 1
                max_duration = max(max_duration, current_duration)
            else:
                current_duration = 0
        
        return max_duration
    
    def _calculate_win_rate(self) -> float:
        """计算胜率"""
        if len(self.trades) == 0:
            return 0.0
        
        # 计算每笔交易的盈亏
        trade_returns = self._calculate_trade_returns()
        if len(trade_returns) == 0:
            return 0.0
        
        wins = sum(1 for r in trade_returns if r > 0)
        return wins / len(trade_returns)
    
    def _calculate_profit_factor(self) -> float:
        """计算盈亏比"""
        trade_returns = self._calculate_trade_returns()
        if len(trade_returns) == 0:
            return 0.0
        
        wins = [r for r in trade_returns if r > 0]
        losses = [abs(r) for r in trade_returns if r < 0]
        
        if not losses:
            return float('inf') if wins else 0.0
        
        return sum(wins) / sum(losses)
    
    def _calculate_avg_win(self) -> float:
        """计算平均盈利"""
        trade_returns = self._calculate_trade_returns()
        wins = [r for r in trade_returns if r > 0]
        
        if not wins:
            return 0.0
        
        return sum(wins) / len(wins)
    
    def _calculate_avg_loss(self) -> float:
        """计算平均亏损"""
        trade_returns = self._calculate_trade_returns()
        losses = [r for r in trade_returns if r < 0]
        
        if not losses:
            return 0.0
        
        return sum(losses) / len(losses)
    
    def _calculate_trade_returns(self) -> List[float]:
        """计算每笔交易的收益率"""
        if len(self.trades) < 2:
            return []
        
        returns = []
        i = 0
        while i < len(self.trades):
            # 找到买入
            if self.trades[i]['action'] == 'BUY':
                buy_price = self.trades[i]['price']
                buy_volume = self.trades[i]['volume']
                
                # 找到对应的卖出
                for j in range(i + 1, len(self.trades)):
                    if self.trades[j]['action'] == 'SELL':
                        sell_price = self.trades[j]['price']
                        # 计算收益率
                        ret = (sell_price - buy_price) / buy_price
                        returns.append(ret)
                        i = j
                        break
            i += 1
        
        return returns
    
    def _empty_metrics(self) -> Dict[str, Any]:
        """返回空指标"""
        return {
            'total_return': 0.0,
            'annual_return': 0.0,
            'volatility': 0.0,
            'sharpe_ratio': 0.0,
            'sortino_ratio': 0.0,
            'calmar_ratio': 0.0,
            'max_drawdown': 0.0,
            'max_drawdown_duration': 0,
            'total_trades': 0,
            'win_rate': 0.0,
            'profit_factor': 0.0,
            'avg_win': 0.0,
            'avg_loss': 0.0,
        }
    
    def generate_report(self) -> str:
        """生成绩效报告"""
        metrics = self.calculate_metrics()
        
        report = []
        report.append("=" * 60)
        report.append("绩效分析报告")
        report.append("=" * 60)
        report.append("")
        report.append("收益指标:")
        report.append(f"  总收益率：    {metrics['total_return']:.2%}")
        report.append(f"  年化收益：    {metrics['annual_return']:.2%}")
        report.append("")
        report.append("风险调整收益:")
        report.append(f"  夏普比率：    {metrics['sharpe_ratio']:.2f}")
        report.append(f"  索提诺比率：  {metrics['sortino_ratio']:.2f}")
        report.append(f"  卡玛比率：    {metrics['calmar_ratio']:.2f}")
        report.append("")
        report.append("风险指标:")
        report.append(f"  波动率：      {metrics['volatility']:.2%}")
        report.append(f"  最大回撤：    {metrics['max_drawdown']:.2%}")
        report.append(f"  回撤持续期：  {metrics['max_drawdown_duration']} 天")
        report.append("")
        report.append("交易统计:")
        report.append(f"  交易次数：    {metrics['total_trades']}")
        report.append(f"  胜率：        {metrics['win_rate']:.2%}")
        report.append(f"  盈亏比：      {metrics['profit_factor']:.2f}")
        report.append(f"  平均盈利：    {metrics['avg_win']:.2%}")
        report.append(f"  平均亏损：    {metrics['avg_loss']:.2%}")
        report.append("=" * 60)
        
        return "\n".join(report)
