"""
回测引擎模块

核心回测功能实现
"""

import pandas as pd
from datetime import datetime
from typing import Dict, Any, Optional, List, Type
from loguru import logger

from src.strategy.base import Strategy, Signal
from src.data.database import Database
from .portfolio import Portfolio
from .performance import PerformanceAnalyzer


class BacktestEngine:
    """
    回测引擎类
    
    用于执行策略回测并生成绩效报告
    """
    
    def __init__(self, initial_capital: float = 100000.0, 
                 commission_rate: float = 0.0003,
                 slippage: float = 0.001):
        """
        初始化回测引擎
        
        Args:
            initial_capital: 初始资金 (默认：10 万)
            commission_rate: 手续费率 (默认：万分之三)
            slippage: 滑点 (默认：0.1%)
        """
        self.initial_capital = initial_capital
        self.commission_rate = commission_rate
        self.slippage = slippage
        
        # 回测配置
        self.strategy = None
        self.data = None
        self.symbol = None
        self.start_date = None
        self.end_date = None
        
        # 回测状态
        self.portfolio = None
        self.trades = []
        self.equity_curve = []
        
        # 数据库
        self.db = Database()
        
        logger.info(f"回测引擎初始化成功 - 初始资金：{initial_capital:,.2f}")
    
    def set_strategy(self, strategy: Strategy):
        """
        设置策略
        
        Args:
            strategy: 策略实例
        """
        self.strategy = strategy
        logger.info(f"设置策略：{strategy.name}")
    
    def set_data(self, data: pd.DataFrame, symbol: str = ''):
        """
        设置回测数据
        
        Args:
            data: DataFrame 包含 K 线数据
            symbol: 股票代码
        """
        self.data = data
        self.symbol = symbol
        logger.info(f"设置数据 - {symbol}, 共 {len(data)} 条 K 线")
    
    def run(self) -> Dict[str, Any]:
        """
        执行回测
        
        Returns:
            回测结果字典
        """
        if self.strategy is None:
            raise ValueError("未设置策略")
        
        if self.data is None or len(self.data) == 0:
            raise ValueError("未设置回测数据")
        
        logger.info("=" * 60)
        logger.info("开始回测")
        logger.info("=" * 60)
        
        # 初始化组合
        self.portfolio = Portfolio(self.initial_capital, self.commission_rate)
        self.trades = []
        self.equity_curve = []
        
        # 策略初始化
        self.strategy.init()
        self.strategy.set_data(self.data)
        self.strategy.on_start()
        
        # 遍历每根 K 线
        for i, (date, bar) in enumerate(self.data.iterrows()):
            # 执行策略
            signal = self.strategy.on_bar(bar)
            
            # 根据信号执行交易
            self._execute_signal(signal, bar, date)
            
            # 记录权益
            self.equity_curve.append({
                'date': date,
                'equity': self.portfolio.total_value,
                'cash': self.portfolio.cash,
                'position_value': self.portfolio.position_value,
            })
        
        # 策略结束
        self.strategy.on_stop()
        
        # 计算绩效
        results = self._calculate_results()
        
        logger.info("=" * 60)
        logger.info("回测完成")
        logger.info("=" * 60)
        
        return results
    
    def _execute_signal(self, signal: Signal, bar: pd.Series, date):
        """
        执行交易信号
        
        Args:
            signal: 交易信号
            bar: K 线数据
            date: 日期
        """
        current_price = bar['close']
        
        if signal == Signal.BUY:
            # 买入：全仓买入
            if self.portfolio.cash > 0:
                volume = int(self.portfolio.cash / (current_price * (1 + self.commission_rate)))
                if volume > 0:
                    cost = volume * current_price * (1 + self.commission_rate + self.slippage)
                    self.portfolio.buy(current_price, volume, cost)
                    self.trades.append({
                        'date': date,
                        'action': 'BUY',
                        'price': current_price,
                        'volume': volume,
                        'cost': cost,
                    })
                    logger.debug(f"[{date}] 买入 {volume} 股 @ {current_price:.2f}")
        
        elif signal == Signal.SELL:
            # 卖出：全部平仓
            if self.portfolio.position > 0:
                volume = self.portfolio.position
                proceeds = volume * current_price * (1 - self.commission_rate - self.slippage)
                self.portfolio.sell(current_price, volume, proceeds)
                self.trades.append({
                    'date': date,
                    'action': 'SELL',
                    'price': current_price,
                    'volume': volume,
                    'proceeds': proceeds,
                })
                logger.debug(f"[{date}] 卖出 {volume} 股 @ {current_price:.2f}")
    
    def _calculate_results(self) -> Dict[str, Any]:
        """
        计算回测结果
        
        Returns:
            回测结果字典
        """
        # 绩效分析
        analyzer = PerformanceAnalyzer(self.equity_curve, self.trades)
        metrics = analyzer.calculate_metrics()
        
        # 构建结果
        results = {
            'strategy_name': self.strategy.name,
            'symbol': self.symbol,
            'start_date': str(self.data.index[0])[:10],
            'end_date': str(self.data.index[-1])[:10],
            'initial_capital': self.initial_capital,
            'final_capital': self.portfolio.total_value,
            'total_return': metrics['total_return'],
            'annual_return': metrics['annual_return'],
            'sharpe_ratio': metrics['sharpe_ratio'],
            'max_drawdown': metrics['max_drawdown'],
            'total_trades': len(self.trades),
            'win_rate': metrics['win_rate'],
            'result_data': metrics,
        }
        
        # 保存结果到数据库
        self.db.save_backtest_result(results)
        
        # 打印结果
        self._print_results(results)
        
        return results
    
    def _print_results(self, results: Dict[str, Any]):
        """打印回测结果"""
        print("\n" + "=" * 60)
        print("回测结果")
        print("=" * 60)
        print(f"策略名称：   {results['strategy_name']}")
        print(f"股票代码：   {results['symbol']}")
        print(f"回测区间：   {results['start_date']} 至 {results['end_date']}")
        print("-" * 60)
        print(f"初始资金：   ¥{results['initial_capital']:,.2f}")
        print(f"最终资金：   ¥{results['final_capital']:,.2f}")
        print(f"总收益率：   {results['total_return']:.2%}")
        print(f"年化收益：   {results['annual_return']:.2%}")
        print(f"夏普比率：   {results['sharpe_ratio']:.2f}")
        print(f"最大回撤：   {results['max_drawdown']:.2%}")
        print(f"交易次数：   {results['total_trades']}")
        print(f"胜率：       {results['win_rate']:.2%}")
        print("=" * 60)


def run_backtest(strategy_class: Type[Strategy], 
                 symbol: str,
                 start_date: str,
                 end_date: str,
                 initial_capital: float = 100000.0,
                 **strategy_params) -> Dict[str, Any]:
    """
    便捷函数：运行回测
    
    Args:
        strategy_class: 策略类
        symbol: 股票代码
        start_date: 开始日期
        end_date: 结束日期
        initial_capital: 初始资金
        **strategy_params: 策略参数
        
    Returns:
        回测结果
    """
    # 创建策略实例
    strategy = strategy_class(**strategy_params)
    
    # 创建回测引擎
    engine = BacktestEngine(initial_capital=initial_capital)
    engine.set_strategy(strategy)
    
    # 加载数据
    db = Database()
    data = db.get_kline(symbol, 'SH' if symbol.startswith('6') else 'SZ', start_date, end_date)
    
    if len(data) == 0:
        # 如果数据库没有数据，从 AkShare 获取
        from src.data.akshare_data import AkShareDataSource
        data_source = AkShareDataSource()
        data = data_source.get_daily_data(symbol, 'SH' if symbol.startswith('6') else 'SZ',
                                          start_date.replace('-', ''), end_date.replace('-', ''))
        if len(data) > 0:
            data.set_index('date', inplace=True)
    
    engine.set_data(data, symbol)
    
    # 运行回测
    results = engine.run()
    
    return results
